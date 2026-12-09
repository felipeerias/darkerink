# SPDX-License-Identifier: MPL-2.0
"""After the Rain: timed watercolour washes and brush accents for a single hibiscus."""
import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter

from .brush_film import FPS, WetGroup, export_film, place_stroke
from .paint_optics import spectrum_srgb
from .paint_transport import Colourant, Paper
from .hibiscus_strokes import (BLUE, EARTH, GREEN, LEAVES, PETALS, RED, ROSE, SIZE,
                               atmosphere, branches, calyx, column, leaf, leaf_accents,
                               petal_accents, pollen, pollen_position, stem_axis, tips)
from .switchwater_movie import paper

@dataclass
class Wash:
    """Finite areal doses with their contact positions on a curved brush sweep."""
    box: tuple
    names: tuple
    sections: list
    total: np.ndarray


def fan_positions(form, rim, radius, across):
    """Curve the path from the throat to one or more points on a drawn rim."""
    base = np.asarray(form.base)
    bend = .32 + .60*np.sin(np.pi*across) + .26*np.sin(2*np.pi*across + form.phase)
    return (base + radius[..., None]*(rim-base)
            + (np.sin(np.pi*radius)*bend)[..., None]*np.asarray(form.bend))


def sample_fan(form, ppm, foliage):
    """Quadrature positions, physical mass per sample, and the brush coordinates."""
    # Forward quadrature maps a brush across a curved fan. Each sample carries
    # its physical area, so widening the fan does not thin the paper deposit.
    rim = np.array(form.rim)
    base = np.array(form.base)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(rim, axis=0), axis=1))]
    rim_length = arc[-1]
    arc /= rim_length
    border = CubicSpline(arc, rim, bc_type='natural')
    radial = np.linalg.norm(rim-base, axis=1).max()
    count_s = max(36, int(2.3*radial*ppm))
    count_v = max(72, int(2.3*rim_length*ppm))
    s = (np.arange(count_s)[:,None]+.5)/count_s
    v = (np.arange(count_v)[None,:]+.5)/count_v
    edge = border(v.ravel())[None,:,:]
    wave = np.sin(np.pi*s)
    pos = fan_positions(form, edge, s, v)
    ds, dv = np.gradient(pos, axis=(0,1))
    area = np.abs(ds[:,:,0]*dv[:,:,1]-ds[:,:,1]*dv[:,:,0])
    x, y = pos.transpose(2,0,1)
    phase = form.phase
    # Pleats follow the sweep, then separate and curl towards its lip.
    pleat = v + .048*np.sin(6*s+phase)*(1.-s/2.) + .021*np.sin(11*v+3*s+phase)
    relief = np.sin(2*np.pi*(6.2*pleat+.28*np.sin(16*pleat+phase)) + phase)
    fine = np.sin(2*np.pi*(19*pleat + .33*np.sin(34*pleat)) + 1.4*phase)
    tide = .5 + .5*np.sin(.71*x+.23*y+phase)*np.cos(.26*x-.40*y)
    if foliage:
        names = (GREEN, BLUE, EARTH)
        # Two contrasting sides and a narrow, irregular glint on the midrib.
        vein = np.exp(-((v-.50-.013*np.sin(4*s))/.023)**2)
        load = form.shadow*(.68+.40*np.sin(2*np.pi*v+phase*.13)+.22*tide)
        ripples=.5+.5*np.sin(15.5*v-7.*s+.9*np.sin(3*s+phase))
        load *= (1.-.75*vein)*(.73+.24*relief+.12*ripples)
        if form.shadow < .15:
            load *= .44+.65*s
        water = 9.+6.*tide
        levels = [load*(.39+.19*s), load*(.42+.42*(1-s)), load*(.46+.65*s)]
    else:
        names = (ROSE, RED, BLUE)
        eye = np.exp(-(s/.36)**1.72)
        fold = (.67+.22*relief+.10*fine)
        # Broad dilute crests leave the brightest paper near the ruffled edge.
        light = .37+.53*(1.-s**1.6)+.27*tide
        flank = .72+.47*np.sin(2.4*v+phase)**2
        load = fold*light*flank
        # A turning rim catches light in interrupted lengths; on its inside
        # the same wet charge settles into a narrow, darker fold.
        hem = .85 + .05*np.sin(9*v+phase)+.025*np.sin(20*v)
        span = np.exp(-((v-(.49+.20*np.sin(phase)))/.30)**4)
        roll = np.exp(-((s-hem)/(.047+.031*np.sin(3*v)**2))**2)*span
        seam = np.exp(-((s-hem+.073)/.039)**2)*span
        broken_light = np.maximum(0.,np.sin(17*pleat+phase))**2
        roll_strength = form.rolled_edge
        load *= (1.-roll_strength*roll)*(1.-.64*broken_light*s**1.60)
        load += .26*roll_strength*seam
        if form.pale_facet:
            # Broad, off-centre facets let light into two of the five washes.
            light_facet=np.exp(-((v-.33-.14*s)/.21)**2)*s**.65
            load *= 1.-.83*light_facet
        # Variation of colour across a wet tuft, at two physical length scales.
        broad = np.sin(.81*x+.31*y+1.9*np.sin(.21*y+phase))*np.cos(.44*y-.33*x+phase)
        small = np.sin(2.5*x-.82*y+np.sin(.8*y))*np.sin(1.31*y+.57*x)
        load *= 1.+.24*broad+.11*small
        rose = form.rose*load + form.shadow*eye*(1.7+.52*relief)
        red = form.red*load*(.78+.32*tide)+.021*eye
        blue = .080*eye**1.7*(.84+.16*relief)
        # Narrow broken wet-in-wet pools along selected creases.
        creases = np.maximum(0., -fine-.63)**2 * wave * (.3+.7*tide)
        water = 11.+8.*wave+4.*tide
        levels = [rose + .068*creases, red, blue]

    loads = np.array(np.broadcast_arrays(water, *levels))*area
    return pos, loads, names, s, v


