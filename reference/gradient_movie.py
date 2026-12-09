# SPDX-License-Identifier: MPL-2.0
"""Three brush gradients on fibrous paper, followed by one clear-water drop."""
import argparse
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

from .brush_film import (FPS, WetGroup, brush_colour, export_film, move_in_air,
                         offscreen, place_stroke, render_cells)
from .gradient_paper import paper_fields
from .gradient_strokes import gradient_strokes
from .paint_optics import spectrum_srgb
from .paint_transport import Colourant, PaintSheet, Paper

HERE = Path(__file__).resolve().parent
PAPER = Paper(capacity_ug_mm2=65., surface_diffusivity_mm2_s=1.1, pore_diffusivity_mm2_s=.08,
              infiltration_per_s=.07, evaporation_ug_mm2_s=.95)
# Illustrative kinetics: carmin can remobilise more readily than ultramarine.
PAINTS = {
    'ultramarine': Colourant(capture_per_s=.045, release_per_s=.065, passage=.24),
    'yellow_ochre': Colourant(capture_per_s=.084, release_per_s=.018, passage=.20),
    'permanent_carmin': Colourant(capture_per_s=.028, release_per_s=.20, passage=.38),
}
DROP_UL = 50.
DROP_CENTRE_MM = (50.,59.)
CONTACT_RADIUS_MM = 5.


def drop_region(dry, display):
    """Start the rewetting calculation from the actual dry, depth-resolved deposit."""
    ppm = dry.ppm
    # The lower side is the physical sheet edge. The other three sides lie
    # beyond the wet footprint and below the neighbouring ochre swatch.
    box = tuple(round(v*ppm) for v in (29.,42.,71.,72.))
    x0,y0,x1,y1 = box
    bx,by,bx1,by1 = dry.box
    if bx>x0 or by>y0 or bx1<x1 or by1<y1:
        raise ValueError('The rewetting region must lie inside the last brush group')
    rows = slice(y0-by,y1-by)
    cols = slice(x0-bx,x1-bx)
    if dry.sheet.surface_water.any() or dry.sheet.pore_water.any():
        raise ArithmeticError('The reference swatch must be dry before the drop')
    z = dry.sheet.elevation_um[rows,cols]
    region = PaintSheet(z.shape, spacing_mm=1./ppm, paper=PAPER, colourants=dry.sheet.colourants,
                        elevation_um=z)
    region.add(layer='deposit',pigment=dry.sheet.deposited[:,rows,cols])
    region.pore_deposit[:] = dry.sheet.pore_deposit[:,rows,cols]
    return region, dry.backing[rows,cols], display[y0:y1,x0:x1], box


def water_dose(box, ppm):
    """A single paraboloid of water; 1 µL weighs 1,000 µg at the assumed density."""
    x0,y0,x1,y1 = box
    cx,cy = DROP_CENTRE_MM
    x = (np.arange(x0,x1)+.5)/ppm-cx
    y = (np.arange(y0,y1)+.5)/ppm-cy
    cap = np.maximum(0.,1.-(x[None,:]**2+y[:,None]**2)/CONTACT_RADIUS_MM**2)
    return cap*(1000.*DROP_UL*ppm**2/cap.sum())


def wet_reflection(diffuse, sheet):
    """Approximate a broad window reflected in the computed surface film."""
    h = sheet.surface_water
    if not h.any():
        return diffuse
    # 1 µg/mm² is 1 µm depth. A short spatial average gives the local
    # optical normal of a liquid surface above the microscopic tooth.
    height_mm = (h+sheet.elevation_um)*.001
    height_mm = gaussian_filter(height_mm, max(.5,.12/sheet.spacing_mm))
    sy,sx = np.gradient(height_mm,sheet.spacing_mm)
    highlight = np.exp(-.5*(((sx-.12)/.052)**2+((sy-.15)/.115)**2))
    wet = -np.expm1(-h/24.)
    damp = diffuse*(1.-.065*wet[:,:,None])
    sheen = wet*(.022+.46*highlight)
    return np.rint(damp+(255.-damp)*sheen[:,:,None]).astype(np.uint8)


@lru_cache(maxsize=4)
def caption_font(height):
    return ImageFont.truetype('DejaVuSans.ttf', max(12,round(height*.024)))


def drop_view(display, box, wet_rgb, zoom, caption=None):
    """Pan the camera toward the lower edge of the third wash."""
    image = Image.fromarray(display)
    if wet_rgb is not None:
        image.paste(Image.fromarray(wet_rgb),box[:2])
    w,h = image.size
    if zoom>1:
        fraction = (1.-1./zoom) / (1.-1./2.05)
        # Keep the bottom paper margin in frame throughout the close-up.
        cx = w*(.5+fraction*(.400-.5))
        cy = h*(.5+fraction*(.748-.5))
        halfw,halfh = w/(2*zoom),h/(2*zoom)
        crop = (max(0,cx-halfw),max(0,cy-halfh),min(w,cx+halfw),min(h,cy+halfh))
        image = image.resize((w,h),Image.Resampling.BICUBIC,box=crop)
    if caption:
        ImageDraw.Draw(image).text((w*.038,h*.953),caption,font=caption_font(h),
                                   fill=(66,61,58),anchor='ls')
    return np.asarray(image)


def move_camera(display,box,emit,*,inward):
    for i in range(1,FPS+1):
        t = i/FPS if inward else 1.-i/FPS
        t = t*t*(3.-2.*t)
        emit(drop_view(display,box,None,1.+1.05*t),1)


