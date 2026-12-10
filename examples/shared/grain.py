# SPDX-License-Identifier: MPL-2.0
"""One synthetic warm paper sheet for the gradient and rewetting study."""
from numbers import Real

import numpy as np
from scipy.ndimage import gaussian_filter

from reference.paper.fibres import _scatter_fibres, _standardise
from reference.optics.reflectance import WAVELENGTHS
from reference.paper.relief import _average_axis

WIDTH_MM, HEIGHT_MM = 128, 72
NATIVE_PPM = 15
SEED = 6307


def _fibre_relief(rng, shape):
    """Scatter short curved surface ridges in mm; integrate each along its length."""
    count = 27_000
    centres = rng.uniform((-1.,-1.),(WIDTH_MM+1.,HEIGHT_MM+1.),(count,2))
    angle = rng.uniform(0.,np.pi,count)
    length = np.clip(rng.lognormal(np.log(.72),.48,count),.22,2.4)
    return _standardise(gaussian_filter(
        _scatter_fibres(rng, shape, centres, angle, length, NATIVE_PPM), .60))


def _sample(field, height, width):
    if field.shape == (height,width):
        return field
    ny,nx = field.shape
    if ny%height == 0 and nx%width == 0:
        return field.reshape(height,ny//height,width,nx//width).mean(axis=(1,3))
    return _average_axis(_average_axis(field,height).T,width).T.astype(np.float32)


def paper_surface(ppm=NATIVE_PPM):
    """Return relative diffuse illumination and signed paper elevations in µm.

    Native samples cover 1/15 mm square. Coarser cells integrate the very
    same specimen and its apparent reflectance under fixed diffuse side light.
    The native RMS height borrows the 6.5 µm scale in the paper-tooth study.
    Fibre shapes, correlation scales, paper colour and lighting are illustrative.
    """
    if isinstance(ppm,bool) or not isinstance(ppm,Real) or not np.isfinite(ppm) or ppm<=0:
        raise ValueError('Expected a positive finite number of cells per mm')
    width,height = round(WIDTH_MM*ppm), round(HEIGHT_MM*ppm)
    if min(width,height)<1 or not np.allclose((width,height),(WIDTH_MM*ppm,HEIGHT_MM*ppm),rtol=0,atol=1.e-10):
        raise ValueError('Paper dimensions must span whole cells')
    shape = (HEIGHT_MM*NATIVE_PPM,WIDTH_MM*NATIVE_PPM)
    rng = np.random.default_rng(SEED)

    def field_at_scale(y_mm,x_mm):
        white = rng.standard_normal(shape,dtype=np.float32)
        return _standardise(gaussian_filter(white,(y_mm*NATIVE_PPM,x_mm*NATIVE_PPM)))

    formation = field_at_scale(.78,1.10)
    tooth = field_at_scale(.17,.23)
    fine = field_at_scale(.065,.095)
    fibre = _fibre_relief(rng,shape)
    z = 6.5*_standardise(.36*formation + .78*tooth + .23*fine + .39*fibre)

    # The same elevations redirect light and guide the water. Small local
    # differences in packing also vary the bare sheet's scattering strength.
    dy,dx = np.gradient(z,1000./NATIVE_PPM)
    relief_light = -.78*dx - .46*dy
    variation = relief_light + .008*formation + .0045*fibre
    light = 1. + .055*np.tanh(variation/.055)
    return _sample(light,height,width), _sample(z,height,width)


def paper_fields(ppm=NATIVE_PPM):
    """Combine the sheet's relief and illumination with its warm paper spectrum."""
    light, z = paper_surface(ppm)
    warm = (.81+.11/(1.+np.exp(-(WAVELENGTHS-489.)/36.))).astype(np.float32)
    return light[:,:,None]*warm, z
