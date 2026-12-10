# SPDX-License-Identifier: MPL-2.0
"""Wet ultramarine and lemon-yellow crosses on two matching white papers."""
import argparse
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from examples.shared.brush_film import FPS, brush_colour, export_film, render_cells
from examples.shared.materials import PAPER, PAINTS
from examples.shared.grain import paper_surface
from examples.shared.brush_view import show_brush
from examples.shared.strokes import stroke
from reference.brush.contact import BrushStroke
from reference.optics.reflectance import WAVELENGTHS, spectrum_srgb
from reference.transport.sheet import PaintSheet

GALLERY = Path(__file__).resolve().parent
NAMES = ('ultramarine', 'lemon_yellow')
# Use the gradient study's blue and yellow-earth transport settings. Lemon yellow
# supplies a distinct yellow spectrum; its binding parameters here are illustrative.
COLOURANTS = (PAINTS['ultramarine'], PAINTS['yellow_ochre'])
SIDE_MM = 48
WHITE = .93
DURATION = 2.5
CHANGE_BRUSH = .5


def gestures():
    path = [(7,0), (10,1.6), (14,5.6), (19,6.8), (31,6.8),
            (37,6.1), (41.5,3.3), (44,0)]
    return (stroke('Ultramarine', [(v,24,d) for v,d in path], DURATION,
                   4800., {'ultramarine': 96.}, 64.),
            stroke('Lemon yellow', [(24,v,d) for v,d in path], DURATION,
                   4800., {'lemon_yellow': 136.}, 64.))


def substrates(ppm):
    light, heights = paper_surface(ppm)
    crop = np.s_[12*ppm:60*ppm, 40*ppm:88*ppm]
    illumination = light[crop].astype(float)
    texture = WHITE * illumination/illumination.mean()
    backing = (np.full((*texture.shape,1),WHITE), texture[:,:,None])
    relief = (np.zeros_like(texture), heights[crop])
    return backing, relief


def dry_view(sheet, backing, blank):
    rgb = blank.copy()
    mass = sheet.surface_pigment + sheet.pore_pigment + sheet.deposited
    render_cells(sheet,NAMES,backing,rgb,np.any(mass>0,axis=0))
    return rgb


def bare_view(backing):
    bins = len(WAVELENGTHS)
    return np.concatenate([spectrum_srgb(np.broadcast_to(part,(*part.shape[:2],bins)))
                           for part in np.array_split(backing,24,axis=0)])


def grain(field, ppm):
    """Fine-scale RMS inside a fixed, blue-only portion of the painted band."""
    fine = field - gaussian_filter(field, .4*ppm)
    inside = np.s_[round(22.5*ppm):round(25.5*ppm), 14*ppm:18*ppm]
    return np.sqrt(np.mean(fine[inside]**2)), field[inside].mean()


def cross_metrics(mass, ppm):
    """Measure blue mottling, transverse RMS width, and overlap of the two pigments."""
    rms, mean = grain(mass[0], ppm)
    profile = mass[0,:,14*ppm:18*ppm].sum(axis=1)
    y = (np.arange(len(profile))+.5)/ppm
    centre = np.average(y,weights=profile)
    width = np.sqrt(np.average((y-centre)**2,weights=profile))
    normalized = mass/mass.sum(axis=(1,2))[:,None,None]
    overlap = np.minimum(normalized[0],normalized[1]).sum()
    return rms/mean, width, overlap


def describe(sheets, sources, ppm):
    for label, mass in zip(('Brush input','Flat paper','Textured paper'),
                           (sources, sheets[0].deposited, sheets[1].deposited)):
        variation, width, overlap = cross_metrics(mass, ppm)
        print(f'{label}: blue fine RMS/mean {variation:.4f}, '
              f'blue transverse RMS width {width:.3f} mm, '
              f'normalized pigment overlap {overlap:.4f}',flush=True)


