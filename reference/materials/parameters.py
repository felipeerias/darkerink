# SPDX-License-Identifier: MPL-2.0
"""Paper transport coefficients and colourant kinetics in the painting model."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Paper:
    """Available pore-water capacity, effective transport and drying coefficients."""
    capacity_ug_mm2: float = 65.
    pore_diffusivity_mm2_s: float = .2
    surface_diffusivity_mm2_s: float = 2.
    infiltration_per_s: float = .08
    evaporation_ug_mm2_s: float = .04
    crossgrain_ratio: float = 1.
    clog_mass_ug_mm2: float | None = None

    def __post_init__(self):
        if not isfinite(self.capacity_ug_mm2) or self.capacity_ug_mm2 <= 0:
            raise ValueError("Paper capacity must be finite and positive")
        for v in (self.pore_diffusivity_mm2_s, self.surface_diffusivity_mm2_s, self.infiltration_per_s,
                  self.evaporation_ug_mm2_s, self.crossgrain_ratio):
            if not isfinite(v) or v < 0:
                raise ValueError("Paper transport coefficients must be finite and nonnegative")
        if self.clog_mass_ug_mm2 is not None and (not isfinite(self.clog_mass_ug_mm2) or self.clog_mass_ug_mm2 <= 0):
            raise ValueError("Clogging mass scale must be finite and positive")


@dataclass(frozen=True)
class Colourant:
    """Kinetics of one conserved nonvolatile species, including its interfacial passage fraction."""
    capture_per_s: float = .002
    release_per_s: float = 0.
    passage: float = 1.
    surface_dispersion_mm2_s: float = 0.

    def __post_init__(self):
        for v in (self.capture_per_s, self.release_per_s, self.surface_dispersion_mm2_s):
            if not isfinite(v) or v < 0:
                raise ValueError("Colourant rates must be finite and nonnegative")
        if not 0 <= self.passage <= 1:
            raise ValueError("Colourant passage must be between zero and one")
