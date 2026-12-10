# SPDX-License-Identifier: MPL-2.0
"""Estimate relief at two sampling scales from Duncan et al. (2022), Fig. 2a.

Pass the publisher's original 2000 × 962 Fig. 2 JPEG, or omit the path to
retrieve it. Only aggregate measurements are printed. DOI 10.1017/S1551929521001516.
"""
import argparse
import hashlib
import html
import io
from pathlib import Path
import re
from urllib.request import urlopen

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree


ARTICLE = "https://oup.silverchair-cdn.com/article-minimal/6813966"
SHA256 = "a79a73d0a715d1e1db6ce60c076e233c1763025c66e4171767c0777954515550"
CELL_UM = 100.
# (left, top, right, bottom), half-open, zero-based in the publisher JPEG.
# These overlap but avoid the black 'a', scale bar, lettering and panel edges.
CROPS = {
    "middle strip": (4, 82, 594, 382),
    "upper right": (76, 4, 594, 382),
    "lower left": (4, 82, 448, 444),
}


def publisher_jpeg():
    with urlopen(ARTICLE, timeout=30) as response:
        article = html.unescape(response.read().decode())
    # The publisher embeds the signed full-size JPEG URL inside its slide link.
    match = re.search(r'(https://oup\.silverchair-cdn\.com/[^"<> ]+/s1551929521001516_fig2'
                      r'\.jpeg\?[^"<> ]+?)&sec=', article)
    if match is None:
        raise ValueError("Could not locate the publisher's full-sized Figure 2 JPEG")
    with urlopen(match.group(1), timeout=30) as response:
        return response.read()


def remove_plane(field):
    # On a complete rectangular raster the two centred coordinate vectors
    # are orthogonal, so each least-squares tilt can be recovered separately.
    y, x = np.indices(field.shape, dtype=float)
    x -= x.mean()
    y -= y.mean()
    return (field - field.mean()
            - x * (field * x).sum() / (x * x).sum()
            - y * (field * y).sum() / (y * y).sum())


def paired_reading(heights, cell_px, phase_x, phase_y):
    # Compare pixel and area-average Sq on exactly the same full-cell footprint.
    rows = (heights.shape[0] - phase_y) // cell_px
    cols = (heights.shape[1] - phase_x) // cell_px
    patch = heights[phase_y:phase_y + rows * cell_px, phase_x:phase_x + cols * cell_px]
    levelled = remove_plane(patch)
    means = levelled.reshape(rows, cell_px, cols, cell_px).mean(axis=(1, 3))
    dy, dx = np.gradient(means, CELL_UM, edge_order=1)
    rms_slope = np.sqrt(np.mean(dx**2 + dy**2))
    return cols, rows, levelled.std(), means.std(), rms_slope


def measure(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Expected the original Figure 2 JPEG (see SHA256 in this script)")
    with Image.open(io.BytesIO(data)) as source:
        image = np.array(source.convert("RGB"))

    # One median RGB triplet per interior colour-bar row. Printed tick centres
    # at y=48 and 437.3 indicate 50 and 0 µm. The palette extends slightly above 50.
    legend_rows = np.arange(43, 438)
    palette = np.median(image[legend_rows, 617:635], axis=1)
    legend_heights = (437.3 - legend_rows) * 50 / (437.3 - 48)
    tree = cKDTree(palette)
    # The black 250 µm bar occupies x=486..580 inclusive at y=431: 95 px.
    cell_px = round(CELL_UM * 95 / 250)
    print(f"SHA256 {SHA256}; {cell_px} figure pixels per 100 µm cell")
    print("crop / grid phase (px) / cells / pixel Sq (µm) / cell-average Sq (µm) "
          "/ cell-average RMS slope (µm/µm)")
    for name, (left, top, right, bottom) in CROPS.items():
        distances, nearest = tree.query(image[top:bottom, left:right])
        heights = legend_heights[nearest]
        print(f"{name}: ROI ({left}, {top})–({right}, {bottom}), "
              f"95th percentile RGB distance to legend {np.percentile(distances, 95):.1f} "
              f"on 0–255 RGB channels")
        for dy in (0, cell_px // 2):
            for dx in (0, cell_px // 2):
                cols, rows, fine_sq, cell_sq, slope = paired_reading(heights, cell_px, dx, dy)
                print(f"  ({dx:2}, {dy:2})   {cols} × {rows}   {fine_sq:.3f}   "
                      f"{cell_sq:.3f}   {slope:.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure_jpeg", type=Path, nargs="?")
    args = parser.parse_args()
    measure(args.figure_jpeg.read_bytes() if args.figure_jpeg else publisher_jpeg())
