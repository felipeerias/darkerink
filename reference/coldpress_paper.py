# SPDX-License-Identifier: MPL-2.0
"""Seeded paper height fields fitted to the scan-derived Terschelling grain."""
from numbers import Integral, Real

import numpy as np
from scipy.fft import fftfreq, irfft2, next_fast_len, rfft2, rfftfreq


# Fit on the upper half of the relative-height crop, with 50 µm input cells.
# Lengths are covariance envelope standard deviations, along/across the grain.
# Refit with studies/reference/appearance/fit_coldpress.py.
RIDGE_LENGTHS_MM = (1.28455, .46663)
BACKGROUND_LENGTHS_MM = (.47959, .46437)
RIDGE_FREQUENCY_PER_MM = .51157
RIDGE_VARIANCE_FRACTION = .30691
GRAIN_ANGLE_DEG = 7.58654
HEIGHT_STRETCH = 1.07933
HEIGHT_ASYMMETRY = .07638


def coldpress_surface(width_mm, height_mm, *, seed=31):
    """Return fresh zero-mean, unit-RMS native elevations at about 20 cells/mm."""
    if not all(isinstance(v, Real) and not isinstance(v, bool) and np.isfinite(v) and v > 0
               for v in (width_mm, height_mm)):
        raise ValueError("Paper dimensions must be positive and finite")
    if not isinstance(seed, Integral) or isinstance(seed, bool) or seed < 0:
        raise ValueError("Expected a nonnegative integer grain seed")
    nx, ny = round(20*width_mm), round(20*height_mm)
    if min(nx, ny) < 2:
        raise ValueError("Need at least two native 50 µm samples per dimension")
    dx, dy = width_mm/nx, height_mm/ny
    # Generate beyond the requested sheet. The two edges of the crop then
    # sample different material even though the FFT itself is periodic.
    margin_mm = 4*max(RIDGE_LENGTHS_MM + BACKGROUND_LENGTHS_MM)
    pad_x, pad_y = int(np.ceil(margin_mm/dx)), int(np.ceil(margin_mm/dy))
    shape = (next_fast_len(ny+2*pad_y), next_fast_len(nx+2*pad_x))
    fx, fy = rfftfreq(shape[1], dx)[None, :], fftfreq(shape[0], dy)[:, None]
    angle = np.deg2rad(GRAIN_ANGLE_DEG)
    along = fx*np.cos(angle) + fy*np.sin(angle)
    across = fy*np.cos(angle) - fx*np.sin(angle)

    def gaussian_power(lengths, centre):
        a, b = lengths
        return a*b*np.exp(-2*np.pi**2*((a*along)**2 + (b*(across-centre))**2))

    # A broad background plus ridges with a preferred, irregular spacing.
    # Pairing opposite frequencies gives a real field without prescribing phase.
    ridge = (gaussian_power(RIDGE_LENGTHS_MM, RIDGE_FREQUENCY_PER_MM)
             + gaussian_power(RIDGE_LENGTHS_MM, -RIDGE_FREQUENCY_PER_MM))*.5
    power = (RIDGE_VARIANCE_FRACTION*ridge
             + (1-RIDGE_VARIANCE_FRACTION)*gaussian_power(BACKGROUND_LENGTHS_MM, 0.))
    white = np.random.default_rng(seed).standard_normal(shape)
    field = irfft2(rfft2(white)*np.sqrt(power), s=shape)[pad_y:pad_y+ny, pad_x:pad_x+nx]
    gaussian = (field-field.mean())/field.std()
    heights = np.sinh(HEIGHT_STRETCH*np.arcsinh(gaussian) + HEIGHT_ASYMMETRY)
    return (heights-heights.mean())/heights.std()
