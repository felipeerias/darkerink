# SPDX-License-Identifier: MPL-2.0
import unittest
from unittest.mock import patch

import numpy as np

from benchmarks.tools import evidence


class PhysicalEvidenceTests(unittest.TestCase):
    def test_report_keeps_censoring_and_calibration_separate(self):
        cases = evidence.evidence_report()["cases"]
        self.assertEqual(len(cases), len({r["id"] for r in cases}))
        for case in cases:
            with self.subTest(study=case["study"]):
                self.assertTrue((evidence.BENCHMARKS.parent / case["study"]).is_file())
        frames = evidence.one(cases, id="fabriano-prewetted-spread")["readings"]
        self.assertEqual(len(frames), 6)
        for frame in frames:
            if frame["stage"] == "I":
                self.assertNotIn("signed_error", frame)
                self.assertEqual(frame["observation_kind"], "lower_bound")
            else:
                self.assertIn("signed_error", frame)
        ink = evidence.one(cases, id="japanese-ink-strip")["readings"]
        self.assertEqual([(r["preparation"], r["observable"]) for r in ink
                          if r["role"] == "calibration_target"], [("stock", "dark_rise")])
        spectra = evidence.one(cases, id="dry-watercolour-mixtures")
        self.assertEqual((spectra["swatches"], spectra["mode"]), (348, "archived_rounded_scores"))
        self.assertEqual(spectra["scores"], {"reflectance_rmse": .1093, "mean_delta_e76": 11.34,
                                            "p90_delta_e76": 23.96})

    def test_missing_or_duplicated_physical_case_cannot_pass(self):
        rows = [{"id": "a"}, {"id": "a"}]
        for key in ("a", "b"):
            with self.assertRaises(ValueError):
                evidence.one(rows, id=key)

    def test_spatial_shape_reports_upper_bounds_and_unreachable_apices(self):
        rows = evidence.strip_shape_evidence()["readings"]
        self.assertEqual(len(rows), 9)
        unreachable = evidence.one(rows, preparation="diluted", trial="stock_mobility", print_contrast_fraction=.5)
        self.assertEqual(unreachable["seeds_reaching_apex"], 0)
        self.assertIsNone(unreachable["maximum_model_upper_bound_mm"])
        fit = evidence.one(rows, preparation="diluted", trial="fit_dilute_pale", print_contrast_fraction=.5)
        self.assertEqual((fit["seeds_reaching_apex"], fit["simulated_seeds"]), (5, 5))
        self.assertGreater(fit["observed_span_mm"], fit["maximum_model_upper_bound_mm"])

    def test_new_fabriano_controls_report_their_transfer_and_geometry(self):
        rows = evidence.spread_evidence()["open_path_storage"]["readings"]
        self.assertEqual([r["role"] for r in rows].count("calibration_target"), 1)
        early = evidence.one(rows, stage="III", deposition="early")
        late = evidence.one(rows, stage="III", deposition="late")
        self.assertEqual(early["role"], "calibration_target")
        self.assertEqual(late["predicted"], early["predicted"])
        self.assertGreater(late["signed_error"], 10.)
        self.assertNotIn("signed_error", evidence.one(rows, stage="I", deposition="early"))
        plates = evidence.rim_evidence()["outline_control"]["panels"]
        self.assertEqual([p["column"] for p in plates], list(range(1, 8)))
        self.assertIsNone(plates[2]["observed_edge_aligned"]["width_R"])
        self.assertIsNotNone(plates[2]["thin_boundary_edge_aligned"]["width_R"])

    def test_swapping_measured_rim_intensities_is_detected(self):
        radius, measured, gain = evidence.wash_research.profile_observations()
        with patch.object(evidence.wash_research, "profile_observations",
                          return_value=(radius, np.roll(measured, 1), gain)):
            with self.assertRaisesRegex(ValueError, "radii disagree"):
                evidence.rim_evidence()