def advance_drop(sheet, elapsed, interval):
    # A frozen wet/dry face can open only one new cell per sweep. Resolve
    # the moving front independently of the film's accelerating clock.
    if elapsed < 1:
        max_step = .025
    elif elapsed < 4:
        max_step = .05
    elif elapsed < 12:
        max_step = .1
    elif elapsed < 30:
        max_step = .2
    elif elapsed < 60:
        max_step = .4
    else:
        max_step = 1.
    steps = int(np.ceil(interval/max_step))
    for _ in range(steps):
        sheet.step(interval/steps)


def rewet(dry, display, emit):
    ppm = dry.ppm
    sheet, backing, rgb, box = drop_region(dry,display)
    before = sheet.deposited.copy()
    before_rgb = rgb.copy()
    blank = before.sum(axis=0)<1.e-4
    sheet.step(1.)
    np.testing.assert_array_equal(sheet.deposited,before)  # undisturbed dry control
    move_camera(display,box,emit,inward=True)
    emit(drop_view(display,box,None,2.05,'Before the drop'),FPS)

    sheet.add(water=water_dose(box,ppm))
    np.testing.assert_allclose(sheet.supplied_water_ug,DROP_UL*1000.,rtol=1.e-12)
    peak_boundary = 0.
    def capture(t, repeats):
        nonlocal peak_boundary
        wet = sheet.surface_water+sheet.pore_water
        peak_boundary = max(peak_boundary,float(wet[0].max()),float(wet[:,[0,-1]].max()))
        mass = sheet.deposited+sheet.surface_pigment+sheet.pore_pigment
        changed = np.any(mass!=before,axis=0)
        # Reset also handles pixels from which all of the original paint has moved.
        rgb[:] = before_rgb
        render_cells(sheet,dry.names,backing,rgb,changed)
        label = f'Clear water  ·  {DROP_UL:.0f} µL     +{t:.0f} s'
        emit(drop_view(display,box,wet_reflection(rgb,sheet),2.05,label),repeats)

    capture(0.,4)
    t = 0.
    while sheet.surface_water.any() or sheet.pore_water.any():
        if t<1:
            dt,repeats = .125,2
        elif t<4:
            dt,repeats = .25,2
        elif t<12:
            dt,repeats = .5,2
        elif t<30:
            dt,repeats = 1.,2
        elif t<60:
            dt,repeats = 2.,2
        else:
            dt,repeats = 4.,1
        advance_drop(sheet,t,dt)
        t += dt
        capture(t,repeats)
        if t>1000.:
            raise ArithmeticError('Film failed to reach a dry endpoint')
    if sheet.surface_pigment.any() or sheet.pore_pigment.any():
        raise ArithmeticError('Suspended pigment remains after drying')
    if peak_boundary>1.e-4:
        raise ArithmeticError(f'Water reached an artificial edge: {peak_boundary:.4g} µg/mm²')
    np.testing.assert_allclose(sheet.balance()['pigment_error_ug'],0.,atol=1.e-8)
    np.testing.assert_allclose(sheet.balance()['water_error_ug'],0.,atol=1.e-8)
    np.testing.assert_allclose(sheet.deposited.sum(axis=(1,2)),before.sum(axis=(1,2)),rtol=1.e-12)
    change = sheet.deposited-before
    redistributed = .5*np.abs(change).sum()/ppm**2
    new_mark = change[:,blank].sum()/ppm**2
    if new_mark<.01 or redistributed<.05:
        raise ArithmeticError('Clear water failed to carry visible paint beyond the dry edge')
    print(f'{DROP_UL:g} µL water, {t:g} s to dry, {redistributed:.4f} µg redistributed; '
          f'{new_mark:.4f} µg net on previously bare paper (<0.0001 µg/mm²).',flush=True)
    emit(drop_view(display,box,None,2.05,'Dry again'),FPS)
    move_camera(display,box,emit,inward=False)


def paint(ppm,emit):
    backing,elevation = paper_fields(ppm)
    display = np.concatenate([spectrum_srgb(band) for band in np.array_split(backing,48,axis=0)])
    emit(display,FPS)
    groups = gradient_strokes()
    for index,strokes in enumerate(groups):
        patch = WetGroup(strokes,ppm,backing,display,paper=PAPER,paints=PAINTS,elevation_um=elevation)
        last = offscreen(np.array(strokes[0].points[0][1:3]))
        heading = np.array(strokes[0].points[0][1:3])-last
        delivered = np.zeros(len(patch.names))
        water = 0.
        for stroke in strokes:
            xy = np.array(stroke.points)[:,1:3]
            tint = brush_colour(stroke)
            move_in_air(last,xy[0],patch,display,emit,tint,heading,xy[1]-xy[0])
            w,m = place_stroke(stroke,patch,display,emit,tint)
            delivered += m
            water += w
            last,heading = xy[-1],xy[-1]-xy[-2]
        exit_point = offscreen(last)
        move_in_air(last,exit_point,patch,display,emit,tint,heading,exit_point-last)
        patch.dry(emit,display,seal=index<len(groups)-1)
        np.testing.assert_allclose(patch.sheet.supplied_water_ug,water,rtol=1.e-12)
        np.testing.assert_allclose(patch.sheet.supplied_pigment_ug,delivered,rtol=1.e-12)
        print(f'{strokes[0].label} supplied {delivered.sum():.3f} µg of pigment',flush=True)
    emit(display,FPS)
    rewet(patch,display,emit)
    emit(display,2*FPS)
    return Image.fromarray(display)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE/'gallery')
    export_film(parser.parse_args().out,'gradients-and-water',paint)
