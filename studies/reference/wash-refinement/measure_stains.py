# SPDX-License-Identifier: MPL-2.0
"""Measure the six scale-barred colloidal paint photographs in Fig. 6a of arXiv:1909.09098v1."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label

# Native Fig. 6 pixels, half-open intervals. Each bar lies immediately under its photograph.
# The first two bars read 2 cm and the remaining four read 1 cm.
PANELS = [
    ("I", "early", (287, 330, 658, 693), 20.),
    ("I", "late", (705, 330, 1095, 692), 20.),
    ("II", "early", (1223, 331, 1613, 689), 10.),
    ("II", "late", (1632, 329, 2017, 689), 10.),
    ("III", "early", (2190, 327, 2535, 689), 10.),
    ("III", "late", (2558, 327, 2900, 688), 10.),
]


def scale_bar(image, left, right, bottom):
    # Use the longest continuous dark run underneath each photo. Endpoints are
    # determined from the bar itself, independent of the subsequent stain mask.
    region = image[bottom:bottom+25, left:right+3].mean(axis=2) < 55
    best = 0
    for row in region:
        changes = np.diff(np.r_[False, row, False].astype(int))
        lengths = np.flatnonzero(changes == -1)-np.flatnonzero(changes == 1)
        if len(lengths):
            best = max(best, int(lengths.max()))
    if best < 30:
        raise ValueError("Could not locate Fig. 6a scale bar")
    return best


def measure(image):
    rows = []
    for stage, time, (left, top, right, bottom), length in PANELS:
        bar = scale_bar(image, left, right, bottom)
        # Omit a two-pixel border where JPEG compression mixes the page and paper.
        patch = image[top+2:bottom-2, left+2:right-2].astype(float)
        chroma = gaussian_filter(patch[:, :, 0]-patch[:, :, 1], 1.)
        background = float(np.percentile(chroma, 10))
        readings = []
        for threshold in (4, 8, 12):
            components, count = label(chroma > background+threshold)
            if count == 0:
                raise ValueError("Fig. 6a panel has no pigment component")
            sizes = np.bincount(components.ravel())[1:]
            footprint = components == np.argmax(sizes)+1
            touched = [name for name, edge in zip(("top", "bottom", "left", "right"),
                       (footprint[0], footprint[-1], footprint[:, 0], footprint[:, -1])) if edge.any()]
            area = float(footprint.sum()*(length/bar)**2)
            readings.append(dict(chroma_above_background=threshold, visible_area_mm2=area,
                                 equivalent_diameter_mm=2*np.sqrt(area/np.pi), touched_edges=touched))
        rows.append(dict(stage=stage, deposition_stage=time, panel_bounds=[left, top, right, bottom],
                         bar_mm=length, bar_px=bar, background_chroma=background, thresholds=readings))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure_pdf", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("stains.json"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp)/"fig6"
        subprocess.run(["pdfimages", "-f", "26", "-l", "26", "-j", str(args.figure_pdf), str(prefix)], check=True)
        with Image.open(prefix.with_name("fig6-000.jpg")) as fig:
            if fig.size != (3000, 2439):
                raise ValueError("Unexpected native dimensions. Use arXiv v1.")
            rows = measure(np.array(fig.convert("RGB")))
    data = dict(source="https://arxiv.org/pdf/1909.09098v1",
                source_sha256=hashlib.sha256(args.figure_pdf.read_bytes()).hexdigest(), panels=rows)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
