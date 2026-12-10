# SPDX-License-Identifier: MPL-2.0
"""End-to-end painting boundaries and local history of optically distinct coats."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from reference.optics.reflectance import render_srgb
from reference.painting import Painting, replay


def quiet_scene(**overrides):
    return {"version":1, "size_mm":[8,6], "spacing_mm":.5, "step_s":.25,
            "paper":{"pore_diffusivity_mm2_s":0., "surface_diffusivity_mm2_s":0.,
                     "infiltration_per_s":0., "evaporation_ug_mm2_s":4.},
            "paints":{"ultramarine":{"release_per_s":0.}, "yellow_ochre":{"release_per_s":0.}},
            "actions":[], "observations_s":[0.,2.,4.], **overrides}


class PaintingTest(unittest.TestCase):
    def test_wet_mix_and_dry_glaze_with_partial_rewet_share_mass(self):
        p = Painting(quiet_scene())
        p.apply(1., {"ultramarine":.12})
        p.advance_to(2.)
        self.assertFalse(np.any(p.sheet.surface_water))
        patch = np.zeros(p.sheet.shape)
        patch[:, :8] = 1.
        p.apply(patch, {"yellow_ochre":.15*patch})
        p.advance_to(4.)
        self.assertEqual(len(p.glazes), 1)
        expected = render_srgb([{"ultramarine":.12}, {"yellow_ochre":.15}])
        np.testing.assert_array_equal(p.image()[3,2], expected)
        np.testing.assert_array_equal(p.image()[3,12], render_srgb({"ultramarine":.12}))
        np.testing.assert_allclose(sum(p.optical_layers()), p.sheet.deposited, atol=1.e-14)

        wet = Painting(quiet_scene())
        wet.apply(1., {"ultramarine":.12})
        wet.apply(patch, {"yellow_ochre":.15*patch})
        wet.advance_to(4.)
        np.testing.assert_array_equal(wet.image()[3,2], render_srgb({"ultramarine":.12, "yellow_ochre":.15}))
        self.assertFalse(np.array_equal(wet.image()[3,2], expected))
        np.testing.assert_allclose(wet.sheet.deposited, p.sheet.deposited, atol=1.e-14)

    def test_released_old_glaze_moves_into_active_mix(self):
        p = Painting(quiet_scene(paints={"ultramarine":{"release_per_s":2.}},
                                paper={"evaporation_ug_mm2_s":4., "infiltration_per_s":0.,
                                       "surface_diffusivity_mm2_s":0.}))
        p.apply(1., {"ultramarine":.3})
        p.advance_to(2.)
        p.apply(65., {})
        p.advance_to(2.25)
        old = .3*np.exp(-2.*.25)
        np.testing.assert_allclose(p.glazes[0], old)
        np.testing.assert_allclose(sum(p.optical_layers()), .3)
        self.assertTrue(np.all(p.sheet.surface_pigment > 0))

    def test_lateral_rewetting_can_dry_again_inside_one_step(self):
        p = Painting(quiet_scene(size_mm=[5,3], spacing_mm=1., step_s=1.,
                                paints={"ultramarine":{}, "cadmium_red":{}},
                                paper={"pore_diffusivity_mm2_s":0., "surface_diffusivity_mm2_s":100.,
                                       "infiltration_per_s":0., "evaporation_ug_mm2_s":1000.}))
        prior = np.zeros((3,5))
        prior[1,2] = 1.
        p.apply(0., {"ultramarine":prior}, layer="deposit")
        wet = np.zeros_like(prior)
        wet[1,1] = 20.
        p.apply(wet, {"cadmium_red":.1*wet})
        p.advance_to(1.)
        self.assertFalse(np.any(p.sheet.surface_water))
        red = p.sheet.deposited[1,1,2]
        self.assertGreater(red, 0.)
        np.testing.assert_array_equal(p.image()[1,2], render_srgb([{"ultramarine":1.}, {"cadmium_red":red}]))

    def test_depth_visibility_changes_colour_and_preserves_physical_glaze_masses(self):
        s = quiet_scene(pore_visibility={"ultramarine":.3})
        p = Painting(s)
        w = np.zeros(p.sheet.shape)
        w[:, :8] = 1.
        p.apply(w, {"ultramarine":.12*w}, layer="pore")
        p.apply(1.-w, {"ultramarine":.12*(1.-w)})
        p.advance_to(6.)
        np.testing.assert_allclose(p.sheet.deposited[0], .12)
        np.testing.assert_allclose(p.sheet.pore_deposit[0], .12*w)
        p.apply(1., {"yellow_ochre":.15})
        p.advance_to(9.)
        np.testing.assert_array_equal(p.image()[3,2], render_srgb([{"ultramarine":.036},{"yellow_ochre":.15}]))
        np.testing.assert_array_equal(p.image()[3,12], render_srgb([{"ultramarine":.12},{"yellow_ochre":.15}]))
        np.testing.assert_allclose(sum(p.optical_layers())[0], .12)
        np.testing.assert_allclose(sum(p.optical_layers(visible=True))[0], .12*(1.-.7*w))

    def test_events_include_initial_dose_lift_and_exact_physical_boundaries(self):
        s = quiet_scene(actions=[
            {"kind":"prewet", "time_s":0., "water_ug_mm2":66., "layer":"pore"},
            {"kind":"drop", "time_s":.7, "radius_mm":1., "center_mm":[4.,3.],
             "water_ug":25., "pigment_ug":{"ultramarine":1.}},
            {"kind":"lift", "time_s":.7, "radius_mm":1., "center_mm":[4.,3.], "water_ug":10.}])
        p = Painting(s)
        self.assertTrue(np.all(p.sheet.pore_water == 65.))
        self.assertTrue(np.all(p.sheet.surface_water == 1.))
        p.advance_to(.699)
        self.assertFalse(np.any(p.sheet.deposited))
        p.advance_to(.7)
        self.assertAlmostEqual(p.sheet.lifted_water_ug, 10.)
        np.testing.assert_allclose(p.sheet.lifted_pigment_ug, [.4,0.])
        snap = p.observe()
        p.advance_to(.7)
        self.assertEqual(snap, p.observe())
        with self.assertRaises(ValueError):
            p.advance_to(.2)

    def test_timed_finite_brush_and_replay_fields(self):
        stroke = {"kind":"stroke","water_ug":180., "pigment_ug":{"yellow_ochre":2.},
                  "points":[[.4,1.,3.,0.],[1.4,5.,3.,2.],[2.,7.,3.,0.]]}
        s = quiet_scene(actions=[stroke], brush_step_s=.09)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            replay(s, out, save_fields=True)
            r=json.loads((out/"run.json").read_text())
            row=r["observations"][-1]
            self.assertAlmostEqual(row["supplied_water_ug"] + row["brush_remaining_water_ug"][0],180.)
            self.assertAlmostEqual(row["supplied_pigment_ug"][1]+row["brush_remaining_pigment_ug"][0][1],2.)
            self.assertLess(max(map(abs,row["pigment_error_ug"])),1.e-10)
            with np.load(out/"frame-002.npz") as f:
                total=f["pore_pigment"]+f["surface_pigment"]+f["deposited"]
                np.testing.assert_allclose(f["optical_layers"].sum(axis=0),total,atol=1.e-13)
                self.assertEqual(f["time_s"],4.)
            with Image.open(out/"frame-002.png") as im:
                self.assertEqual(im.size,(16,12))
