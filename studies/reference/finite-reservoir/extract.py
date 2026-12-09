# SPDX-License-Identifier: MPL-2.0
"""Read the red front markers from the native Figure 2 raster in Rath and Toley v1."""
import argparse
import csv
import sys

import numpy as np
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="1217 × 342 native raster from PDF page 14")
    args = parser.parse_args()
    image = np.array(Image.open(args.image).convert("RGB"), dtype=int)
    if image.shape != (342, 1217, 3):
        parser.error("Use the original 1217 × 342 raster")
    red, green, _ = image.transpose(2, 0, 1)
    marker = (red > 140) & (red - green > 65) & (green < 140)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["marker_x_px", "marker_y_px", "time_s", "front_mm"])
    centre_columns = [899, 913, 927, 941, 955, 969, 983, 997, 1011,
                      1025, 1040, 1054, 1068, 1082, 1096, 1110, 1124, 1138]
    for x in centre_columns:
        # The legend lies below the late-time markers.
        rows = np.flatnonzero(marker[80:(180 if x > 979 else 260), x]) + 80
        if not 5 <= len(rows) <= 9:
            raise ValueError(f"Unexpected marker extent at x={x}")
        y = (rows[0] + rows[-1]) / 2
        # The drawn vertical ticks in this figure have slightly unequal spacing.
        if y < 102:
            front = 60 + (102 - y) * 20 / (160.5 - 102)
        else:
            front = np.interp(y, (102., 160.5, 223.5, 289.5), (60., 40., 20., 0.))
        time_s = round((x - 888.5) * 600 / (1169.5 - 888.5))
        writer.writerow([x, y, time_s, f"{front:.2f}"])


if __name__ == "__main__":
    main()
