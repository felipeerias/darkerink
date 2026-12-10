# SPDX-License-Identifier: MPL-2.0
"""Check the calibration boundary and the saved scan used in the replay."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from baseline import replay
from measure import CONDITIONS, measure_strip


class BaselineReplay(unittest.TestCase):
    def test_saved_scan_reproduces_the_reported_observations(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scan.png"
            report = replay(path)
            with Image.open(path) as image:
                scan = np.array(image)
        for condition, predictions in report["conditions"].items():
            measured = measure_strip(scan, report["baseline_y"], condition)
            for metric, entry in predictions.items():
                self.assertEqual(measured[metric], entry["predicted"])
                self.assertEqual(entry["used_for_fit"], (condition, metric) == ("stock", "max_rise_at_a_mm"))
        self.assertAlmostEqual(report["continuous_rise_mm"], 6.7)
        self.assertAlmostEqual(report["conditions"]["diluted"]["max_rise_at_a_mm"]["predicted"], 6.7095)

    def test_changing_reserved_observation_only_changes_comparison(self):
        metric = "max_rise_at_a_mm"
        # A deliberately wrong diluted target must never alter the simulation.
        with patch.dict(CONDITIONS["diluted"][metric], mean=30.0):
            entry = replay()["conditions"]["diluted"][metric]
        self.assertAlmostEqual(entry["predicted"], 6.7095)
        self.assertAlmostEqual(entry["prediction_minus_observation"], 6.7095 - 30.0)
