# SPDX-License-Identifier: MPL-2.0
"""Cell-averaged paper elevation in micrometres over a rectangular sheet."""
from numbers import Integral, Real

import numpy as np


def generated_elevation(x_mm, y_mm, rms_um, wavelength_mm, seed=0):
    """Sample one continuous, reproducible sheet on a uniform cell-centred mesh.

    RMS is the continuous areal standard deviation over the sheet. Coarse
    cells average out short wavelengths, so their observed RMS can be lower.
    """
    if isinstance(rms_um, bool) or not isinstance(rms_um, Real) or not np.isfinite(rms_um) or rms_um < 0:
        raise ValueError("Relief RMS must be finite and nonnegative")
    if (isinstance(wavelength_mm, bool) or not isinstance(wavelength_mm, Real)
            or not np.isfinite(wavelength_mm) or wavelength_mm <= 0):
        raise ValueError("Relief wavelength must be finite and positive")
    if isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0:
        raise ValueError("Relief seed must be a nonnegative integer")
    x, y = np.asarray(x_mm, dtype=float), np.asarray(y_mm, dtype=float)
    if x.shape != y.shape or x.ndim != 2 or min(x.shape) < 2:
        raise ValueError("Expected matching two-dimensional cell-centre grids")
    dx, dy = x[0, 1]-x[0, 0], y[1, 0]-y[0, 0]
    if not (dx > 0 and dy > 0 and np.allclose(x, x[0, 0]+dx*np.arange(x.shape[1]), rtol=0, atol=1.e-9)
            and np.allclose(y, y[0, 0]+dy*np.arange(y.shape[0])[:,None], rtol=0, atol=1.e-9)):
        raise ValueError("Expected uniformly spaced rectangular cell centres")
    if rms_um == 0:
        return np.zeros_like(x)

    # Six plane waves with independent phases. The requested lateral scale
    # controls all wavelengths, independent of paper formation and cell size.
    rng = np.random.default_rng(seed)
    angle = rng.uniform(0, 2*np.pi, 6)
    phase = rng.uniform(0, 2*np.pi, 6)
    frequency = 1/(wavelength_mm*np.array([.65, .8, .95, 1.1, 1.35, 1.6]))
    fx, fy = np.cos(angle)*frequency, np.sin(angle)*frequency
    width, height = dx*x.shape[1], dy*y.shape[0]
    xc = x - .5*(x[0,0]+x[0,-1])
    yc = y - .5*(y[0,0]+y[-1,0])

    def domain_mean(kx, ky, phi):
        return np.cos(phi)*np.sinc(kx*width)*np.sinc(ky*height)

    mean = domain_mean(fx, fy, phase).sum()
    # cos(a)cos(b) = (cos(a-b) + cos(a+b))/2. Normalising on the
    # continuous rectangle keeps the same surface on every refinement.
    square_mean = 0.
    for sign in (-1, 1):
        square_mean += .5*domain_mean(fx[:,None]+sign*fx, fy[:,None]+sign*fy,
                                      phase[:,None]+sign*phase).sum()
    variance = square_mean - mean**2
    if variance <= np.finfo(float).eps:
        raise ValueError("Relief wavelength gives unresolved height variation over this sheet")
    field = np.full_like(x, -mean)
    for kx, ky, phi in zip(fx, fy, phase):
        field += np.sinc(kx*dx)*np.sinc(ky*dy)*np.cos(2*np.pi*(kx*xc+ky*yc)+phi)
    return field*(rms_um/np.sqrt(variance))


def _average_axis(values, size):
    """Integrate piecewise-constant source pixels over equal target intervals on axis 0."""
    count = len(values)
    if size == count:
        return values
    if size % count == 0:
        return np.repeat(values, size//count, axis=0)
    # Integer edges on a common axis avoid rounding an edge onto the wrong
    # side of a ridge. Accumulate differences from the first source height
    # so equal-height terraces remain exactly level on a new mesh.
    result = np.empty((size, values.shape[1]))
    for j in range(size):
        lo, hi = j*count, (j+1)*count
        first, last = lo//size, (hi-1)//size
        starts = size*np.arange(first,last+1)
        overlap = np.minimum(hi, starts+size) - np.maximum(lo, starts)
        result[j] = values[first] + (overlap/count) @ (values[first:last+1]-values[first])
    return result


def elevation_from_scene(spec, x, y):
    """Read a signed full-page map or construct a continuous procedural specimen."""
    if not isinstance(spec, dict):
        raise ValueError("Relief must specify a height map or generator")
    if set(spec) == {"elevation_um"}:
        source = np.asarray(spec["elevation_um"])
        if source.dtype.kind not in "iuf":
            raise ValueError("Elevation must contain real numbers in µm")
        source = np.asarray(source, dtype=float)
        if not np.isfinite(source).all() or source.ndim not in (0, 2) or not source.size:
            raise ValueError("Expected a finite elevation or a nonempty rectangular height map in µm")
        if source.ndim == 0:
            return np.full(x.shape, float(source))
        if source.shape == x.shape:
            return source.copy()
        # Subtract a reference height to avoid accumulating a large common datum.
        datum = source[0,0]
        values = _average_axis(source-datum, x.shape[0])
        return _average_axis(values.T, x.shape[1]).T + datum
    if set(spec) in ({"rms_um", "wavelength_mm"}, {"rms_um", "wavelength_mm", "seed"}):
        return generated_elevation(x, y, **spec)
    raise ValueError("Choose elevation_um, or rms_um and wavelength_mm with an optional seed")
