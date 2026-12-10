# SPDX-License-Identifier: MPL-2.0
"""Physical paper height through scene input, brush delivery and field export."""
import unittest
import tempfile
from pathlib import Path

import numpy as np

from reference.paper.coldpress import coldpress_surface
from reference.paper.fibres import fibre_surface
from reference.paper.relief import elevation_from_scene, generated_elevation
from reference.painting import Painting, replay
from .test_painting import quiet_scene


def mesh(nx, ny):
    return np.meshgrid((np.arange(nx)+.5)*8/nx, (np.arange(ny)+.5)*6/ny)


class PaperReliefTest(unittest.TestCase):
    def test_generated_coldpress_height_is_reproducible_and_seeded(self):
        source = coldpress_surface(15., 9., seed=31)
        self.assertEqual(source.shape, (180, 300))
        np.testing.assert_array_equal(source, coldpress_surface(15., 9., seed=31))
        self.assertAlmostEqual(source.mean(), 0., places=12)
        self.assertAlmostEqual(source.std(), 1., places=12)
        other = coldpress_surface(15., 9., seed=32)
        self.assertLess(abs(np.mean(source*other)), .4)
        # The fitted ridges are near horizontal, so elevation changes faster in y.
        dy, dx = np.gradient(source)
        self.assertGreater(np.mean(dy**2), 1.4*np.mean(dx**2))

    def test_gentle_bundles_follow_the_specified_grain_after_cell_averaging(self):
        x, y = np.meshgrid((np.arange(240)+.5)/10, (np.arange(240)+.5)/10)
        ratios = []
        for angle in (None, 0., 90.):
            native = fibre_surface(24., 24., seed=31, grain_angle_deg=angle)
            self.assertAlmostEqual(float(native.std()), 1., places=5)
            coarse = elevation_from_scene({"elevation_um":native}, x, y)
            dy, dx = np.gradient(coarse)
            ratios.append(np.mean(dx**2)/np.mean(dy**2))
        # Horizontal ridges rise more slowly along x. Turning the grain by
        # 90 degrees reverses this ordering, and mixed fibres have no strong axis.
        self.assertTrue(.85 < ratios[0] < 1.15)
        self.assertLess(ratios[1], .65)
        self.assertGreater(ratios[2], 1.6)

    def test_procedural_surface_is_the_same_specimen_on_refinement(self):
        args = (14., 1.3, 42)
        coarse = generated_elevation(*mesh(32,24), *args)
        fine = generated_elevation(*mesh(128,96), *args)
        np.testing.assert_allclose(fine.reshape(24,4,32,4).mean(axis=(1,3)), coarse, atol=1.e-12)
        self.assertAlmostEqual(coarse.mean(), 0., places=12)
        self.assertGreater(fine.std(), .98*14.)
        self.assertLess(fine.std(), 14.)
        self.assertFalse(np.allclose(coarse, generated_elevation(*mesh(32,24),14.,1.3,41)))
        np.testing.assert_array_equal(2*coarse, generated_elevation(*mesh(32,24),28.,1.3,42))

    def test_scan_uses_source_cell_areas_and_ignores_height_datum(self):
        source = np.array([[-5., -1., 11.], [7., 1., 13.]])
        target = mesh(2, 4)
        height = elevation_from_scene({"elevation_um":source}, *target)
        expected = np.repeat([[-11/3,7.], [5.,9.]], 2, axis=0)
        np.testing.assert_allclose(height, expected)
        self.assertAlmostEqual(height.mean(), source.mean())
        np.testing.assert_allclose(elevation_from_scene({"elevation_um":source+200}, *target), expected+200)
        for bad in ({"elevation_um":[1,2]}, {"elevation_um":[[float("nan")]]}, {"rms_um":-3, "wavelength_mm":2},
                    {"elevation_um":0., "rms_um":3}, {"rms_um":3, "wavelength_mm":0},
                    {"elevation_um":np.array([[1j]])}, {"elevation_um":True},
                    {"rms_um":3, "wavelength_mm":1, "seed":True}):
            with self.assertRaises(ValueError):
                elevation_from_scene(bad, *target)

    def test_uniform_relief_preserves_legacy_stroke_and_fields(self):
        stroke = {"kind":"stroke", "dry_contact":True, "water_ug":60., "full_water_ug":100.,
                  "pigment_ug":{"ultramarine":1.}, "points":[[0,2,3,1],[1.2,6,3,2]]}
        scene = quiet_scene(actions=[stroke])
        plain = Painting(scene).advance_to(4.)
        constant = Painting(dict(scene, relief={"elevation_um":77.})).advance_to(4.)
        np.testing.assert_array_equal(plain.contact, constant.contact)
        for key in ("surface_water","pore_water","surface_pigment","pore_pigment","deposited","pore_deposit"):
            np.testing.assert_array_equal(getattr(plain.sheet, key), getattr(constant.sheet, key))
        self.assertEqual(plain.observe(), constant.observe())
        np.testing.assert_array_equal(plain.image(), constant.image())

    def test_same_height_map_excludes_valleys_from_depleted_brush_contact(self):
        # A stationary contact straddles a step in the paper. Isolate deposition
        # by disabling film levelling, pore uptake, capture and evaporation.
        stroke = {"kind":"stroke", "points":[[0,6,3,3],[2,6,3,3]], "water_ug":100.,
                  "full_water_ug":200., "pigment_ug":{"ultramarine":10.}, "dry_contact":True}
        spec = quiet_scene(actions=[stroke], relief={"elevation_um":[[-120.], [120.]]},
                           paper={"infiltration_per_s":0., "surface_diffusivity_mm2_s":0.,
                                  "evaporation_ug_mm2_s":0.}, paints={"ultramarine":{"capture_per_s":0.}})
        dry = Painting(spec).advance_to(2.)
        valley = dry.sheet.elevation_um < 0
        self.assertGreater(dry.sheet.surface_pigment.sum(),0.)
        np.testing.assert_array_equal(dry.sheet.surface_pigment[:,valley], 0.)
        full = Painting(dict(spec, actions=[dict(stroke,dry_contact=False)])).advance_to(2.)
        self.assertGreater(full.sheet.surface_pigment[:,valley].sum(), 0.)
        self.assertAlmostEqual(dry.sheet.supplied_water_ug+dry.brushes[0].remaining_water_ug,100.)
        with tempfile.TemporaryDirectory() as tmp:
            report = replay(spec, Path(tmp), save_fields=True)
            self.assertEqual(report["relief"]["sampled_sq_um"],120.)
            with np.load(Path(tmp)/"frame-001.npz") as f:
                np.testing.assert_array_equal(f["elevation_um"],dry.sheet.elevation_um)

    def test_imported_valleys_accumulate_water_and_dry_paint_through_the_scene(self):
        p = Painting(quiet_scene(relief={"elevation_um":[[10., 0., 0., 10.]]},
                                 paper={"infiltration_per_s":.1, "surface_diffusivity_mm2_s":2.,
                                        "pore_diffusivity_mm2_s":0., "evaporation_ug_mm2_s":.5}))
        p.apply(5., {"ultramarine":.1})
        valley = p.sheet.elevation_um == 0
        p.advance_to(3.)
        self.assertGreater(p.sheet.surface_water[valley].mean(), p.sheet.surface_water[~valley].mean())
        p.advance_to(200.)
        np.testing.assert_array_equal(p.sheet.surface_water+p.sheet.pore_water,0.)
        self.assertGreater(p.sheet.deposited[0,valley].sum(),p.sheet.deposited[0,~valley].sum())
        np.testing.assert_allclose(p.sheet.balance()["pigment_error_ug"],0.,atol=1.e-11)
