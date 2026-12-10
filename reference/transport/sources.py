# SPDX-License-Identifier: MPL-2.0
"""Finite sources sampled on the painting grid."""
import numpy as np


def disk_coverage(x, y, radius, spacing):
    """Cell averages of a circular source using 8×8 subpixels."""
    if not (np.isfinite(radius) and radius > 0 and np.isfinite(spacing) and spacing > 0):
        raise ValueError("Disk radius and grid spacing must be finite and positive")
    if x.shape != y.shape or x.ndim != 2 or not x.size:
        raise ValueError("Expected matching nonempty two-dimensional coordinate grids")
    room = np.min([-x.min(), x.max(), -y.min(), y.max()]) + spacing / 2
    if not np.isfinite(room) or radius > room:
        raise ValueError("Domain is too small to contain the complete source disk")
    offsets = ((np.arange(8) + .5) / 8 - .5) * spacing
    out = np.zeros_like(x)
    for ox in offsets:
        for oy in offsets:
            out += (x + ox)**2 + (y + oy)**2 <= radius**2
    if not out.any():
        raise ValueError("Source disk has no quadrature samples; use finer grid spacing")
    return out / 64