def run(ppm, emit=None, *, refinement=1, controls_path=None):
    from .view import comparison_view, control_view

    backings, relief = substrates(ppm)
    sheets = [PaintSheet(z.shape,spacing_mm=1/ppm,paper=PAPER,colourants=COLOURANTS,
                         elevation_um=z) for z in relief]
    blanks = [bare_view(backing) for backing in backings]
    sources = np.zeros_like(sheets[0].deposited)
    water_supplied = 0.
    sim_time = 0.
    centre = np.s_[23*ppm:25*ppm,23*ppm:25*ppm]

    def advance(dt, max_step):
        nonlocal sim_time
        count = int(np.ceil(dt/max_step))*refinement
        for _ in range(count):
            for sheet in sheets:
                if sheet.surface_water.any() or sheet.pore_water.any():
                    sheet.step(dt/count)
        sim_time += dt

    def frame(phase, repeats, *, pose=None):
        if emit is None:
            return None
        clean = [dry_view(sheet,backing,blank)
                 for sheet,backing,blank in zip(sheets,backings,blanks)]
        main = clean
        if pose is not None:
            tip, heading, depth, lift, tint, footprint = pose
            main = [show_brush(rgb,ppm,tip,heading,depth,lift,tint,
                               footprint=footprint,long_handle=True) for rgb in clean]
        image = comparison_view(*main,phase,sim_time,clean=clean)
        emit(np.asarray(image),repeats)
        return image

    frame('Before contact',FPS)
    strokes = gestures()
    for index, mark in enumerate(strokes):
        points = np.array(mark.points)
        brush = BrushStroke(sheets[0].shape,1/ppm,points,water_ug=mark.water_ug,
                            pigment_ug=[mark.pigment_ug.get(n,0.) for n in NAMES],
                            transfer_length_mm=mark.transfer_length_mm)
        tint = brush_colour(mark)
        heading = np.eye(2)[index]
        frames = round(DURATION*FPS)
        first_yellow = True
        for i in range(1,frames+1):
            t = DURATION*i/frames
            water, pigment = brush.advance_to(t)
            if index==1 and first_yellow and np.any(water[centre]>0):
                for sheet in sheets:
                    wet_share = (sheet.surface_water[centre]>0).mean()
                    print(f'At yellow arrival, wet surface fraction in central 2×2 mm {wet_share:.3f}',flush=True)
                    if wet_share < .5:
                        raise ArithmeticError('Most of the crossing dried before yellow arrived')
                first_yellow = False
            sources += pigment
            water_supplied += water.sum()/ppm**2
            for sheet in sheets:
                sheet.add(water=water,pigment=pigment)
            advance(DURATION/frames,1/FPS)
            footprint = brush.contact_footprint
            if footprint is None:
                tip = points[-1,1:3]
            else:
                root, tail, width, drag = footprint
                tip = root + drag*tail
            depth = np.interp(t,points[:,0],points[:,3])
            frame(mark.label,1,pose=(tip,heading,depth,0.,tint,footprint))
        if index==1 and first_yellow:
            raise ArithmeticError('The yellow brush missed the centre')
        if index==0:
            # Lift the blue brush out to the right, then bring yellow in from above.
            frames = round(CHANGE_BRUSH*FPS)
            yellow_tint = brush_colour(strokes[1])
            for i in range(1,frames+1):
                s = i/(frames/2)
                if s<=1.:
                    tip = points[-1,1:3] + s*np.array([13.,-4.])
                    pose = (tip, heading,0.,3.*s,tint,None)
                else:
                    tip = np.array([24.,7.]) + (2.-s)*np.array([0.,-23.])
                    pose = (tip,np.array([0.,1.]),0.,3.*(2.-s),yellow_tint,None)
                advance(1/FPS,1/FPS)
                frame('Changing brushes',1,pose=pose)

    elapsed = 0.
    while any(sheet.surface_water.any() or sheet.pore_water.any() for sheet in sheets):
        if elapsed<4:
            interval, max_step = .25,.125
        elif elapsed<20:
            interval, max_step = 1.,.25
        else:
            interval, max_step = 3.,.5
        advance(interval,max_step)
        elapsed += interval
        frame('Drying',3)
        if elapsed>600:
            raise ArithmeticError('Wash failed to dry')
    for sheet in sheets:
        np.testing.assert_allclose(sheet.supplied_water_ug,water_supplied,rtol=1.e-12)
        expected = sources.sum(axis=(1,2))/ppm**2
        np.testing.assert_allclose(sheet.supplied_pigment_ug,expected,rtol=1.e-12)
        np.testing.assert_allclose(sheet.deposited.sum(axis=(1,2))/ppm**2,expected,rtol=1.e-12)
        np.testing.assert_allclose(sheet.balance()['water_error_ug'],0.,atol=1.e-8)
        if sheet.surface_pigment.any() or sheet.pore_pigment.any():
            raise ArithmeticError('A dry sheet still has suspended pigment')
    print(f'Both dry by {sim_time:.2f} s, delivered {water_supplied:.2f} µg water '
          f'and {expected} µg pigment per sheet',flush=True)
    describe(sheets,sources,ppm)

    controls = [dry_view(sheet,base,blank) for sheet in sheets for base,blank in zip(backings,blanks)]
    for i,rgb in enumerate(controls):
        luminance = rgb @ np.array([.2126,.7152,.0722])
        rms,_ = grain(luminance,ppm)
        print(f'Flow {i//2}, backing {i%2}: fine blue-arm luma RMS {rms:.3f}/255',flush=True)
    if controls_path is not None:
        control_view(*controls).save(controls_path)
    return frame('Dry',2*FPS)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=GALLERY)
    parser.add_argument('--check-refinement',action='store_true',
                        help='Repeat the comparison at half the transport step and report the diagnostics')
    args = parser.parse_args()
    if args.check_refinement:
        run(15,refinement=2)
    else:
        def paint(ppm,emit):
            return run(ppm,emit,controls_path=args.out/'crossed-strokes-controls.png')
        export_film(args.out,'crossed-strokes',paint)
