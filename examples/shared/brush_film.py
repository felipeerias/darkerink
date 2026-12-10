# SPDX-License-Identifier: MPL-2.0
"""Draw timed brush contact and render finite wet groups on a spectral paper backing."""
from math import ceil, isfinite
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, PngImagePlugin

from .brush_view import show_brush
from reference.brush.contact import BrushStroke, footprint_mm
from reference.brush.movements import apply_movements
from reference.optics.reflectance import dry_spectrum, spectrum_srgb
from reference.transport.sheet import Colourant, PaintSheet, Paper

SIZE_MM = (128, 72)
FPS = 24
PAPER = Paper(capacity_ug_mm2=55, pore_diffusivity_mm2_s=.012, surface_diffusivity_mm2_s=.105,
              infiltration_per_s=.09, evaporation_ug_mm2_s=1.15, crossgrain_ratio=.65)
PAINTS = {
    'carbon': Colourant(capture_per_s=.25, passage=.16),
    'prussian_blue': Colourant(capture_per_s=.075, passage=.42),
    'cadmium_red': Colourant(capture_per_s=.09, passage=.25),
    'yellow_ochre': Colourant(capture_per_s=.065, passage=.22),
}


def sine_grain(x, y):
    return (.44*np.sin(2.6*x+.69*y+np.sin(y*1.8)) + .29*np.sin(1.3*x-3.9*y+.6*np.sin(x*2.7))
            + .17*np.cos(5.1*x+3.34*y) + .10*np.cos(8.4*x-1.2*y))


def patch_bounds(group, ppm, *, size_mm=SIZE_MM):
    """Allow the full bristle sweep plus an unpainted margin for transport."""
    bounds = []
    for stroke in group:
        pts = apply_movements(np.asarray(stroke.points, float), stroke.movements)
        widths, offsets, drags = np.array([footprint_mm(d) for d in pts[:,3]]).T
        reach = (offsets + np.hypot(drags,widths/2) + 3.0)[:,None]
        bounds.append(((pts[:,1:3]-reach).min(axis=0),(pts[:,1:3]+reach).max(axis=0)))
    low = np.maximum(0,np.floor(np.min([b[0] for b in bounds],axis=0)*ppm)).astype(int)
    high = np.minimum(np.rint(np.array(size_mm)*ppm),np.ceil(np.max([b[1] for b in bounds],axis=0)*ppm)).astype(int)
    return (*low,*high)


def render_cells(sheet, names, backing, rgb, selected, *, seal=False):
    """Update the diffuse spectrum in selected cells, bounded in working memory."""
    rows = np.flatnonzero(selected.any(axis=1))
    for start in range(0,len(rows),24):
        r,c = np.nonzero(selected[rows[start:start+24]])
        r = rows[start+r]
        mass = sheet.deposited[:,r,c]+sheet.surface_pigment[:,r,c]+sheet.pore_pigment[:,r,c]
        spectrum = dry_spectrum(dict(zip(names,mass)),substrate=backing[r,c])
        rgb[r,c] = spectrum_srgb(spectrum)
        if seal:
            backing[r,c] = spectrum


