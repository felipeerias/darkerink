# SPDX-License-Identifier: MPL-2.0
"""Static paper inputs on a fixed 48 × 32 mm page, independent of the paint."""
from functools import lru_cache
import hashlib

import numpy as np

from reference.painting import formation_field
from reference.paper.coldpress import coldpress_surface
from reference.paper.relief import elevation_from_scene

SIZE_MM = (48, 32)
TOOTH_UM = .5
FORMATION = dict(seed=31, sigma=.18)


@lru_cache(maxsize=1)
def native():
    heights = TOOTH_UM*coldpress_surface(*SIZE_MM, seed=31)
    heights.setflags(write=False)
    return heights


def grid(width):
    h = SIZE_MM[0]/width
    return np.meshgrid((np.arange(width)+.5)*h, (np.arange(round(SIZE_MM[1]/h))+.5)*h)


@lru_cache(maxsize=4)
def heights(width):
    # Average the same native sheet at each resolution. Preserve valley
    # depth in physical units without renormalising the coarser mesh.
    values = elevation_from_scene({"elevation_um": native()}, *grid(width))
    values.setflags(write=False)
    return values


def lighting(elevation_um, spacing_mm):
    """Raking light from examples/shared/sheet.py, applied to the study's paper spectrum."""
    dy, dx = np.gradient(elevation_um, 1000*spacing_mm)
    return (1.-3.*dx-1.4*dy)/np.sqrt(1.+dx*dx+dy*dy)


@lru_cache(maxsize=4)
def sheet_bytes(width):
    sigma = FORMATION["sigma"]
    field = formation_field(*grid(width), FORMATION["seed"])
    mobility = np.exp(sigma*field - .5*sigma**2)
    return np.stack([heights(width), mobility], axis=-1).astype("<f4").tobytes()


def paper_input(width):
    return dict(url=f"coldpress-{width}.bin", sha256=hashlib.sha256(sheet_bytes(width)).hexdigest(),
                rms_um=TOOTH_UM)
