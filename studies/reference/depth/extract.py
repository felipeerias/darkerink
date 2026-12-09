# SPDX-License-Identifier: MPL-2.0
"""Read Nicasy et al.'s measurement markers from the native Fig. 7 and 8 rasters."""

import argparse
import csv
import hashlib
from pathlib import Path
from math import ceil, floor

import numpy as np
from PIL import Image
from scipy import ndimage


# Hash the actual figure stream because a repository service can regenerate its PDF cover.
FIG6_SHA256 = "5d66d112bdb831e6439c21a96d5c30d371e35d6e046212c439a3119c52f8db6d"
FIG7_SHA256 = "5b85073124f07db70671b109907de6ccaf71d1931d16110cc7e9fb5cce3ba154"
FIG8_SHA256 = "090936a6247bdc39d784f350c46f8ac0b45c3d412f4c024871c125d154ef3189"


def read_figure(path, checksum):
    if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError(f"Native figure differs from the source calibration: {path}")
    return np.array(Image.open(path))


def front_points(figure):
    # Fig. 7 experimental orange circles. The published guide is a dashed black line.
    r, g, b = figure.transpose((2, 0, 1))
    labelled, _ = ndimage.label((r > 175) & (g > 60) & (g < 200) & (b < 80))
    centres = []
    for y_slice, x_slice in ndimage.find_objects(labelled):
        if x_slice.stop-x_slice.start > 15 and y_slice.stop-y_slice.start > 15:
            centres.append(((x_slice.start + x_slice.stop - 1)/2, (y_slice.start + y_slice.stop - 1)/2))
    if len(centres) != 10:
        raise ValueError("Expected ten orange measurement markers")
    for x, y in sorted(centres):
        # sqrt(s) axis from 0 to 0.35, position axis from 0 to 110 µm.
        time_s = (.35*(x-117.5)/(976.5-117.5))**2
        position_um = 110*(708-y)/(708-16.5)
        yield f"{time_s:.5f}", f"{position_um:.2f}", f"{x:.1f}", f"{y:.1f}"


def swelling_points(figure):
    # Sample every fourth 11.6-ms exposure. Partly superimposed black circles
    # can have ambiguous centres. Save only well-resolved ring patterns.
    axis_y, axis_x = np.ogrid[-11:12, -11:12]
    radius_squared = axis_x**2 + axis_y**2
    ring = (7**2 <= radius_squared) & (radius_squared < 10.5**2)
    centre = radius_squared <= 4**2
    template = ring / ring.sum() - centre / centre.sum()
    black = np.max(figure[:605, :823], axis=2) < 145
    contrast = ndimage.correlate(black.astype(float), template, mode="constant")
    for n in range(4, 69, 4):
        estimated_x = round(104.5 + (819.5-104.5)*(.0116*n/.8))
        window = contrast[205:600, estimated_x-3:estimated_x+4]
        dy, dx = np.unravel_index(np.argmax(window), window.shape)
        if window[dy, dx] < .8:
            continue
        x, y = estimated_x-3+dx, 205+dy
        time_s = .8*(x-104.5)/(819.5-104.5)
        swelling_percent = 40*(580.5-y)/(580.5-250.)
        yield f"{time_s:.5f}", f"{swelling_percent:.2f}", x, y


def late_swelling_envelope(figure):
    # Markers overlap densely on the third segment of Fig. 6b's broken time axis.
    # Keep the whole observed ink envelope, including marker radii.
    r, g, b = figure[360:660, 773:969].astype(float).transpose((2, 0, 1))
    orange = (r > 125) & (g < 175) & (g > 35) & (b < 90) & (r-g > 70)
    y, _ = np.where(orange)
    lo, hi = 360 + y.min(), 360 + y.max()
    return floor(40*(647.5-hi)/(647.5-478.5)), ceil(40*(647.5-lo)/(647.5-478.5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fig6_jpg", type=Path)
    parser.add_argument("fig7_jpg", type=Path)
    parser.add_argument("fig8_jpg", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="directory for the two numerical CSVs")
    args = parser.parse_args()
    for name, observable, points in (
            ("front", "front_um", front_points(read_figure(args.fig7_jpg, FIG7_SHA256))),
            ("swelling", "swelling_percent", swelling_points(read_figure(args.fig8_jpg, FIG8_SHA256)))):
        with (args.output / f"{name}.csv").open("w", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(("time_s", observable, "x_px", "y_px"))
            writer.writerows(points)
    lower, upper = late_swelling_envelope(read_figure(args.fig6_jpg, FIG6_SHA256))
    with (args.output / "late-swelling.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("time_start_s", "time_end_s", "lower_percent", "upper_percent"))
        writer.writerow((2000, 8000, lower, upper))
