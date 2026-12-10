# SPDX-License-Identifier: MPL-2.0
"""Extract paired paper scores and successive physical junctions from the supplement."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image


EXPECTED = "412d1a93dc1bab41b983d0caf333becaf8c340f46ca3836bcba4214c363cc7ad"
# Figure 6, centres in pixels on a 280 x 250 preview of the 2800 x 2500 panels.
# Each record identifies a previously inked junction, an adjacent fresh section
# of the same new mark, and a stationary control within an existing mark.
WINDOWS = [
    (3, 4, (100, 73), (101, 55), (47, 139)),
    (4, 5, (159, 31), (170, 48), (47, 139)),
    (5, 6, (198, 182), (198, 197), (47, 139)),
]


def images(pdf, page, folder):
    prefix = folder / f"p{page}"
    subprocess.run(["pdfimages", "-f", str(page), "-l", str(page), "-png", str(pdf),
                    str(prefix)], check=True)
    return sorted(folder.glob(f"p{page}-*.png"))


def load(path, shape):
    with Image.open(path) as image:
        if image.size != shape:
            raise ValueError(f"Unexpected dimensions in {path.name}")
        gray = np.asarray(image.convert("L"))
    return gray / np.percentile(gray, 95)


def square_mean(frame, xy, radius):
    # Coordinates denote the centre of a preview pixel. Sample the original.
    x, y = (10*c + 5 for c in xy)
    return float(np.mean(frame[y-radius:y+radius, x-radius:x+radius]))


def extract(pdf):
    with pdf.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != EXPECTED:
            raise ValueError("Expected PG23_supp.pdf from the publisher's archive")
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        paper_files = images(pdf, 2, folder)
        papers = {}
        for paper, path in zip(("practice", "fine"), paper_files[:2]):
            image = load(path, (2200, 2200))
            papers[paper] = {str(t): float(np.mean(image <= 1-t)) for t in (.10, .15, .20)}

        paths = images(pdf, 3, folder)[:7]
        if len(paths) != 7:
            raise ValueError("Incomplete physical sequence")
        junctions = []
        for before, after, junction, new, control in WINDOWS:
            pair = [load(paths[i-1], (2800, 2500)) for i in (before, after)]
            for radius in (15, 25, 35):
                means = {name: [square_mean(frame, point, radius) for frame in pair]
                         for name, point in (("junction", junction), ("new", new), ("control", control))}
                junctions.append({"transition": f"{before}-{after}", "half_side_native_px": radius,
                                  **means})
        return {"paper_dark_area_fraction": papers, "junction_windows": junctions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("supplement", type=Path)
    print(json.dumps(extract(parser.parse_args().supplement), indent=2, allow_nan=False))
