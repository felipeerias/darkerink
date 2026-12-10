# SPDX-License-Identifier: MPL-2.0
"""Film timed, pressure-driven brush gestures painting two koi on warm paper."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from examples.shared.brush_film import WetGroup, brush_colour, export_film, move_in_air, offscreen, place_stroke, sine_grain
from .score import composition
from reference.optics.reflectance import WAVELENGTHS, spectrum_srgb

HERE = Path(__file__).resolve().parent


def paper_backing(ppm):
    x,y = np.meshgrid((np.arange(128*ppm)+.5)/ppm,(np.arange(72*ppm)+.5)/ppm)
    warm = .75+.18/(1.+np.exp(-(WAVELENGTHS-489.)/36.))
    grain = sine_grain(x,y)+.40*np.sin(12.9*x+4.65*y+np.cos(y*3.03))
    return warm.astype(np.float32)*(.990+.007*grain.astype(np.float32)[:,:,None])


def paint(ppm,emit):
    backing = paper_backing(ppm)
    display = np.concatenate([spectrum_srgb(band) for band in np.array_split(backing,48,axis=0)])
    emit(display,10)
    for strokes in composition():
        patch = WetGroup(strokes,ppm,backing,display)
        last = offscreen(np.array(strokes[0].points[0][1:3]))
        last_heading = np.array(strokes[0].points[0][1:3])-last
        water = 0.
        pigment = np.zeros(len(patch.names))
        for stroke in strokes:
            xy = np.array(stroke.points)[:,1:3]
            start_heading = xy[1]-xy[0]
            tint = brush_colour(stroke)
            move_in_air(last,xy[0],patch,display,emit,tint,last_heading,start_heading)
            w,m = place_stroke(stroke,patch,display,emit,tint)
            water += w
            pigment += m
            last = xy[-1]
            last_heading = xy[-1]-xy[-2]
        exit_point = offscreen(last)
        move_in_air(last,exit_point,patch,display,emit,tint,last_heading,exit_point-last)
        patch.dry(emit,display)
        np.testing.assert_allclose(patch.sheet.supplied_water_ug,water,atol=1.e-8,rtol=1.e-12)
        np.testing.assert_allclose(patch.sheet.supplied_pigment_ug,pigment,atol=1.e-8,rtol=1.e-12)
        print(f'{strokes[0].label}: {len(strokes)} strokes, {pigment.sum():.3f} µg delivered',flush=True)
    emit(display,42)
    return Image.fromarray(display)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE)
    args=parser.parse_args()
    export_film(args.out,'the-quiet-turn',paint)


if __name__=='__main__':
    main()
