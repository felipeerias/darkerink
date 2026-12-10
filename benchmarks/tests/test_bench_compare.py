# SPDX-License-Identifier: MPL-2.0
"""Exercise the replay comparator with valid and deliberately damaged physical exports."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np
from PIL import Image

from benchmarks.tools.compare import compare_runs
from reference.painting import replay


class BenchCompareTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.expected = Path(temp.name) / "expected"
        self.candidate = Path(temp.name) / "candidate"
        self.scene = {
            "version": 1, "size_mm": [8, 6], "spacing_mm": .5, "step_s": .2,
            "paper": {"surface_diffusivity_mm2_s": 0, "pore_diffusivity_mm2_s": 0,
                      "infiltration_per_s": 0, "evaporation_ug_mm2_s": 25},
            "paints": {"ultramarine": {"release_per_s": 0}, "cadmium_red": {"release_per_s": 0}},
            "pore_visibility": {"ultramarine": .4},
            "actions": [
                {"kind": "prewet", "time_s": 0, "rect_mm": [.25, .5, .75, 1.25],
                 "layer": "pore", "water_ug_mm2": 4},
                {"kind": "drop", "time_s": 0, "center_mm": [1.25, 1.25], "radius_mm": .5,
                 "water_ug": 3, "pigment_ug": {"ultramarine": 1}},
                {"kind": "stroke", "water_ug": 4, "pigment_ug": {"cadmium_red": 2},
                 "points": [[.2, 3, 3, 0], [.4, 4, 3, 1], [.8, 5, 3, 0]]},
                {"kind": "drop", "time_s": 2, "center_mm": [1.25, 1.25], "radius_mm": .5,
                 "water_ug": 3, "pigment_ug": {"cadmium_red": 2}},
                {"kind": "lift", "time_s": 2, "center_mm": [1.25, 1.25],
                 "radius_mm": .5, "water_ug": 1}],
            "observations_s": [0, 1, 2, 4]}
        replay(self.scene, self.expected, save_fields=True)
        shutil.copytree(self.expected, self.candidate)

    def edit_fields(self, i, change):
        path = self.candidate / f"frame-{i:03d}.npz"
        with np.load(path, allow_pickle=False) as data:
            fields = {key: data[key] for key in data.files}
        change(fields)
        np.savez(path, **fields)

    def edit_manifest(self, change):
        path = self.candidate / "run.json"
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def compare(self, *, self_check=False):
        return compare_runs(self.candidate if self_check else self.expected, self.candidate)

    def test_named_species_and_checkpoint_outputs(self):
        self.scene["paints"] = dict(reversed(self.scene["paints"].items()))
        replay(self.scene, self.candidate, save_fields=True)
        report = self.compare()
        self.assertTrue(report["passed"], report["errors"])
        self.assertEqual([p["time_s"] for p in report["checkpoints"]], [0, 1, 2, 4])
        last = report["checkpoints"][-1]
        self.assertIn("surface_pigment.ultramarine", last["fields"])
        self.assertIn("visible_optical_layers[1].cadmium_red", last["fields"])
        self.assertEqual(last["mass_abs_error_ug"]["brush_0.cadmium_red"], 0.)
        self.assertEqual(last["rgb"]["max_levels"], 0)

    def test_area_preserving_displacement_within_one_quadrant(self):
        def move(fields):
            water = fields["surface_water"]
            self.assertGreater(water[2, 2], water[0, 0])
            water[2, 2], water[0, 0] = water[0, 0], water[2, 2]
        self.edit_fields(0, move)
        report = self.compare()
        self.assertFalse(report["passed"])
        point = report["checkpoints"][0]
        self.assertGreater(point["fields"]["surface_water"]["l1_ug"], 0)
        self.assertEqual(point["mass_abs_error_ug"]["surface_water"], 0)

    def test_swapping_dry_glaze_order_preserves_mass_but_fails(self):
        def swap(fields):
            for field in ("optical_layers", "visible_optical_layers"):
                self.assertGreaterEqual(fields[field].shape[0], 2)
                fields[field] = fields[field][::-1]
        self.edit_fields(3, swap)
        point = self.compare()["checkpoints"][-1]
        self.assertTrue(any("optical_layers[" in s for s in point["errors"]))
        self.assertEqual(point["mass_abs_error_ug"]["deposited.ultramarine"], 0)

    def test_field_integrals_and_scripted_supply_reject_matching_corruption(self):
        # The full manifest and fields must suffice without the rounded CSV.
        (self.candidate / "observations.csv").unlink()
        def wrong_mass(m):
            m["observations"][0]["surface_pigment_ug"][0] += .5
        self.edit_manifest(wrong_mass)
        self.assertIn("field integral", str(self.compare(self_check=True)["errors"]))
        def perturb_field(fields):
            fields["surface_pigment"][0, 2, 2] += .0005
        self.edit_fields(0, perturb_field)
        point = self.compare()["checkpoints"][0]
        self.assertFalse(point["schema_errors"])
        self.assertTrue(point["invariant_errors"]["candidate"])
        self.assertAlmostEqual(point["fields"]["surface_pigment.ultramarine"]["l1_ug"], .0005 * .5**2)
        self.assertEqual(point["rgb"]["max_levels"], 0.)
        self.assertAlmostEqual(point["mass_abs_error_ug"]["surface_pigment.ultramarine"], .5)
        shutil.copyfile(self.expected / "run.json", self.candidate / "run.json")
        def hidden_extra_evaporation(m):
            m["observations"][0]["supplied_water_ug"] += 3
            m["observations"][0]["evaporated_water_ug"] += 3
        self.edit_manifest(hidden_extra_evaporation)
        self.assertIn("scripted water supply", str(self.compare(self_check=True)["errors"]))

    def test_supplied_csv_must_agree_with_full_exports(self):
        path = self.candidate / "observations.csv"
        header, first, *rest = path.read_text().splitlines()
        cells = first.split(",")
        cells[1] = "600"
        path.write_text("\n".join([header, ",".join(cells), *rest]) + "\n")
        self.assertIn("CSV", str(self.compare(self_check=True)["errors"]))

    def test_different_grid_and_action_clock(self):
        def grid(m):
            m["scene"]["spacing_mm"] = .25
        self.edit_manifest(grid)
        self.assertIn("same grid only", str(self.compare()["errors"]))
        shutil.copyfile(self.expected / "run.json", self.candidate / "run.json")
        def earlier_stroke(m):
            m["scene"]["actions"][2]["points"][0][0] = .1
        self.edit_manifest(earlier_stroke)
        self.assertIn("actions", str(self.compare()["errors"]))

    def test_refined_steps_can_be_scored_at_the_same_physical_times(self):
        self.scene["step_s"] /= 2
        replay(self.scene, self.candidate, save_fields=True)
        report = self.compare()
        self.assertFalse(report["passed"])
        self.assertFalse(report["integration_steps"]["matched"])
        self.assertIn("different numerical steps", str(report["errors"]))
        self.assertEqual(len(report["checkpoints"]), len(self.scene["observations_s"]))
        self.assertTrue(all("rgb" in point and "surface_water" in point["fields"] for point in report["checkpoints"]))

    def test_invalid_cells_labels_and_field_metadata(self):
        for key, bad_value, message in (("surface_water", np.nan, "nonfinite"),
                                        ("surface_water", -.1, "negative"),
                                        ("pore_deposit", 1., "exceeds total"),
                                        ("time_s", 3., "time differs"),
                                        ("spacing_mm", 2., "spacing differs")):
            with self.subTest(key=key, value=bad_value):
                shutil.copyfile(self.expected / "frame-000.npz", self.candidate / "frame-000.npz")
                def change(data):
                    data[key].flat[0] = bad_value
                self.edit_fields(0, change)
                self.assertIn(message, str(self.compare()["errors"]))
        shutil.copyfile(self.expected / "frame-000.npz", self.candidate / "frame-000.npz")
        self.edit_fields(0, lambda d: d.update(paints=np.array(["cadmium_red", "cadmium_red"])))
        self.assertIn("species labels", str(self.compare()["errors"]))

    def test_missing_fields_wrong_axis_and_appearance(self):
        self.edit_fields(0, lambda d: d.pop("pore_water"))
        self.edit_fields(1, lambda d: d.update(deposited=d["deposited"].transpose(0, 2, 1)))
        path = self.candidate / "frame-002.png"
        with Image.open(path) as im:
            altered = np.array(im)
        altered[0, 0, 0] ^= 16
        Image.fromarray(altered).save(path)
        report = self.compare()
        self.assertFalse(report["passed"])
        self.assertIn("pore_water", str(report["checkpoints"][0]["errors"]))
        self.assertIn("shape", str(report["checkpoints"][1]["errors"]))
        self.assertEqual(report["checkpoints"][2]["rgb"]["max_levels"], 16)