def raster_section(col, row, fx, fy, material, shape):
    """Bilinearly distribute one time slice onto its rectangle of touched cells."""
    h, w = shape
    inside = (col >= -1) & (col < w) & (row >= -1) & (row < h)
    if not inside.any():
        return None
    col, row, fx, fy = (field[inside] for field in (col, row, fx, fy))
    material = material[:, inside]
    x0, x1 = max(0, col.min()), min(w, col.max()+2)
    y0, y1 = max(0, row.min()), min(h, row.max()+2)
    width, height = x1-x0, y1-y0
    tile = np.zeros((len(material), height, width))
    neighbours = ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)),
                  (0, 1, (1-fx)*fy), (1, 1, fx*fy))
    for dx, dy, share in neighbours:
        x, y = col+dx-x0, row+dy-y0
        keep = (x >= 0) & (x < width) & (y >= 0) & (y < height)
        index = y[keep]*width + x[keep]
        for component, field in enumerate(material):
            mass = np.bincount(index, field[keep]*share[keep], minlength=width*height)
            tile[component] += mass.reshape(height, width)
    return (slice(y0, y1), slice(x0, x1)), tile


def fan_wash(form, ppm, *, foliage=False):
    pos, loads, names, s, v = sample_fan(form, ppm, foliage)
    x, y = pos.transpose(2, 0, 1)
    lanes = 2 if foliage else 3
    # Adjacent pulls overlap. Each has a finite load, travels from the lip
    # towards the throat and lifts. Splitting material by these weights also
    # avoids visible seams between adjacent strokes.
    centres = (np.arange(lanes)+.5)/lanes
    weights = np.maximum(0., 1.-np.abs((v[0,:,None]-centres)*lanes)/.88)**1.45
    weights /= weights.sum(axis=1, keepdims=True)
    nx, ny = (round(d*ppm) for d in SIZE)
    x0,y0 = np.maximum(0,np.floor((pos.min(axis=(0,1))-4.5)*ppm).astype(int))
    x1,y1 = np.minimum([nx,ny],np.ceil((pos.max(axis=(0,1))+4.5)*ppm).astype(int))
    dims = (y1-y0,x1-x0)
    # Bilinear splats of sub-cell quadrature weights preserve thin glints.
    gx,gy = x*ppm-x0-.5,y*ppm-y0-.5
    ix,iy = np.floor(gx).astype(int),np.floor(gy).astype(int)
    fx,fy = gx-ix,gy-iy
    steps = 13 if foliage else 20
    sections = []
    total = loads.sum(axis=(1,2))
    on_page = (gx.min() >= 0 and gy.min() >= 0 and gx.max() < dims[1]-1 and gy.max() < dims[0]-1)
    delivered = np.zeros(len(total))
    for lane in range(lanes):
        # A rocked brush reaches a slanted contact at slightly different times.
        time = 1.-s+.10*(v-centres[lane])+.032*np.sin(12*v+form.phase)*np.sin(np.pi*s)
        k = np.clip((steps*time).astype(int), 0, steps-1)
        w = weights[:,lane]
        active = w > 0.
        blocks = []
        for tick in range(steps):
            use = (k==tick)&active[None,:]
            ys,xs = np.nonzero(use)
            material = loads[:, ys, xs]*(w[xs]*ppm**2)
            block = raster_section(ix[ys,xs], iy[ys,xs], fx[ys,xs], fy[ys,xs], material, dims)
            if block is not None:
                delivered += block[1].sum(axis=(1,2))/ppm**2
            blocks.append(block)
        sections.append(blocks)
    if on_page:
        np.testing.assert_allclose(delivered,total,rtol=1.e-10)
    return Wash((x0,y0,x1,y1),names,sections,delivered)


