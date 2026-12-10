# SPDX-License-Identifier: MPL-2.0
"""Independent geometric checks for the dry-strip measurements."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

from measure import measure_strip


BASELINE = 600  # First immersed row. The row just above it is one pixel of rise.
PITCH_MM = 0.0315


def straight_strip(dark_height=128, faint_width=16, width=580):
    image = np.full((640, width), 233, dtype=np.uint8)
    image[BASELINE - dark_height - faint_width :, :] = 232
    image[BASELINE - dark_height :, :] = 115
    return image


def run_scan_cli(path):
    return subprocess.run(
        [sys.executable, str(Path(__file__).with_name("measure.py")), str(path),
         "--baseline-y", str(BASELINE), "--condition", "stock"],
        capture_output=True, text=True,
    )


class StripMeasurements(unittest.TestCase):
    def test_straight_front_and_faint_band(self):
        result = measure_strip(straight_strip(), BASELINE, "stock")
        self.assertEqual((result["status_a"], result["status_b"]), ("ok", "ok"))
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 128 * PITCH_MM)
        self.assertAlmostEqual(result["max_rise_at_b_mm"], 144 * PITCH_MM)
        self.assertAlmostEqual(result["max_rise_b_minus_a_mm"], 16 * PITCH_MM)
        self.assertAlmostEqual(result["front_box_dimension_at_a"], 1)
        # Every box interval gives a perfect fit. The paper specifies tie priority.
        self.assertEqual(result["box_fit"]["range_px"], [2, 64])
        for side in (1, 2, 4, 8, 16, 32, 64, 128):
            self.assertEqual(result["box_fit"]["counts"][str(side)], 512 // side)

    def test_dilution_selects_its_own_inclusive_threshold(self):
        image = straight_strip(dark_height=0, faint_width=0)
        image[BASELINE - 20 : BASELINE] = 117
        image[BASELINE - 8 : BASELINE] = 115
        stock = measure_strip(image, BASELINE, "stock")
        diluted = measure_strip(image, BASELINE, "diluted")
        self.assertAlmostEqual(stock["max_rise_at_a_mm"], 8 * PITCH_MM)
        self.assertAlmostEqual(diluted["max_rise_at_a_mm"], 20 * PITCH_MM)
        self.assertAlmostEqual(diluted["max_rise_b_minus_a_mm"], 0)

    def test_rgb_scan_through_cli(self):
        image = np.full((640, 580, 3), 255, dtype=np.uint8)
        image[BASELINE - 120 :] = (0, 255, 0)
        # Published RGB weights give 115 after rounding. Standard Pillow L gives 116.
        image[BASELINE - 100 :] = (101, 144, 7)
        with tempfile.TemporaryDirectory() as directory:
            scan = Path(directory) / "rgb.png"
            Image.fromarray(image).save(scan)
            proc = run_scan_cli(scan)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 100 * PITCH_MM)
        self.assertAlmostEqual(result["max_rise_at_b_mm"], 120 * PITCH_MM)

    def test_grayscale_tiff_through_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            scan = Path(directory) / "strip.tif"
            Image.fromarray(straight_strip()).save(scan)
            proc = run_scan_cli(scan)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 128 * PITCH_MM)
        self.assertAlmostEqual(result["max_rise_b_minus_a_mm"], 16 * PITCH_MM)

    def test_cli_rejects_precision_loss_and_transparency(self):
        with tempfile.TemporaryDirectory() as directory:
            high_depth = Path(directory) / "sixteen-bit.tif"
            Image.fromarray(straight_strip().astype(np.uint16) * 257).save(high_depth)
            transparent = Path(directory) / "transparent.png"
            Image.fromarray(straight_strip()).save(transparent, transparency=115)
            for path, message in ((high_depth, "8-bit"), (transparent, r"transparen|opaque")):
                with self.subTest(path=path.name):
                    proc = run_scan_cli(path)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(proc.stdout, "")
                    self.assertRegex(proc.stderr.lower(), message)

    def test_diagonal_connection_and_detached_speck(self):
        image = np.full((640, 580), 255, dtype=np.uint8)
        for i in range(20):
            image[BASELINE - 1 - i, 100 + i] = 80
        image[BASELINE - 60, 110] = 0
        result = measure_strip(image, BASELINE, "stock")
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 20 * PITCH_MM)
        self.assertAlmostEqual(result["max_rise_at_b_mm"], 20 * PITCH_MM)

    def test_holes_do_not_create_extra_fronts(self):
        image = straight_strip(dark_height=220)
        image[BASELINE - 120 : BASELINE - 15, 110:430] = 255
        result = measure_strip(image, BASELINE, "stock")
        self.assertEqual(result["box_fit"]["counts"]["1"], 512)
        self.assertAlmostEqual(result["front_box_dimension_at_a"], 1)

    def test_comb_front_includes_tooth_sides_at_each_scale(self):
        # Alternating one-pixel-wide teeth expose dark pixels at every height
        # between the two plateaus. Every box at least two pixels wide
        # intersects the contour in every box-row spanning the two levels.
        image = np.full((640, 580), 255, dtype=np.uint8)
        top, bottom = 500, 529
        image[bottom:] = 0
        image[top:bottom, ::2] = 0
        result = measure_strip(image, len(image), "stock")
        left, y0 = result["box_fit"]["window_xy"]
        self.assertEqual((left, y0), (34, 128))
        for side in (2, 4, 8, 16, 32, 64, 128):
            rows = (bottom - y0) // side - (top - y0) // side + 1
            self.assertEqual(result["box_fit"]["counts"][str(side)], (512 // side) * rows)
        # Of the six allowed ranges, 4–32 has the strongest negative
        # correlation. Its four exact counts are 1024, 320, 96 and 32.
        self.assertEqual(result["box_fit"]["range_px"], [4, 32])
        self.assertAlmostEqual(result["front_box_dimension_at_a"], 1.6736965594)

    def test_rises_use_the_entire_central_580_pixels(self):
        image = straight_strip(width=700)
        image[:BASELINE, :50] = 0  # Beyond the centered strip crop.
        image[BASELINE - 150 : BASELINE, 65] = 0  # In the crop, outside the box window.
        result = measure_strip(image, BASELINE, "stock")
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 150 * PITCH_MM)
        self.assertAlmostEqual(result["front_box_dimension_at_a"], 1)

    def test_empty_strip_and_faint_only_strip(self):
        image = np.full((640, 580), 255, dtype=np.uint8)
        result = measure_strip(image, BASELINE, "stock")
        self.assertEqual((result["status_a"], result["status_b"]), ("empty", "empty"))
        self.assertEqual(result["max_rise_at_a_mm"], 0)
        self.assertEqual(result["max_rise_b_minus_a_mm"], 0)
        self.assertIsNone(result["front_box_dimension_at_a"])
        image[BASELINE - 8 :] = 232
        result = measure_strip(image, BASELINE, "stock")
        self.assertEqual((result["status_a"], result["status_b"]), ("empty", "ok"))
        self.assertAlmostEqual(result["max_rise_at_b_mm"], 8 * PITCH_MM)
        self.assertIsNone(result["max_rise_b_minus_a_mm"])

    def test_top_clipping_affects_only_observable_endpoints(self):
        image = straight_strip(dark_height=128, faint_width=0)
        image[: BASELINE - 128] = 232
        result = measure_strip(image, BASELINE, "stock")
        self.assertEqual((result["status_a"], result["status_b"]), ("ok", "clipped"))
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 128 * PITCH_MM)
        self.assertIsNone(result["max_rise_at_b_mm"])
        self.assertAlmostEqual(result["rise_at_b_lower_bound_mm"], BASELINE * PITCH_MM)
        self.assertIsNone(result["max_rise_b_minus_a_mm"])
        self.assertAlmostEqual(result["front_box_dimension_at_a"], 1)
        image[:, 180] = 115
        result = measure_strip(image, BASELINE, "stock")
        self.assertEqual(result["status_a"], "clipped")
        self.assertIsNone(result["max_rise_at_a_mm"])
        self.assertAlmostEqual(result["rise_at_a_lower_bound_mm"], BASELINE * PITCH_MM)
        self.assertIsNone(result["front_box_dimension_at_a"])

    def test_tall_front_retains_rise_when_box_window_cannot_cover_it(self):
        image = np.full((640, 580), 255, dtype=np.uint8)
        image[20:, :290] = 0
        image[575:, 290:] = 0
        result = measure_strip(image, BASELINE, "stock")
        self.assertAlmostEqual(result["max_rise_at_a_mm"], 580 * PITCH_MM)
        self.assertIsNone(result["front_box_dimension_at_a"])

    def test_invalid_geometry_and_bit_depth(self):
        image = straight_strip()
        for scan, baseline in (
            (image[:, :579], BASELINE), (image[:256], 140), (image, 0),
            (image, 641), (image.astype(np.uint16), BASELINE),
        ):
            with self.subTest(shape=scan.shape, dtype=scan.dtype, baseline=baseline):
                with self.assertRaises((TypeError, ValueError)):
                    measure_strip(scan, baseline, "stock")


if __name__ == "__main__":
    unittest.main()
