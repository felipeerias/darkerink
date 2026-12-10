# SPDX-License-Identifier: MPL-2.0
"""Illustrative wash and pigment settings used by the example paintings."""
from reference.paint_transport import Colourant, Paper


PAPER = Paper(capacity_ug_mm2=65., surface_diffusivity_mm2_s=1.1, pore_diffusivity_mm2_s=.08,
              infiltration_per_s=.07, evaporation_ug_mm2_s=.95)
# Illustrative kinetics: carmin can remobilise more readily than ultramarine.
PAINTS = {
    'ultramarine': Colourant(capture_per_s=.045, release_per_s=.065, passage=.24),
    'yellow_ochre': Colourant(capture_per_s=.084, release_per_s=.018, passage=.20),
    'permanent_carmin': Colourant(capture_per_s=.028, release_per_s=.20, passage=.38),
}


# The stock strip ink contains 14.5% nonvolatile solids by mass (soot and binder).
SOLIDS_PER_WATER = .145 / (1. - .145)


def stock(flow):
    return Paper(capacity_ug_mm2=58, surface_diffusivity_mm2_s=flow, pore_diffusivity_mm2_s=.016,
                 infiltration_per_s=.15, evaporation_ug_mm2_s=1.4, crossgrain_ratio=.8)


def inks(names):
    return {n:Colourant(capture_per_s=.07,passage=.29,release_per_s=.015) for n in names}