def reserve(ppm):
    yy,xx = np.mgrid[:round(SIZE[1]*ppm), :round(SIZE[0]*ppm)]
    x,y = (xx+.5)/ppm,(yy+.5)/ppm
    # Protect a narrow strip of the paper while washing the petals. Surface
    # transport is free to soften its edges; the reserve only limits new dose.
    t = np.clip(((x-43)*19.7-(y-29.2)*12.)/(19.7**2+12.**2),0.,1.)
    cx,cy = stem_axis(t)
    dist = np.hypot(x-cx,y-cy)
    protected = (.86-.25*np.exp(-t/.13))*np.exp(-(dist/(.58-.21*t))**4)
    for ti, offset, size in pollen():
        cx,cy=pollen_position(ti,offset)
        protected=np.maximum(protected,.95*np.exp(-(np.hypot(x-cx,y-cy)/(.78*size))**4))
    return 1-protected


def throat(ppm,backing,rgb,z,emit):
    # A charge of carmine placed in a damp cup, pulled out along three folds.
    # Each tap supplies a locally graded suspension and mingles with the others.
    x0,y0,x1,y1=(round(v*ppm) for v in (32,19,55,39))
    region=np.s_[y0:y1,x0:x1]
    yy,xx=np.mgrid[y0:y1,x0:x1]
    x,y=(xx+.5)/ppm,(yy+.5)/ppm
    patch=WetGroup(None,ppm,backing[region],rgb[region],paper=stock(.90),
                   paints=inks((ROSE,RED,BLUE)),elevation_um=z[region],full_sheet=True)
    taps=[(42.35,29.2,2.10,1.85,-.44,.34),(41.0,27.55,1.90,.76,.86,.18),
          (43.95,27.7,2.16,.77,-.83,.19),(43.7,30.65,1.66,.85,.60,.15),
          (40.35,29.9,2.60,.56,-.38,.10)]
    for cx,cy,a,b,angle,strength in taps:
        dx,dy=x-cx,y-cy
        r2=((dx*np.cos(angle)+dy*np.sin(angle))/a)**2+((-dx*np.sin(angle)+dy*np.cos(angle))/b)**2
        pool=np.exp(-1.32*r2)*np.maximum(0.,1.-r2/5.)
        for _ in range(3):
            values=pool*strength/3.
            patch.advance(1/FPS,(pool*8./3.,np.stack([values,.12*values,.29*values])))
            emit(rgb,1)
    patch.dry(emit,rgb)


def flower_reserve(ppm):
    # Negative paint around the corolla when laying in the leaves behind it.
    # The mask clips only the initial foliage load. Wet colour can cross it.
    img=Image.new('L',(round(SIZE[0]*ppm),round(SIZE[1]*ppm)))
    draw=ImageDraw.Draw(img)
    for form in PETALS:
        edge=np.array(form.rim)
        radius = np.linspace(0, 1, 30)
        left = fan_positions(form, edge[0], radius, 0.)
        right = fan_positions(form, edge[-1], radius, 1.)
        outline = np.vstack([left, edge, right[::-1]])
        draw.polygon([tuple(point) for point in outline*ppm],fill=255)
    return 1.-gaussian_filter(np.asarray(img,float)/255.,.32*ppm)


def round_marks(marks, ppm, backing, rgb, z, emit, flow=.10):
    names = dict.fromkeys(n for stroke in marks for n in stroke.pigment_ug)
    patch=WetGroup(marks,ppm,backing,rgb,paper=stock(flow),paints=inks(names),elevation_um=z)
    total=np.zeros(1+len(names))
    for stroke in marks:
        water,pigment=place_stroke(stroke,patch,rgb,emit)
        total+=np.r_[water,pigment]
    patch.dry(emit,rgb)
    np.testing.assert_allclose(np.r_[patch.sheet.supplied_water_ug,patch.sheet.supplied_pigment_ug],
                               total,rtol=1.e-10,atol=1.e-8)


