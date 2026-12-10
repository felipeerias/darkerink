# SPDX-License-Identifier: MPL-2.0
"""Check the causal contrasts and physical states of the neutral v1 replay cases."""
import json
from pathlib import Path
import unittest

import numpy as np

from .painting import Painting


SCENES = Path(__file__).with_name("benchmarks") / "scenes"


class BenchmarkSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {}
        cls.history = {}
        for path in sorted(SCENES.glob("*.json")):
            p = Painting(json.loads(path.read_text()))
            history = {}
            for t in p.observations:
                p.advance_to(t)
                history[t] = p.observe()
            cls.runs[path.stem] = p
            cls.history[path.stem] = history

    def test_each_case_has_physical_checkpoints_and_conserves_solid_mass(self):
        for name, p in self.runs.items():
            with self.subTest(name=name):
                self.assertGreaterEqual(len(p.observations), 4)
                for time, row in self.history[name].items():
                    self.assertEqual(time, row["time_s"])
                    self.assertLess(abs(row["water_error_ug"]), 1.e-8)
                    np.testing.assert_allclose(row["pigment_error_ug"], 0., atol=1.e-9, rtol=0.)
                if name != "brush-deposit-only":
                    for field in (p.sheet.pore_water, p.sheet.surface_water, p.sheet.surface_pigment,
                                  p.sheet.pore_pigment):
                        np.testing.assert_array_equal(field, 0.)
                final = p.observe()
                inventories = [final[k] for k in ("deposited_ug", "lifted_pigment_ug", "surface_pigment_ug",
                                                  "pore_pigment_ug")]
                np.testing.assert_allclose(np.sum(inventories, axis=0),
                                           final["supplied_pigment_ug"], atol=1.e-9, rtol=0.)
                image = p.image()
                self.assertEqual(image.shape, (*p.sheet.shape, 3))
                if name == "dry-idle":
                    self.assertTrue(np.all(image == image[0, 0]))
                    self.assertEqual(final["supplied_water_ug"], 0.)
                    np.testing.assert_array_equal(p.sheet.deposited, 0.)
                else:
                    self.assertGreater(np.ptp(image.astype(int), axis=(0, 1)).max(), 0)
                    self.assertGreater(min(final["supplied_pigment_ug"]), 0.)

    def test_dose_is_off_centre_and_preparations_change_only_compartment(self):
        bare = self.runs["finite-drop"].scene
        p = Painting(bare)
        dose = bare["actions"][0]
        p.advance_to(dose["time_s"])
        water = p.sheet.surface_water
        self.assertAlmostEqual(water.sum()*p.spacing**2, dose["water_ug"])
        np.testing.assert_allclose([np.average(grid, weights=water) for grid in (p.x, p.y)],
                                   dose["center_mm"], atol=.03)
        a, b = (self.runs[name] for name in ("prewet-surface", "prewet-pore"))
        first, second = a.scene["actions"], b.scene["actions"]
        self.assertEqual(first[1:], bare["actions"])
        self.assertEqual([{**first[0], "layer":"pore"}, *first[1:]], second)
        self.assertEqual(a.scene["paper"], b.scene["paper"])
        wet = self.history["prewet-surface"][0.]
        internal = self.history["prewet-pore"][0.]
        self.assertAlmostEqual(wet["supplied_water_ug"], 408.)
        self.assertAlmostEqual(wet["surface_water_ug"], internal["pore_water_ug"])
        self.assertEqual(wet["pore_water_ug"], internal["surface_water_ug"])
        self.assertGreater(np.abs(a.sheet.deposited-b.sheet.deposited).sum()*p.spacing**2, .1)

    def test_uniform_flood_is_dense_and_obeys_uniform_loss_before_the_drops(self):
        p = Painting(self.runs["flooded-sheet"].scene)
        np.testing.assert_allclose(p.sheet.surface_water, 18.)
        p.advance_to(1.)
        self.assertTrue(np.all(p.sheet.surface_water > 0.))
        self.assertTrue(np.all(p.sheet.pore_water > 0.))
        # On a homogeneous floating film, each cell supplies exactly the
        # areal evaporative demand while uptake only exchanges reservoirs.
        np.testing.assert_allclose(p.sheet.surface_water+p.sheet.pore_water, 18.-.95, atol=1.e-10, rtol=0.)
        self.assertAlmostEqual(p.sheet.evaporated_water_ug, .95*20*16)
        p.advance_to(4.5)
        self.assertTrue(np.all(p.sheet.surface_water > 0.))
        np.testing.assert_allclose(p.sheet.supplied_pigment_ug, [4.05, 3.8], atol=1.e-12)
        for field in p.sheet.surface_pigment:
            self.assertGreater(np.ptp(field), 0.)

    def test_crossing_keeps_contact_source_fixed_and_resolves_tooth(self):
        flat, tooth = (self.runs[name] for name in ("wet-cross-flat", "wet-cross-tooth"))
        self.assertEqual(flat.scene["paper"], tooth.scene["paper"])
        self.assertEqual(flat.scene["actions"], tooth.scene["actions"])
        self.assertEqual(flat.scene["paints"], tooth.scene["paints"])
        self.assertEqual(flat.sheet.elevation_um.std(), 0.)
        self.assertAlmostEqual(tooth.sheet.elevation_um.std(), .5, delta=.05)
        for t in flat.observations:
            a, b = (self.history[name][t] for name in ("wet-cross-flat", "wet-cross-tooth"))
            self.assertAlmostEqual(a["supplied_water_ug"], b["supplied_water_ug"])
            np.testing.assert_allclose(a["supplied_pigment_ug"], b["supplied_pigment_ug"], atol=1.e-12)
        for p in (flat, tooth):
            masses = p.sheet.deposited
            unit = masses/masses.sum(axis=(1, 2), keepdims=True)
            self.assertGreater(np.minimum(unit[0], unit[1]).sum(), .05)
        self.assertGreater(np.abs(flat.sheet.deposited-tooth.sheet.deposited).sum()*flat.spacing**2, .1)

    def test_turn_transfers_at_edge_and_keeps_its_load_in_air(self):
        p = self.runs["brush-turn-edge"]
        stroke = p.scene["actions"][0]
        at_edge = Painting(p.scene).advance_to(.8).sheet
        colour = at_edge.deposited+at_edge.surface_pigment+at_edge.pore_pigment
        self.assertGreater(colour[:, :, 0].sum(), 0.)
        steps = self.history["brush-turn-edge"]
        self.assertGreater(steps[3.6]["supplied_water_ug"], steps[2.3]["supplied_water_ug"])
        self.assertEqual(steps[3.6]["supplied_water_ug"], steps[4.4]["supplied_water_ug"])
        self.assertGreater(steps[6.4]["supplied_water_ug"], steps[4.4]["supplied_water_ug"])
        remaining, = steps[6.4]["brush_remaining_water_ug"]
        self.assertGreater(remaining, 0.)
        self.assertAlmostEqual(remaining+steps[6.4]["supplied_water_ug"], stroke["water_ug"])

    def test_brush_only_gives_the_cumulative_delivered_field_at_each_checkpoint(self):
        source = Painting(self.runs["brush-deposit-only"].scene)
        coupled = self.runs["brush-turn-edge"]
        self.assertEqual(source.scene["actions"], coupled.scene["actions"])
        self.assertEqual(source.observations, coupled.observations)
        previous_water = np.zeros_like(source.sheet.surface_water)
        previous_colour = np.zeros_like(source.sheet.surface_pigment)
        for t in source.observations:
            source.advance_to(t)
            actual, expected = source.observe(), self.history["brush-turn-edge"][t]
            for key in ("supplied_water_ug", "supplied_pigment_ug", "brush_remaining_water_ug",
                        "brush_remaining_pigment_ug"):
                np.testing.assert_allclose(actual[key], expected[key], atol=1.e-10, rtol=0.)
            self.assertTrue(np.all(source.sheet.surface_water >= previous_water))
            self.assertTrue(np.all(source.sheet.surface_pigment >= previous_colour))
            np.testing.assert_allclose(source.sheet.surface_water.sum()*source.spacing**2,
                                       expected["supplied_water_ug"], atol=1.e-10)
            np.testing.assert_allclose(source.sheet.surface_pigment.sum(axis=(1, 2))*source.spacing**2,
                                       expected["supplied_pigment_ug"], atol=1.e-10)
            for field in (source.sheet.pore_water, source.sheet.pore_pigment,
                          source.sheet.deposited, source.sheet.pore_deposit):
                np.testing.assert_array_equal(field, 0.)
            previous_water = source.sheet.surface_water.copy()
            previous_colour = source.sheet.surface_pigment.copy()
        self.assertGreater(previous_water.sum(), 0.)
        self.assertEqual(source.sheet.evaporated_water_ug, 0.)

    def test_dilution_matches_nonvolatile_fraction_at_equal_carrier(self):
        runs = [self.runs[k] for k in ("ink-stock", "ink-dilute")]
        doses = [r.scene["actions"][0] for r in runs]
        self.assertEqual(doses[0]["water_ug"], doses[1]["water_ug"])
        for dose, fraction in zip(doses, (.145, .007)):
            mass = dose["pigment_ug"]["carbon"]
            self.assertAlmostEqual(mass/(dose["water_ug"]+mass), fraction)
        ratio = doses[0]["pigment_ug"]["carbon"]/doses[1]["pigment_ug"]["carbon"]
        np.testing.assert_allclose(runs[0].sheet.deposited, ratio*runs[1].sheet.deposited, atol=1.e-12)
        self.assertLess(runs[0].image().sum(), runs[1].image().sum())

    def test_rewetting_and_blottable_pigment(self):
        fixed, mobile = (self.runs[k] for k in ("rewet-permanent", "rewet-mobile"))
        self.assertEqual(fixed.scene["actions"], mobile.scene["actions"])
        for name in ("rewet-permanent", "rewet-mobile"):
            history = self.history[name]
            self.assertEqual(history[140.]["surface_water_ug"]+history[140.]["pore_water_ug"], 0.)
            self.assertAlmostEqual(history[141.]["surface_water_ug"], 135.)
        self.assertGreater(fixed.sheet.lifted_water_ug, 0.)
        self.assertAlmostEqual(fixed.sheet.lifted_water_ug, mobile.sheet.lifted_water_ug)
        self.assertEqual(fixed.sheet.lifted_pigment_ug[0], 0.)
        self.assertGreater(mobile.sheet.lifted_pigment_ug[0], .05)

    def test_equal_local_optical_masses_give_three_distinct_colours(self):
        wet, blue, yellow = (self.runs[k] for k in ("wet-mix", "glaze-blue-over-yellow", "glaze-yellow-over-blue"))
        self.assertEqual(len(wet.glazes), 0)
        for glaze in (blue, yellow):
            self.assertEqual(len(glaze.glazes), 1)
            np.testing.assert_allclose(wet.sheet.deposited, glaze.sheet.deposited, atol=1.e-12)
        for a, b in ((blue, yellow), (wet, blue), (wet, yellow)):
            self.assertGreater(np.abs(a.image().astype(int)-b.image()).max(), 5)

    def test_holdout_exercises_local_history_and_partial_lifting(self):
        p = self.runs["holdout-asymmetric"]
        self.assertEqual(p.sheet.shape, (30, 45))
        self.assertEqual(len(p.names), 3)
        self.assertGreater(len(p.glazes), 0)
        row = p.observe()
        self.assertGreater(row["lifted_water_ug"], 0.)
        self.assertGreater(row["lifted_pigment_ug"][p.names.index("permanent_carmin")], 0.)
        self.assertEqual(row["lifted_pigment_ug"][p.names.index("carbon")], 0.)
        self.assertGreater(p.sheet.pore_deposit[p.names.index("carbon")].sum(), 0.)
