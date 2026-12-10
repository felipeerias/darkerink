# SPDX-License-Identifier: MPL-2.0
"""Conditional strip-width estimate from the four photographs in Rath and Toley Fig. 2A."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import median_filter


# Centre rows of paper and rows in the ruled background above it, measured in
# the full 1217 × 342 native raster. Individual panels have small crop shifts.
FRAMES = ((135, 104, 86), (390, 160, 142), (435, 218, 199), (530, 276, 256))
COLOUR_LEVELS = (.1, .25, .5, .6, .75)


def scan_frame(image, time_s, y, background_y):
    grey = image.mean(axis=2)
    red = image[:, :, 0]
    yellow = (red - image[:, :, 2]) / np.maximum(red, 1.)
    colour = median_filter(np.median(yellow[y-4:y+5], axis=0), size=5)
    wet, dry = np.median(colour[135:172]), np.median(colour[322:366])
    colour = (colour - dry) / (wet - dry)
    front = {}
    for level in COLOUR_LEVELS:
        crossings = np.flatnonzero((colour[175:317] >= level) & (colour[176:318] < level)) + 175
        i = crossings[-1]
        front[level] = i + (level - colour[i]) / (colour[i+1] - colour[i])

    # The dark top and bottom stripes have finite thickness. Use both the
    # inner light-to-dark boundaries and the outside limits as sensitivities.
    edges = []
    for x in range(165, 306):
        top = np.flatnonzero(grey[y-15:y-7, x] < 95) + (y-15)
        bottom = np.flatnonzero(grey[y+7:y+15, x] < 95) + (y+7)
        if top.size and bottom.size:
            edges.append([bottom.min() - top.max() - 1, (bottom.min() + bottom.max() - top.min() - top.max())/2,
                          bottom.max() - top.min() + 1])
    # Subtract a running background to isolate the fixed dark graduation lines.
    ruler = np.mean(grey[background_y-1:background_y+2], axis=0)
    return {"time": time_s, "widths": np.median(edges, axis=0), "front": front,
            "ruler": ruler - median_filter(ruler, size=15)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raster", help="Native 1217 × 342 RGB Figure 2 image from the preprint")
    args = parser.parse_args()
    image = np.asarray(Image.open(args.raster).convert("RGB"), dtype=float)
    if image.shape != (342, 1217, 3):
        parser.error("Expected the native 1217 × 342 Figure 2 raster")
    with Path(__file__).with_name("front.csv").open(newline="") as f:
        markers = list(csv.DictReader(f))
    times = [float(r["time_s"]) for r in markers]
    positions = [float(r["front_mm"]) for r in markers]
    frames = [scan_frame(image, *frame) for frame in FRAMES]
    photographed_at = [f["time"] for f in frames]
    measured = np.interp(photographed_at, times, positions)
    x = np.arange(133, 369)
    shifts = []
    for frame in frames:
        scores = [np.corrcoef(frames[0]["ruler"][x], frame["ruler"][x+d])[0, 1] for d in range(-6, 7)]
        shifts.append(np.argmax(scores) - 6)
    print("Frame times (s):", photographed_at)
    print("Horizontal ruler registration shifts (pixels):", shifts)
    print("Fig. 2C positions interpolated to the four frame times (mm):", np.round(measured, 2))
    widths = np.median([f["widths"] for f in frames], axis=0)
    print("Paper span between inner edges, centres and outer edges (pixels):", widths)
    print("Colour level | edge advance (px) | width inner/centre/outer (mm) | 390/435 s residuals (mm)")
    for level in COLOUR_LEVELS:
        front = np.array([f["front"][level] for f in frames]) - shifts
        travel = front[-1] - front[0]
        mm_per_px = (measured[-1] - measured[0]) / travel
        residuals = measured[0] + (front - front[0])*mm_per_px - measured
        inner, centre, outer = widths * mm_per_px
        print(f"{level:5.2f}          {travel:6.2f}             {inner:5.2f}/{centre:5.2f}/{outer:5.2f}"
              f"               {residuals[1]:+5.2f}/{residuals[2]:+5.2f}")


if __name__ == "__main__":
    main()
