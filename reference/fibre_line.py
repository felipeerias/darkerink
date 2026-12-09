# SPDX-License-Identifier: MPL-2.0
"""Transverse pure-water transport with bounded pore and fibre storage."""

from math import inf

import numpy as np

from .finite_line import FiniteLine


class FibreLine(FiniteLine):
    """Finite dose on a sheet with mobile pore water and immobile fibre water.

    Quantities P (pore), F (fibre), and H (surface) are local excess water in
    units of the sheet's total available areal capacity. P is bounded by
    p=1-f and F by f=fibre_fraction. Pore saturation s=P/p sets potential
    D*s**m + D_surface*H. The reversible exchange into fibres is h*(f*s-F)
    in capacity units per second. Evaporation removes k*P and k*F from the
    two compartments. A supplied dose enters the pore/surface compartment.
    Finite-rate fibres start at their ambient water content (F=0).

    exchange_rate_per_s=inf enforces F=f*s at each instant including initial
    deposition. This yields the original single-store FiniteLine water law.
    """

    def __init__(self, load_ug_mm, *, fibre_fraction, exchange_rate_per_s, capacity_ug_mm2,
                 diffusivity_mm2_s, loss_per_s, surface_diffusivity_mm2_s=0., power=2,
                 footprint_mm=.2, half_length_mm=8., cells=160, wet_fraction=.035,
                 application_duration_s=0.):
        if not 0. <= fibre_fraction < 1.:
            raise ValueError("Fibre storage must be a fraction in [0, 1)")
        if not 0. <= exchange_rate_per_s:
            raise ValueError("Exchange rate must be nonnegative or positive infinity")
        super().__init__(load_ug_mm, capacity_ug_mm2=capacity_ug_mm2, diffusivity_mm2_s=diffusivity_mm2_s,
                         loss_per_s=loss_per_s, surface_diffusivity_mm2_s=surface_diffusivity_mm2_s,
                         power=power, footprint_mm=footprint_mm, half_length_mm=half_length_mm, cells=cells,
                         wet_fraction=wet_fraction, dye_mass_fraction=0., application_duration_s=application_duration_s)
        self.fibre_fraction = fibre_fraction
        self.exchange_rate_per_s = exchange_rate_per_s
        self._pore_fraction = 1. - fibre_fraction
        self._equilibrium = exchange_rate_per_s == inf or fibre_fraction == 0.
        self._fibre = np.zeros_like(self._water)
        if self._equilibrium:
            self._fibre = fibre_fraction * np.minimum(self._water, 1.)
        self.max_wet_width_mm = self.wet_width_mm

    @property
    def fibre_water(self):
        """Fibre water F per total available sheet capacity."""
        return self._fibre.copy()

    @property
    def mobile_pore_water(self):
        """Mobile pore water P per total available sheet capacity."""
        if self._equilibrium:
            return self._pore_fraction * np.minimum(self._water, 1.)
        return np.minimum(self._water - self._fibre, self._pore_fraction)

    @property
    def mobile_pore_saturation(self):
        return self.mobile_pore_water / self._pore_fraction

    @property
    def internal_saturation(self):
        """In-sheet water (P+F) per available sheet capacity, the optical observable."""
        if self._equilibrium:
            return np.minimum(self._water, 1.)
        return np.minimum(self._water, self._pore_fraction + self._fibre)

    @property
    def pore_saturation(self):
        """Legacy FiniteLine aggregate in-sheet observable, including fibre water."""
        return self.internal_saturation

    @property
    def surface_water(self):
        if self._equilibrium:
            return np.maximum(self._water - 1., 0.)
        return np.maximum(self._water - (self._fibre + self._pore_fraction), 0.)

    @property
    def fibre_water_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ self._fibre)

    @property
    def mobile_pore_water_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ self.mobile_pore_water)

    def _take_step(self, old_water, old_dye, dt):
        if self._equilibrium:
            if not super()._take_step(old_water, old_dye, dt):
                return False
            self._fibre = self.fibre_fraction * np.minimum(self._water, 1.)
            return True

        # Backward Euler gives F_new = a + b*s where s=min(M_new/p, 1)
        # and M is pore + surface water. Eliminating F_new from the total
        # balance leaves a scalar capped-water solve for M_new/p. Applying the
        # identical interface transfer to neighbouring cells conserves water.
        loss = dt * self.loss_per_s
        exchange = dt * self.exchange_rate_per_s
        denominator = 1. + loss + exchange
        a = self._fibre / denominator
        exchange_weight = 1. if exchange == inf else exchange / denominator
        b = self.fibre_fraction * exchange_weight
        p = self._pore_fraction
        rhs = (old_water - self._fibre + exchange_weight*self._fibre) / p
        effective_loss = loss + (1. + loss) * b / p
        updated = self._solve_capped_step(rhs, dt, self.diffusivity_mm2_s / p, effective_loss)
        if updated is None:
            return False
        mobile, _ = updated
        self._fibre = a + b * np.minimum(mobile, 1.)
        self._water = p * mobile + self._fibre
        return True
