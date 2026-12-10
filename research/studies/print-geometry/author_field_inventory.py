# SPDX-License-Identifier: MPL-2.0
"""Estimate in-sheet water from the native simulation plot in Murali Fig. 3.14a."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image


THESIS_SHA256 = "40b03f07000d3cdf7a48cfde1215da12df840192ecff4f04c31b261e8b0e3c60"
SHEET_UG_MM2 = 77.0


def read_native_field(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != THESIS_SHA256:
        raise ValueError("Expected the cited TU/e thesis PDF with the original embedded figures")
    with tempfile.TemporaryDirectory() as directory:
        prefix = Path(directory) / "fig314"
        subprocess.run(["pdfimages", "-f", "63", "-l", "63", "-png", pdf, prefix], check=True)
        with Image.open(prefix.with_name("fig314-002.png")) as image:
            if image.size != (2618, 1000):
                raise ValueError("Expected the original 150 s COMSOL moisture plot")
            return np.array(image.convert("RGB"), dtype=float)


def inventory(image):
    # Lower horizontal axis: 0 and 20 mm. Left vertical axis: 14 and 0 mm.
    # The native plot also labels its 20 mm vertical contour in metres (0.02).
    x0, x20 = 599.5, 1195.5
    y14, y0 = 155.5, 571.5
    dx = 20 / (x20 - x0)
    dy = 14 / (y0 - y14)

    # Interior of the grey legend beside its labelled ticks, clear of black tick strokes.
    green = image[:, :, 1]
    ticks = green[[270, 408, 546, 684, 822], 2486]
    moisture = np.array([1., .8, .6, .4, .2])
    slope, intercept = np.polyfit(ticks, moisture, 1)
    dry = np.median(green[150:350, 1500:1900])
    if np.max(np.abs(slope * ticks + intercept - moisture)) > .005:
        raise ValueError("Unexpected greyscale legend calibration")

    # The plot box above the white symmetry plane. Frames and labels are outside.
    # The centreline transition into the white half-plane lies between rows 572 and 573.
    # The green channel suppresses red overprinting. Keep signed differences from dry.
    rows = slice(76, 573)
    excess = (green[rows, 136:2080] - dry) * slope
    full_area_per_pixel = 2 * dx * dy

    def mass_mg(field):
        return float(np.sum(field)) * full_area_per_pixel * SHEET_UG_MM2 / 1000

    # Bracket the annotated x=20 mm contour with two unmarked neighbouring columns.
    widths = []
    line_masses = []
    centres = []
    for column in (1188, 1201):
        profile = (green[rows, column] - dry) * slope
        half = profile[-1] / 2
        index = np.flatnonzero(profile >= half)[0]
        offset = (half - profile[index - 1]) / (profile[index] - profile[index - 1])
        crossing = rows.start + index - 1 + offset
        widths.append(2 * (572.5 - crossing) * dy)
        line_masses.append(2 * np.sum(profile) * dy * SHEET_UG_MM2)
        centres.append(slope * green[572, column] + intercept)

    # Separate calibration using the grey contrast between the dry sheet and the
    # saturated source interior. Eq. 3.17 gives the ambient at 30% RH.
    saturated = np.median(green[568:573, 592:607])
    ambient = slope * dry + intercept
    k_aw = .85 * .30
    gab_ambient = .061 * 18.647 * k_aw / ((1 - k_aw) * (1 + (18.647 - 1) * k_aw))
    source_slope = (.99 * 1.21 - gab_ambient) / (saturated - dry)
    nominal_mg = 26 * 150 / 1000
    prewet_upper_mg = math.pi * .5**2 * 94 / 1000
    return {
        "pixel_mm_xy": [dx, dy],
        "legend_kg_per_kg_per_grey": slope,
        "far_field_kg_per_kg": ambient,
        "gab_ambient_kg_per_kg": gab_ambient,
        "native_half_field_mg": mass_mg(excess) / 2,
        "mirrored_field_mg": mass_mg(excess),
        "mirrored_with_saturated_source_calibration_mg": mass_mg(excess) * source_slope / slope,
        "mirrored_after_rounding_down_to_0p2_kg_per_kg_mg": mass_mg(.2 * np.floor(excess / .2)),
        "near_x20_full_width_mm": widths,
        "near_x20_absolute_centre_kg_per_kg": centres,
        "near_x20_full_line_mass_ug_per_mm": line_masses,
        "nominal_deposited_mg": nominal_mg,
        "maximum_initial_disk_added_mg": prewet_upper_mg,
        "field_to_nominal_deposit_ratio": mass_mg(excess) / nominal_mg,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("thesis_pdf", type=Path)
    args = parser.parse_args()
    print(json.dumps(inventory(read_native_field(args.thesis_pdf)), indent=2))
