# SPDX-License-Identifier: MPL-2.0
"""Paint The Last Pool, a saltmarsh at low tide, with the brush out of view."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from examples.shared.brush_film import FPS, export_film, place_stroke
from reference.optics.reflectance import spectrum_srgb
from .score import passes
from examples.shared.sheet import SIZE_MM, new_layer, paper


PPM = 8


def paint_pass(ppm, emit, backing, display, relief, title, flow, marks):
    print(title, flush=True)
    patch = new_layer(marks, flow, ppm, backing, display, relief)
    last = None
    water = 0.
    pigment = np.zeros(len(patch.names))
    for mark in marks:
        if last is not None:
            # In the air, the page continues to evolve. Longer moves allow more time.
            distance = np.linalg.norm(last - np.array(mark.points[0][1:3]))
            frames = round((.10 + .0025*distance)*FPS)
            for _ in range(frames):
                patch.advance(1/FPS)
                emit(display, 1)
        dose, colours = place_stroke(mark, patch, display, emit)
        water += dose
        pigment += colours
        last = np.array(mark.points[-1][1:3])
    patch.dry(emit, display)
    np.testing.assert_allclose(patch.sheet.supplied_water_ug, water, rtol=1.e-11)
    np.testing.assert_allclose(patch.sheet.supplied_pigment_ug, pigment, rtol=1.e-11)
    print(f'{len(marks)} dry strokes, {water/1000:.2f} µL of water delivered', flush=True)
    emit(display, FPS//2)


def paint(ppm, emit):
    backing, relief = paper(ppm)
    display = np.concatenate([spectrum_srgb(rows) for rows in np.array_split(backing, 32)])
    emit(display, FPS//2)
    for title, flow, marks in passes():
        paint_pass(ppm, emit, backing, display, relief, title, flow, marks)
    emit(display, 2*FPS)
    return Image.fromarray(display)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    export_film(args.out, 'the-last-pool', paint, ppm=PPM, size_mm=SIZE_MM)
