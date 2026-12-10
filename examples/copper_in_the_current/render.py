# SPDX-License-Identifier: MPL-2.0
"""Paint Copper in the Current with the reference round brush on cold-pressed paper."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from examples.shared.brush_film import FPS, WetGroup, export_film, place_stroke
from examples.shared.materials import inks, stock
from .score import SIZE, passes
from reference.optics.reflectance import spectrum_srgb
from examples.shared.sheet import paper


def paint(ppm, emit):
    backing, relief = paper(ppm, size_mm=SIZE)
    rgb = np.concatenate([spectrum_srgb(rows) for rows in np.array_split(backing, 24)])
    emit(rgb, FPS//2)
    for i, (name, flow, marks) in enumerate(passes()):
        colours = dict.fromkeys(pigment for stroke in marks for pigment in stroke.pigment_ug)
        group = WetGroup(marks, ppm, backing, rgb, paper=stock(flow), paints=inks(colours),
                         elevation_um=relief, full_sheet=(i == 0))
        supplied = np.zeros(1+len(colours))
        if i == 0:
            # A damp sheet allows the broad opening strokes to run together.
            group.sheet.add(water=9., layer='pore')
            supplied[0] = 9.*SIZE[0]*SIZE[1]
        # Condense the preparatory washes and drying. All physical integration
        # steps still run; the film samples their changing colour in order.
        stride = 3 if name in ('Pale cross-wash','First bands of light','Scattered reflections',
                               'Moving light','The last surface lights') else 1
        count = 0
        def show(frame, repeats):
            nonlocal count
            count += repeats
            frames, count = divmod(count, stride)
            if frames:
                emit(frame, frames)
        for stroke in marks:
            water, pigment = place_stroke(stroke, group, rgb, show)
            supplied += np.r_[water, pigment]
        group.dry(show, rgb)
        emit(rgb, 1)
        np.testing.assert_allclose(np.r_[group.sheet.supplied_water_ug, group.sheet.supplied_pigment_ug],
                                   supplied, atol=1.e-8, rtol=1.e-10)
        print(f'{name}: {len(marks)} strokes', flush=True)
    emit(rgb, FPS*2)
    return Image.fromarray(rgb)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    export_film(args.out, 'copper-in-the-current', paint, ppm=8, size_mm=SIZE, frame_size=(1920,1280))