class WetGroup:
    """Strokes on a wet patch share water, moving pigment and paper tooth.

    With strokes=None the whole supplied backing accepts direct areal doses
    for the species in paints, using the same transport and optical model.
    """
    def __init__(self, strokes, ppm, backing, display, *, paper=PAPER, paints=PAINTS, elevation_um=None,
                 full_sheet=False, max_step_s=None):
        self.ppm = ppm
        h,w = backing.shape[:2]
        self.page = (0,0,w,h)
        if max_step_s is not None and (not isfinite(max_step_s) or max_step_s <= 0):
            raise ValueError('The maximum transport step must be positive and finite')
        self.max_step_s = max_step_s
        x0,y0,x1,y1 = self.box = self.page if full_sheet or strokes is None else patch_bounds(strokes,ppm,size_mm=(w/ppm,h/ppm))
        self.origin = np.array((x0,y0))/ppm
        if elevation_um is None:
            x,y = np.meshgrid((np.arange(x0,x1)+.5)/ppm,(np.arange(y0,y1)+.5)/ppm)
            z = 1.7*sine_grain(x,y) + .85*np.sin(.9*x+1.7*y)
        else:
            z = elevation_um[y0:y1,x0:x1]
        # A full sheet can also receive prescribed areal doses directly.
        self.names = tuple(paints) if strokes is None else tuple(
            n for n in paints if any(n in s.pigment_ug for s in strokes))
        self.sheet = PaintSheet(z.shape,spacing_mm=1./ppm,paper=paper,
                                colourants=tuple(paints[n] for n in self.names),elevation_um=z)
        self.backing = backing[y0:y1,x0:x1]
        self.rgb = display[y0:y1,x0:x1]
        self.prior_rgb = self.rgb.copy()
        self.drawn = np.zeros(z.shape,dtype=bool)
        self.pending_time = 0.

    def brush(self, stroke):
        path = np.array(stroke.points, dtype=float)
        path[:,1:3] -= self.origin
        return BrushStroke(self.sheet.shape,1./self.ppm,path,water_ug=stroke.water_ug,
                           pigment_ug=[stroke.pigment_ug.get(n,0.) for n in self.names],
                           transfer_length_mm=stroke.transfer_length_mm, full_water_ug=stroke.full_water_ug,
                           elevation_um=self.sheet.elevation_um if stroke.full_water_ug is not None else None,
                           movements=stroke.movements, turning_contact=stroke.turning_contact)

    def redraw(self, selected, *, final=False):
        render_cells(self.sheet,self.names,self.backing,self.rgb,selected,seal=final)

    def advance(self, dt, brush_dose=None, *, flush=False):
        # Integrate the brush on every movie frame. Between water solves,
        # update the spectrum only at cells that just met the brush.
        self.pending_time += dt
        touched = None
        if brush_dose is not None:
            water, pigment = brush_dose
            self.sheet.add(water=water,pigment=pigment)
            touched = water>0
            self.drawn |= touched
        if self.pending_time >= 1/6-1.e-12 or flush:
            steps = max(1,ceil(self.pending_time/self.max_step_s)) if self.max_step_s else 1
            for _ in range(steps):
                self.sheet.step(self.pending_time/steps)
            self.pending_time = 0.
            sheet = self.sheet
            visible = np.any((sheet.deposited>0)|(sheet.surface_pigment>0)|(sheet.pore_pigment>0),axis=0)
            cleared = self.drawn & ~visible
            self.rgb[cleared] = self.prior_rgb[cleared]
            self.redraw(visible)
            self.drawn = visible
        elif touched is not None:
            self.redraw(touched)

    def dry(self, emit, display, *, seal=True):
        """After drying, optionally bake this layer into the backing for the next glaze."""
        elapsed = 0.
        while self.sheet.surface_water.any() or self.sheet.pore_water.any():
            dt = 2.5 if elapsed<12 else 7.
            self.advance(dt,flush=True)
            emit(display,2)
            elapsed += dt
            if elapsed>1500:
                raise ArithmeticError('Glaze failed to dry')
        np.testing.assert_allclose(self.sheet.balance()['pigment_error_ug'],0.,atol=1.e-8)
        np.testing.assert_allclose(self.sheet.balance()['water_error_ug'],0.,atol=1.e-8)
        if self.sheet.surface_pigment.any() or self.sheet.pore_pigment.any():
            raise ArithmeticError('Mobile pigment remains on a dry sheet')
        for pos, size, edge in zip(self.box,self.page,
                                   (self.sheet.deposited[:,:,0],self.sheet.deposited[:,0],
                                    self.sheet.deposited[:,:,-1],self.sheet.deposited[:,-1])):
            if pos!=size and edge.max()>1.e-8:
                raise ArithmeticError('Pigment reached an artificial patch boundary')
        if seal:
            self.redraw(self.drawn,final=True)


def brush_colour(stroke):
    total = sum(stroke.pigment_ug.values())
    return spectrum_srgb(dry_spectrum({n:.6*m/total for n,m in stroke.pigment_ug.items()}))


def offscreen(point):
    # The bamboo shaft leans towards the upper right, so leaving to the right
    # or above carries the whole brush out of the shot.
    x,y = point
    return np.array((x+8.,-14.)) if y<.8*(128.-x) else np.array((144.,y-7.))


