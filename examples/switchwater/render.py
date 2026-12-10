# SPDX-License-Identifier: MPL-2.0
"""Switchwater, an abstract two-pass watercolour on generated cold-press paper."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from examples.shared.brush_film import FPS, brush_colour, export_film, move_in_air, place_stroke
from examples.shared.sheet import SIZE_MM, new_layer, paper
from reference.optics.reflectance import spectrum_srgb
from .score import layers


PPM = 10
FLOW = (4., .25)


def outside(point):
    x,y = point
    return np.array((x+5, -12.)) if y < SIZE_MM[0]-x else np.array((SIZE_MM[0]+12., y-5.))


def draw_mark(mark, previous, patch, display, emit):
    xy = np.asarray(mark.points)[:,1:3]
    if previous is None:
        last = outside(xy[0])
        heading = xy[0]-last
    else:
        prior = np.asarray(previous.points)[:,1:3]
        last, heading = prior[-1], prior[-1]-prior[-2]
    tint = brush_colour(mark)
    move_in_air(last,xy[0],patch,display,emit,tint,heading,xy[1]-xy[0])
    return place_stroke(mark,patch,display,emit,tint)


def leave_sheet(mark, patch, display, emit):
    xy = np.asarray(mark.points)[:,1:3]
    last = xy[-1]
    away = outside(last)
    move_in_air(last,away,patch,display,emit,brush_colour(mark),last-xy[-2],away-last)


def paint(ppm, emit):
    backing,z = paper(ppm)
    display = np.concatenate([spectrum_srgb(band) for band in np.array_split(backing,32)])
    emit(display, FPS//2)
    background_mask = None
    for marks, factor in zip(layers(), FLOW):
        # Each layer uses the whole physical page, including the water beyond a mark.
        patch = new_layer(marks, factor, ppm, backing, display, z)
        delivered_water = 0.
        delivered_pigment = np.zeros(len(patch.names))
        previous = None
        for mark in marks:
            water, pigment = draw_mark(mark,previous,patch,display,emit)
            delivered_water += water
            delivered_pigment += pigment
            previous = mark
            print(f'{factor:g}×  {mark.label}', flush=True)
        leave_sheet(marks[-1],patch,display,emit)
        patch.dry(emit,display)
        np.testing.assert_allclose(patch.sheet.supplied_water_ug,delivered_water,rtol=1.e-11)
        np.testing.assert_allclose(patch.sheet.supplied_pigment_ug,delivered_pigment,rtol=1.e-11)
        painted = patch.sheet.deposited.sum(axis=0) > .01
        if background_mask is None:
            background_mask = painted
        else:
            overlap = (background_mask & painted).sum()/ppm**2
            if not overlap:
                raise ArithmeticError('Foreground missed the background wash')
            print(f'Glaze overlap above 0.01 µg/mm² in both layers: {overlap:.1f} mm²', flush=True)
        emit(display, FPS)
    emit(display,FPS*2)
    return Image.fromarray(display)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    export_film(args.out, 'switchwater', paint, ppm=PPM, size_mm=SIZE_MM)
