# SPDX-License-Identifier: MPL-2.0
"""Prepare a lit, seeded cold-press sheet and advance a layer of wet marks."""
from dataclasses import replace

import numpy as np

from examples.shared.brush_film import WetGroup
from examples.shared.grain import _sample
from examples.shared.materials import PAPER as WASH_PAPER
from reference.paper.coldpress import coldpress_surface
from reference.optics.reflectance import WAVELENGTHS
from reference.transport.sheet import Colourant

SIZE_MM = (80, 45)
SEED = 31
TOOTH_UM = .5


def paper(ppm, *, size_mm=SIZE_MM):
    w, h = size_mm
    native = coldpress_surface(w, h, seed=SEED)
    z = _sample(native, round(h*ppm), round(w*ppm)).astype(float)
    z = (z-z.mean()) * (TOOTH_UM/z.std())
    # Raking light on the same resolved slopes that carry the surface water.
    dy, dx = np.gradient(z, 1000./ppm)
    light = (1.-3.*dx-1.4*dy)/np.sqrt(1.+dx*dx+dy*dy)
    ivory = .885 + .045/(1.+np.exp(-(WAVELENGTHS-490.)/36.))
    backing = np.clip(light[:,:,None]*ivory, 0., 1.).astype(np.float32)
    return backing, z


def new_layer(marks, factor, ppm, backing, display, z):
    inks = {name: Colourant(capture_per_s=.045, release_per_s=.04, passage=.25)
            for mark in marks for name in mark.pigment_ug}
    transport = replace(WASH_PAPER, surface_diffusivity_mm2_s=WASH_PAPER.surface_diffusivity_mm2_s*factor)
    return WetGroup(marks, ppm, backing, display, paper=transport, paints=inks,
                    elevation_um=z, full_sheet=True, max_step_s=.5)
