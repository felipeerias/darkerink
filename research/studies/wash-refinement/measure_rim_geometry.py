# SPDX-License-Identifier: MPL-2.0
"""Test how much an irregular outline alone broadens a radial Fabriano stain profile."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image
from scipy.ndimage import (binary_erosion, binary_fill_holes, center_of_mass, gaussian_filter,
                           label, map_coordinates)

from reference.cases.painting.paint_washes import peak_width


# Half-open crop bounds in the native 2268 x 841 Fig. 3. Skip the narrow
# white separators. The row title in the figure is "P. Rose".
COLUMNS = ((66, 164), (168, 266), (271, 369), (374, 471), (477, 575), (581, 679), (686, 783))
RADII = np.linspace(0., 1.12, 281)


def polar(field, centre, directions, distances):
    coords = np.array([centre[i]+heading[None, :]*distances for i, heading in enumerate(directions)])
    return map_coordinates(field, coords, order=1, mode="nearest", prefilter=False)


def summary(values):
    profile = values.mean(axis=1)
    width = peak_width(RADII, profile)
    return dict(peak_R=float(RADII[np.argmax(profile)]), width_R=None if width is None else float(width))


def measure(patch, threshold, angles=360):
    patch = patch.astype(float)
    chroma = gaussian_filter(patch[:, :, 0]-patch[:, :, 1], 1.)
    perimeter = np.zeros(chroma.shape, bool)
    perimeter[[0, -1], :] = True
    perimeter[:, [0, -1]] = True
    components, count = label(chroma > np.median(chroma[perimeter])+threshold)
    if not count:
        raise ValueError("Missing coloured stain")
    mask = binary_fill_holes(components == 1+np.argmax(np.bincount(components.ravel())[1:]))
    if (mask & perimeter).any():
        raise ValueError("A stain touches the edge of the panel")
    centre = center_of_mass(mask)
    theta = np.arange(angles)*2*np.pi/angles
    directions = np.sin(theta), np.cos(theta)
    distance = np.arange(0., np.hypot(*mask.shape), .125)
    inside = polar(mask.astype(float), centre, directions, distance[:, None]) >= .5
    outer = np.max(np.where(inside, distance[:, None], 0.), axis=0)
    if np.min(outer) < 4.:
        raise ValueError("Incomplete stain contour")
    radii = RADII[:, None]
    ordinary = radii*outer.max()
    aligned = radii*outer
    # Give the one-pixel contour the same sampling blur as the photograph.
    # No pixel from the authors' figure is used for the synthetic rim signal.
    outline = gaussian_filter((mask & ~binary_erosion(mask)).astype(float), 1.)
    green = gaussian_filter(patch[:, :, 1], 1.)
    darkening = np.median(green[perimeter])-green
    return dict(threshold=threshold, min_radius_px=outer.min(), max_radius_px=outer.max(),
                measured_circular=summary(polar(darkening, centre, directions, ordinary)),
                measured_edge_aligned=summary(polar(darkening, centre, directions, aligned)),
                thin_circular=summary(polar(outline, centre, directions, ordinary)),
                thin_edge_aligned=summary(polar(outline, centre, directions, aligned)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure_pdf", type=Path)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("rim-geometry.json"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        prefix = Path(temp)/"fig"
        subprocess.run(["pdfimages", "-png", "-f", "23", "-l", "23", str(args.figure_pdf), str(prefix)],
                       check=True)
        with Image.open(str(prefix)+"-000.png") as image:
            if image.size != (2268, 841):
                raise ValueError("Expected the native Fig. 3 of arXiv:1909.09098v1")
            native = np.asarray(image.convert("RGB"))
    rows = []
    for i, (left, right) in enumerate(COLUMNS):
        patch = native[202:278, left:right]
        rows.append(dict(column=i+1, measurements=[measure(patch, t) for t in (4, 8, 12)],
                         doubled_angles=measure(patch, 8, angles=720)))
    data = dict(source="https://arxiv.org/pdf/1909.09098v1",
                source_sha256=hashlib.sha256(args.figure_pdf.read_bytes()).hexdigest(), panels=rows)
    args.out.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
