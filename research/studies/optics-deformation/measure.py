# SPDX-License-Identifier: MPL-2.0
"""Read the paired glaze photograph and the unannotated beam-strip photographs."""
import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter


COLOURS = ["Hansa Yellow Light", "New Gamboge", "Pyrrol Scarlet", "Quinacridone Rose",
           "French Ultramarine", "Phthalo Blue"]
# Positions on a 500-pixel-wide preview; source stored at 1440 px.
X = [137, 189, 238, 290, 339, 389]
Y = [73, 121, 171, 221, 271, 318]
X_GAPS = [165, 215, 266, 314, 363]
Y_GAPS = [97, 146, 197, 246, 296]
GLAZE_SHA = "765b209d5bef87bdad0f3a718b8a7a9a4a34e770296ed169d81e18056d3af86d"
BEAM_SHA = "41c884a826943c042d811ff481094d7003102b82b932e0c59cfbbf4fd4030820"


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Source differs from the archived edition: {path}")


def glaze(path):
    checked(path, GLAZE_SHA)
    pixels = np.asarray(Image.open(path).convert("RGB"), float)
    scale = pixels.shape[1] / 500

    def patch(x, y, radius):
        x0, x1, y0, y1 = (round(v*scale) for v in (x-radius, x+radius, y-radius, y+radius))
        return np.median(pixels[y0:y1, x0:x1], axis=(0, 1))

    def distance(a, b):
        return round(float(np.sqrt(np.mean((a-b)**2))), 2)

    patches = np.array([[patch(x, y, 6) for x in X] for y in Y])
    pairs = []
    for a, b in combinations(range(6), 2):
        rgb_ab, rgb_ba = patches[a,b], patches[b,a]
        offsets = [distance(patch(X[b]+dx, Y[a]+dy, 4), patch(X[a]+dx, Y[b]+dy, 4))
                   for dx in [-4, 0, 4] for dy in [-4, 0, 4]]
        pairs.append({"first": COLOURS[a], "second": COLOURS[b],
                      "first_under_second_rgb": rgb_ab.tolist(),
                      "second_under_first_rgb": rgb_ba.tolist(),
                      "rms_rgb_levels": distance(rgb_ab, rgb_ba),
                      "offset_range": [min(offsets), max(offsets)]})
    # Unoverlapped sections of each horizontal first pass and vertical second pass.
    controls = []
    for i, colour in enumerate(COLOURS):
        first = np.median([patch(x, Y[i], 1.5) for x in X_GAPS], axis=0)
        second = np.median([patch(X[i], y, 1.5) for y in Y_GAPS], axis=0)
        controls.append({"paint": colour, "first_rgb": first.tolist(), "second_rgb": second.tolist(),
                         "rms_rgb_levels": distance(first, second)})
    # Intersections of the horizontal and vertical gaps contain bare paper.
    gaps = np.array([patch(x, y, 1.5) for y in Y_GAPS for x in X_GAPS])
    brightness = gaps.mean(axis=1)
    blank = {"patch_count": len(gaps), "median_rgb": np.median(gaps, axis=0).tolist(),
             "darkest_mean_rgb": gaps[brightness.argmin()].tolist(),
             "brightest_mean_rgb": gaps[brightness.argmax()].tolist()}
    return {"reversed_pairs": pairs, "same_paint_single_passes": controls, "bare_paper": blank}


def beam(path):
    checked(path, BEAM_SHA)
    with TemporaryDirectory() as temp:
        prefix = Path(temp) / "strip"
        subprocess.run(["pdfimages", "-f", "9", "-l", "9", "-png", path, prefix], check=True)
        files = sorted(Path(temp).glob("strip-*.png"), reverse=True)
        if len(files) != 4:
            raise ValueError("Expected four embedded beam images in Fig. 9")
        records = []
        for file, t, wet in zip(files, [3.1, 14.3, 37.7, 66.], [5., 10., 15., 20.]):
            im = np.asarray(Image.open(file).convert("L"), float)
            height, width = im.shape
            # Bright paper against dark backdrop. Median in x suppresses fine
            # texture without shifting a gently sloping centreline vertically.
            smooth = gaussian_filter(im, (1.5, 5.))
            feature = smooth - median_filter(smooth, size=(31, 1))
            centres = np.argmax(feature[55:150], axis=0) + 55
            centres = median_filter(centres, 15)
            middle = centres[width//10:9*width//10]
            # Fig. 9 plots +4 to -4 mm over the image height, zero at centre.
            apex_y = np.percentile(middle, 2)
            fixed_y = np.median(centres[int(.91*width):int(.97*width)])
            records.append({"time_s": t, "wet_length_mm": wet,
                            "axis_peak_mm": round(float((height/2-apex_y)*8/height), 3),
                            "endpoint_peak_mm": round(float((fixed_y-apex_y)*8/height), 3)})
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("glaze_jpg", type=Path)
    p.add_argument("beam_pdf", type=Path)
    args = p.parse_args()
    print(json.dumps({"glazes": glaze(args.glaze_jpg), "beam": beam(args.beam_pdf)}, indent=2))
