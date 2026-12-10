# SPDX-License-Identifier: MPL-2.0
"""Effective paper formation and fibre bundles at 50 µm native sampling."""
from numbers import Integral, Real

import numpy as np
from scipy.ndimage import gaussian_filter


def _standardise(field):
    sd = field.std()
    return (field-field.mean())/sd if sd else np.zeros_like(field)


def _scatter_fibres(rng, shape, centres, angle, length, ppm):
    """Deposit finite, curved and tapered ridges onto the native paper raster."""
    ny, nx = shape
    count = len(angle)
    tangent = np.column_stack((np.cos(angle),np.sin(angle)))
    normal = np.column_stack((-tangent[:,1],tangent[:,0]))
    bow = rng.uniform(-.12,.12,count)*length
    weights = length*rng.uniform(.65,1.35,count)
    deposit = np.zeros(shape,dtype=np.float32)
    samples = 36
    pixels_per_mm = np.mean(ppm)
    for t in (np.arange(samples)+.5)/samples - .5:
        taper = 1.-4.*t*t
        xy = (centres + tangent*(t*length)[:,None] + normal*(taper*bow)[:,None])*ppm - .5
        x,y = np.floor(xy).astype(int).T
        fx,fy = xy.T - (x,y)
        strength = weights*(.35+.65*taper)*pixels_per_mm/samples
        for i,j,weight in ((0,0,(1-fx)*(1-fy)), (1,0,fx*(1-fy)),
                           (0,1,(1-fx)*fy), (1,1,fx*fy)):
            ix,iy = x+i,y+j
            inside = (ix>=0)&(ix<nx)&(iy>=0)&(iy<ny)
            np.add.at(deposit,(iy[inside],ix[inside]),(weight*strength)[inside])
    return deposit


def fibre_surface(width_mm, height_mm, *, seed=31, grain_angle_deg=None):
    """Return a zero-mean, unit-RMS height map, before averaging to solver cells.

    Mixed and directed specimens share the same formation, bundle positions,
    lengths and curvature at a given size and seed. Angles follow the page
    coordinates (x right, y down). Widths and lengths refer to resolved bundles.
    """
    if not all(isinstance(v, Real) and not isinstance(v, bool) and np.isfinite(v) and v > 0
               for v in (width_mm, height_mm)):
        raise ValueError("Paper dimensions must be positive and finite")
    if not isinstance(seed, Integral) or isinstance(seed, bool) or seed < 0:
        raise ValueError("Expected a nonnegative integer fibre seed")
    if grain_angle_deg is not None and (not isinstance(grain_angle_deg, Real)
            or isinstance(grain_angle_deg, bool) or not np.isfinite(grain_angle_deg)):
        raise ValueError("Grain angle must be finite")
    ny, nx = round(20*height_mm), round(20*width_mm)
    if min(ny, nx) < 2:
        raise ValueError("Need at least two native 50 µm samples per paper dimension")
    sampling = np.array([nx/width_mm, ny/height_mm])
    # Continue the sheet outside the page so clipped fibres and convolution do
    # not build up a rim. Compute statistics only on the actual page.
    pad_x, pad_y = np.ceil(4*sampling).astype(int)
    shape = (ny+2*pad_y, nx+2*pad_x)
    page = np.s_[pad_y:pad_y+ny, pad_x:pad_x+nx]
    size = np.array(shape[::-1])/sampling
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(shape, dtype=np.float32)
    formation = _standardise(gaussian_filter(white, .84*sampling[::-1])[page])

    count = max(1, round(1.4*np.prod(size)))
    centres = rng.uniform(0., size, (count, 2))
    angle = rng.uniform(-np.pi, np.pi, count)
    if grain_angle_deg is not None:
        # Compress the angular spread while keeping crossing fibres. A slowly
        # varying local direction lets neighbouring bundles turn together.
        local_angle = (.20*np.sin(.45*centres[:,0]+.29*centres[:,1])
                       + .15*np.cos(.23*centres[:,0]-.51*centres[:,1]))
        angle = np.arctan2(.22*np.sin(angle), np.cos(angle)) + np.deg2rad(grain_angle_deg) + local_angle
    length = np.clip(rng.lognormal(np.log(2.25), .36, count), .7, 4.5)
    fibre = _scatter_fibres(rng, shape, centres, angle, length, sampling)
    bundles = _standardise(gaussian_filter(fibre, .22*sampling[::-1])[page])
    return _standardise(.81*formation + .55*bundles)