def stock(flow):
    return Paper(capacity_ug_mm2=58, surface_diffusivity_mm2_s=flow, pore_diffusivity_mm2_s=.016,
                 infiltration_per_s=.15, evaporation_ug_mm2_s=1.4, crossgrain_ratio=.8)


def inks(names):
    return {n:Colourant(capture_per_s=.07,passage=.29,release_per_s=.015) for n in names}


def painted_fan(wash, ppm, backing, rgb, z, emit, reserve, flow, accents=()):
    x0,y0,x1,y1=wash.box
    crop=np.s_[y0:y1,x0:x1]
    patch=WetGroup(None,ppm,backing[crop],rgb[crop],paper=stock(flow),paints=inks(wash.names),
                   elevation_um=z[crop],full_sheet=True)
    patch.origin = np.array([x0,y0])/ppm
    contact = .93+.07*np.tanh(z[crop]/.55)
    if reserve is not None:
        contact *= reserve[crop]
    h,w=patch.sheet.shape
    total=np.zeros(len(wash.names)+1)
    for blocks in wash.sections:
        for block in blocks:
            if block is not None:
                region,tile=block
                dose=np.zeros((len(total),h,w))
                material = tile*contact[region]
                dose[(slice(None),*region)] = material
                patch.advance(1/FPS,(dose[0],dose[1:]))
                total += material.sum(axis=(1,2))/ppm**2
            else:
                patch.advance(1/FPS)
            emit(rgb,1)
        patch.advance(.2,flush=True)
        emit(rgb,3)
    for stroke in accents:
        water,pigment=place_stroke(stroke,patch,rgb,emit)
        total+=np.r_[water,pigment]
    patch.dry(emit,rgb)
    np.testing.assert_allclose(np.r_[patch.sheet.supplied_water_ug,patch.sheet.supplied_pigment_ug],
                               total,rtol=1.e-10,atol=1.e-8)
    # Only the artwork boundary may crop a wash.
    for boundary,page_limit,edge in zip(wash.box,(0,0,rgb.shape[1],rgb.shape[0]),
            (patch.sheet.deposited[:,:,0],patch.sheet.deposited[:,0],patch.sheet.deposited[:,:,-1],
             patch.sheet.deposited[:,-1])):
        if boundary!=page_limit and edge.max()>1.e-6:
            raise ArithmeticError(f'Pigment reached a crop boundary: {edge.max()}')


def paint(ppm,emit):
    backing,z=paper(ppm,size_mm=SIZE)
    rgb=np.concatenate([spectrum_srgb(band) for band in np.array_split(backing,24)])
    resist=reserve(ppm)
    flower=flower_reserve(ppm)
    emit(rgb,FPS//2)
    round_marks(atmosphere(),ppm,backing,rgb,z,emit,flow=1.75)
    round_marks(branches()+calyx(),ppm,backing,rgb,z,emit)
    def leaves(descriptions):
        for description in descriptions:
            form=leaf(*description)
            print(form.name,flush=True)
            wash=fan_wash(form,ppm,foliage=True)
            painted_fan(wash,ppm,backing,rgb,z,emit,flower,.95 if form.shadow<.15 else .40)

    def petals(forms):
        for form in forms:
            print(form.name,flush=True)
            wash=fan_wash(form,ppm)
            painted_fan(wash,ppm,backing,rgb,z,emit,resist,1.26 if form is PETALS[0] else .72,
                        accents=petal_accents(form))

    leaves(LEAVES[:3])
    petals(PETALS[:2])
    leaves(LEAVES[3:6])
    petals(PETALS[2:4])
    leaves(LEAVES[6:])
    petals(PETALS[4:])
    round_marks(leaf_accents(),ppm,backing,rgb,z,emit)
    throat(ppm,backing,rgb,z,emit)
    round_marks(column(),ppm,backing,rgb,z,emit)
    round_marks(tips(),ppm,backing,rgb,z,emit)
    emit(rgb,2*FPS)
    return Image.fromarray(rgb)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(__file__).with_name('gallery'))
    args=parser.parse_args()
    export_film(args.out,'after-the-rain',paint,ppm=12,size_mm=SIZE,frame_size=(1920,1440))
