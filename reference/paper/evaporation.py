# SPDX-License-Identifier: MPL-2.0
"""Water loss from a printed sheet using Murali et al.'s paper/air parameters."""

import numpy as np

from reference.transport.finite_line import FiniteLine


AMBIENT_C = 25.
AMBIENT_RH = .30
MASS_TRANSFER_M_S = .0028
HEAT_TRANSFER_W_M2_K = 9.
LATENT_HEAT_J_KG = 2441700.
MONOLAYER = .061
GAB_C = 18.647
GAB_K = .85


def gab_moisture(activity):
    x = GAB_K * activity
    return MONOLAYER * GAB_C * x / ((1. - x) * (1. + (GAB_C - 1.) * x))


def vapour_density_kg_m3(temp_c):
    pressure_pa = 610.78 * np.exp(17.2694 * temp_c / (temp_c + 238.3))
    return .018 * pressure_pa / (8.314 * (temp_c + 273.15))


class PaperEvaporation:
    """Tabulate evaporation per second of available capacity above ambient.

    In the cooled case local heat supply from air balances latent heat loss.
    The two thermal cases share the same isotherm and mass-transfer parameters.
    """

    def __init__(self, capacity_ug_mm2, sheet_mass_ug_mm2, *, cooled, intervals=1024):
        if not all(np.isfinite(x) and x > 0 for x in (capacity_ug_mm2, sheet_mass_ug_mm2)):
            raise ValueError("Positive finite sheet mass and available capacity are required")
        if not isinstance(intervals, int) or intervals < 2:
            raise ValueError("At least two activity intervals are required")
        self.capacity_ug_mm2 = capacity_ug_mm2
        activity = np.linspace(AMBIENT_RH, 1., intervals + 1)
        self.saturation = (gab_moisture(activity) - gab_moisture(AMBIENT_RH)) * sheet_mass_ug_mm2 / capacity_ug_mm2
        ambient_density = vapour_density_kg_m3(AMBIENT_C) * AMBIENT_RH

        def flux(temp):
            return MASS_TRANSFER_M_S * (activity * vapour_density_kg_m3(temp) - ambient_density)

        self.temperature_c = np.full_like(activity, AMBIENT_C)
        if cooled:
            low = np.full_like(activity, -10.)
            high = self.temperature_c.copy()
            for _ in range(48):
                mid = .5 * (low + high)
                heating = HEAT_TRANSFER_W_M2_K * (AMBIENT_C - mid)
                needs_cooling = heating < LATENT_HEAT_J_KG * flux(mid)
                high = np.where(needs_cooling, mid, high)
                low = np.where(needs_cooling, low, mid)
            self.temperature_c = .5 * (low + high)
            self.temperature_c[0] = AMBIENT_C
        # 1 microgram per square millimetre is .001 kg per square metre.
        self.rates = flux(self.temperature_c) / (.001 * capacity_ug_mm2)
        self.rates[0] = 0.
        self.slopes = np.r_[np.diff(self.rates) / np.diff(self.saturation), 0.]

    def rate(self, saturation):
        """Normalized rate and Newton slope, constant above unit water activity."""
        i = np.clip(np.searchsorted(self.saturation, saturation, side="right") - 1, 0, len(self.slopes) - 1)
        return self.rates[i] + self.slopes[i] * (saturation - self.saturation[i]), self.slopes[i]

    def implicit_removal(self, total_water, dt):
        """Water removed by a local backward Euler step, including a surface pool.

        On a linear segment of the tabulated sink R(s), s + dt R(s) is
        linear and increasing. Invert this mapping at the old water content.
        Above internal capacity evaporation uses the rate at unit saturation.
        """
        if dt < 0 or not np.isfinite(dt):
            raise ValueError("The evaporation step must be finite and nonnegative")
        knots, rates = self.saturation, self.rates
        if knots[-1] > 1.:
            end = np.searchsorted(knots, 1.)
            knots = np.r_[knots[:end], 1.]
            rates = np.r_[rates[:end], self.rate(1.)[0]]
        return dt * np.interp(total_water, knots + dt*rates, rates)

    def cooling_k(self, saturation):
        return AMBIENT_C - np.interp(saturation, self.saturation, self.temperature_c)


class ActivityLine(FiniteLine):
    """FiniteLine with a prescribed water-activity evaporation law."""

    def __init__(self, load_ug_mm, *, evaporation, **kwargs):
        super().__init__(load_ug_mm, capacity_ug_mm2=evaporation.capacity_ug_mm2, loss_per_s=0., **kwargs)
        self.evaporation = evaporation

    def _water_step(self, old, dt):
        return self._solve_capped_step(old, dt, self.diffusivity_mm2_s, 0., sink=self.evaporation.rate)

    def _evaporation_increment_ug_mm(self, dt):
        removed = self.widths_mm @ self.evaporation.rate(self.pore_saturation)[0]
        return 2. * self.capacity_ug_mm2 * dt * removed