def move_in_air(a,b,patch,display,emit,tint,start_heading,end_heading):
    distance = np.linalg.norm(b-a)
    if distance < 1.e-6:
        return
    n = max(5,round((.17+distance*.012)*FPS))
    along = (b-a)/distance
    normal = np.array([-along[1],along[0]])
    # Rotate the lifted tuft between the two gestures. Its orientation need
    # not reverse abruptly just because the hand returns to a nearby mark.
    start_angle = np.arctan2(start_heading[1],start_heading[0])
    end_angle = np.arctan2(end_heading[1],end_heading[0])
    turn = (end_angle-start_angle+np.pi)%(2*np.pi)-np.pi
    for i in range(1,n+1):
        t = i/n
        s = t*t*(3.-2.*t)
        arch = np.sin(np.pi*t)
        rise = (2.5+min(6.,.12*distance))*arch
        tip = a+(b-a)*s + normal*min(.075*distance,2.4)*arch**2 + np.array((.28,-.48))*rise
        angle = start_angle+s*turn
        heading = np.array((np.cos(angle),np.sin(angle)))
        patch.advance(1/FPS)
        emit(show_brush(display,patch.ppm,tip,heading,0.,rise,tint,long_handle=True),1)


def place_stroke(stroke,patch,display,emit,tint=None):
    """Paint the timed gesture. Supply a tint to also draw the moving brush."""
    brush = patch.brush(stroke)
    points = brush.handle_points.copy()
    points[:, 1:3] += patch.origin
    duration = points[-1,0]
    n = max(2,round(duration*FPS))
    for i in range(1,n+1):
        time = duration*i/n if i<n else duration
        patch.advance(duration/n,brush.advance_to(time),flush=i==n)
        if tint is None:
            emit(display,1)
            continue
        k = max(0,np.searchsorted(points[:,0],time,side='left')-1)
        a,b = points[k:k+2]
        part = (time-a[0])/(b[0]-a[0])
        handle = a[1:] + part*(b[1:]-a[1:])
        footprint = brush.contact_footprint
        if footprint is not None:
            root, tail, width, drag = footprint
            root = root + patch.origin
            toe = root+drag*tail
            heading = -tail
            footprint = root,tail,width,drag
        else:
            toe, heading = handle[:2], b[1:3]-a[1:3]
        emit(show_brush(display,patch.ppm,toe,heading,handle[2],0.,tint,
                        footprint=footprint,long_handle=True),1)
    delivered = stroke.water_ug-brush.remaining_water_ug
    if delivered <= 0.:
        raise ArithmeticError(f'Stroke missed the paper: {stroke.label}')
    return delivered, np.array([stroke.pigment_ug.get(n,0.) for n in patch.names])-brush.remaining_pigment_ug


def export_film(out, name, paint, *, ppm=15, size_mm=SIZE_MM, frame_size=(1920,1080), attribution=None):
    """Stage and encode an HD film and the matching uncompressed dry image."""
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as work:
        film=Path(work)/(name+'.mp4')
        still=Path(work)/(name+'.png')
        w,h = (round(d*ppm) for d in size_mm)
        scale = ['-vf', f'scale={frame_size[0]}:{frame_size[1]}:flags=lanczos'] if (w,h)!=frame_size else []
        credit = ['-metadata', 'copyright='+attribution] if attribution else []
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
             '-s',f'{w}x{h}','-r',str(FPS),'-i','pipe:0','-an',*scale,'-c:v','libx264','-threads','4',
             '-pix_fmt','yuv420p','-crf','17','-preset','fast',*credit,'-movflags','+faststart','-y',str(film)]
        process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            def emit(frame,repeat):
                for _ in range(repeat):
                    process.stdin.write(memoryview(frame))
            image = paint(ppm,emit)
            if image.size != frame_size:
                image = image.resize(frame_size, Image.Resampling.LANCZOS)
            info = PngImagePlugin.PngInfo()
            if attribution:
                info.add_itxt('Copyright', attribution)
            image.save(still, pnginfo=info)
        finally:
            process.stdin.close()
            status=process.wait()
        if status:
            raise RuntimeError(f'FFmpeg exited with status {status}')
        film.replace(out/film.name)
        still.replace(out/still.name)
