# SPDX-License-Identifier: MPL-2.0
"""Conservative transverse spreading after a finite line dose on a uniform sheet."""

from math import isfinite

import numpy as np
from scipy.linalg import solve_banded

from .solute import _transport_inventory


class FiniteLine:
    """One symmetric cross section of a freshly deposited line with sealed edges.

    Water above ambient is measured in units of available areal capacity. If U
    is the total, S=min(U,1) fills the paper and H=U-S is ponded liquid.
    Available capacity can lump void space and fibre uptake. The
    one-dimensional transport potential is D*S**m + D_surface*H. Evaporation
    removes k*S capacity units/s, giving a constant exposed-area rate while
    ponded and falling proportionally to the available internal water thereafter.

    Dissolved concentration C is dye mass per mass of water. Instantaneous
    linear retention K gives a total areal dye inventory proportional to
    (S+H+K)*C. Both liquid compartments share C. Deposited dye mass is fixed
    by the ink recipe even when K>0. All integrated budgets refer to both
    sides of a line per mm in the printing direction. A positive application
    duration supplies the stock uniformly across the footprint over that time.
    """

    def __init__(self, load_ug_mm, *, capacity_ug_mm2, diffusivity_mm2_s, loss_per_s,
                 retention_capacity=0., surface_diffusivity_mm2_s=0., power=2,
                 footprint_mm=.2, dye_mass_fraction=.00025, half_length_mm=8.,
                 cells=160, wet_fraction=.035, dye_fraction=.30, application_duration_s=0.):
        rates = (load_ug_mm, diffusivity_mm2_s, loss_per_s, retention_capacity,
                 surface_diffusivity_mm2_s, application_duration_s)
        if not all(isfinite(v) and v >= 0 for v in rates):
            raise ValueError("Dose and transport parameters must be finite and nonnegative")
        if not isfinite(capacity_ug_mm2) or capacity_ug_mm2 <= 0:
            raise ValueError("Available water capacity must be finite and positive")
        if not isfinite(half_length_mm) or not 0 < footprint_mm < 2 * half_length_mm:
            raise ValueError("The footprint must be finite, positive and fit inside the sheet")
        if not 0 <= dye_mass_fraction < 1 or not 0 < wet_fraction < 1 or not 0 < dye_fraction < 1:
            raise ValueError("Expected a dilute waterborne ink and fractional observation thresholds")
        if not isfinite(power) or power < 1:
            raise ValueError("Transport power must be finite and at least one")
        if isinstance(cells, bool) or not isinstance(cells, int) or cells < 2:
            raise ValueError("At least two cells are required")
        self.capacity_ug_mm2 = capacity_ug_mm2
        self.diffusivity_mm2_s = diffusivity_mm2_s
        self.surface_diffusivity_mm2_s = surface_diffusivity_mm2_s
        self.loss_per_s = loss_per_s
        self.retention_capacity = retention_capacity
        self.power = power
        self.half_length_mm = half_length_mm
        self.dye_fraction = dye_fraction
        self.application_duration_s = application_duration_s
        # Place a face at the footprint edge. This preserves both initial
        # inventories exactly, including when the footprint uses just one cell.
        radius = footprint_mm / 2
        covered = max(1, min(cells - 1, round(cells * radius / half_length_mm)))
        edges = np.r_[np.linspace(0., radius, covered + 1),
                      np.linspace(radius, half_length_mm, cells - covered + 1)[1:]]
        self.widths_mm = np.diff(edges)
        self.centres_mm = (edges[:-1] + edges[1:]) / 2
        self._face_spacing_mm = np.diff(self.centres_mm)
        self.initial_water_ug_mm = load_ug_mm * (1 - dye_mass_fraction)
        self.initial_dye_ug_mm = load_ug_mm * dye_mass_fraction
        self._dose_water = np.zeros(cells)
        self._dose_water[:covered] = self.initial_water_ug_mm / (footprint_mm * capacity_ug_mm2)
        self._dose_dye = np.zeros(cells)
        self._dose_dye[:covered] = self.widths_mm[:covered] * self.initial_dye_ug_mm / (
            footprint_mm * capacity_ug_mm2)
        self._applied_fraction = 0. if application_duration_s else 1.
        self._water = self._dose_water * self._applied_fraction
        self._dye = self._dose_dye * self._applied_fraction
        # One fixed detector level for both instantaneous and timed delivery.
        self._wet_threshold = wet_fraction * min(1., self._dose_water[0])
        self.time_s = 0.
        self.evaporated_water_ug_mm = 0.
        self.max_wet_width_mm = footprint_mm if self.supplied_water_ug_mm else 0.
        self.max_dye_width_mm = footprint_mm if self.supplied_dye_ug_mm else 0.
        self.wet_peak_time_s = self.dye_peak_time_s = 0.
        self._footprint_mm = footprint_mm

    @property
    def pore_saturation(self):
        """Filled fraction of the sheet's available internal water capacity."""
        return np.minimum(self._water, 1.)

    @property
    def surface_water(self):
        """Pooled water per unit area in multiples of the paper's water capacity."""
        return np.maximum(0., self._water - 1.)

    @property
    def dye_ug_mm2(self):
        """Total dye per sheet area, including dye in ponded liquid."""
        return self.capacity_ug_mm2 * self._dye / self.widths_mm

    @property
    def pore_water_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ self.pore_saturation)

    @property
    def surface_water_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ self.surface_water)

    @property
    def total_water_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ self._water)

    @property
    def total_dye_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * self._dye.sum()

    @property
    def concentration(self):
        capacity = self.widths_mm * (self._water + self.retention_capacity)
        return np.divide(self._dye, capacity, out=np.zeros_like(capacity), where=capacity > 0)

    @property
    def surface_dye_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ (self.surface_water * self.concentration))

    @property
    def pore_dye_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * (self.widths_mm @ (self.pore_saturation * self.concentration))

    @property
    def retained_dye_ug_mm(self):
        return 2 * self.capacity_ug_mm2 * self.retention_capacity * (self.widths_mm @ self.concentration)

    @property
    def dry_dye_ug_mm(self):
        no_capacity = self._water + self.retention_capacity == 0.
        return 2 * self.capacity_ug_mm2 * self._dye[no_capacity].sum()

    @property
    def supplied_water_ug_mm(self):
        return self.initial_water_ug_mm * self._applied_fraction

    @property
    def supplied_dye_ug_mm(self):
        return self.initial_dye_ug_mm * self._applied_fraction

    @property
    def remaining_to_apply_water_ug_mm(self):
        return self.initial_water_ug_mm * (1. - self._applied_fraction)

    @property
    def remaining_to_apply_dye_ug_mm(self):
        return self.initial_dye_ug_mm * (1. - self._applied_fraction)

    @property
    def water_balance_error_ug_mm(self):
        return (self.supplied_water_ug_mm - self.evaporated_water_ug_mm -
                self.pore_water_ug_mm - self.surface_water_ug_mm)

    @property
    def dye_balance_error_ug_mm(self):
        return self.supplied_dye_ug_mm - self.total_dye_ug_mm

    def _full_width(self, profile, threshold):
        i = np.flatnonzero(profile > threshold)
        if not i.size:
            return 0.
        if self.time_s == 0. or (self.diffusivity_mm2_s == 0. and self.surface_diffusivity_mm2_s == 0.):
            return self._footprint_mm
        last = i[-1]
        if last == len(profile) - 1:
            return 2 * self.half_length_mm
        f = (profile[last] - threshold) / (profile[last] - profile[last + 1])
        return 2 * (self.centres_mm[last] + f * self._face_spacing_mm[last])

    @property
    def wet_width_mm(self):
        return self._full_width(self.pore_saturation, self._wet_threshold)

    def pore_width_mm(self, fraction_of_current_peak):
        """Full width at a fraction of the current peak in-paper excess water."""
        if not 0 < fraction_of_current_peak < 1:
            raise ValueError("The fraction of the current peak must be in (0, 1)")
        pore = self.pore_saturation
        return self._full_width(pore, fraction_of_current_peak * pore.max())

    @property
    def dye_width_mm(self):
        dye = self.dye_ug_mm2
        return self._full_width(dye, self.dye_fraction * dye.max())

    def advance_to(self, time_s, *, max_step_s):
        """Advance to an absolute time and measure peak widths on every accepted step."""
        if not isfinite(time_s) or time_s < self.time_s or not isfinite(max_step_s) or max_step_s <= 0:
            raise ValueError("Expected a finite future time and a positive finite step")
        step = max_step_s
        while self.time_s < time_s:
            end = min(self.time_s + step, time_s)
            fraction = self._applied_fraction
            old_water, old_dye = self._water, self._dye
            if self.time_s < self.application_duration_s:
                # Resolve even brief exposures inside a much longer requested
                # interval. Land on source shutoff before any source-free step.
                end = min(end, self.application_duration_s, self.time_s + self.application_duration_s / 8.)
                fraction = end / self.application_duration_s
                increment = fraction - self._applied_fraction
                old_water = old_water + increment * self._dose_water
                old_dye = old_dye + increment * self._dose_dye
            dt = end - self.time_s
            if dt <= 0:
                raise ArithmeticError("Time step is below floating-point resolution")
            if not self._take_step(old_water, old_dye, dt):
                step = dt / 2
                continue
            self._applied_fraction = fraction
            self.time_s = end
            self.evaporated_water_ug_mm += self._evaporation_increment_ug_mm(dt)
            wet, coloured = self.wet_width_mm, self.dye_width_mm
            if wet > self.max_wet_width_mm:
                self.max_wet_width_mm, self.wet_peak_time_s = wet, end
            if coloured > self.max_dye_width_mm:
                self.max_dye_width_mm, self.dye_peak_time_s = coloured, end
            # A transiently stiff wetting edge may require a smaller step.
            step = min(1.5 * step, max_step_s)

    def _take_step(self, old_water, old_dye, dt):
        updated = self._water_step(old_water, dt)
        if updated is None:
            return False
        water, flux = updated
        if self.initial_dye_ug_mm:
            capacity = self.widths_mm * (water + self.retention_capacity)
            dye, _, _ = _transport_inventory(old_dye, capacity,
                                             np.maximum(flux, 0.), np.maximum(-flux, 0.))
            self._dye = dye
        self._water = water
        return True

    def _evaporation_increment_ug_mm(self, dt):
        return dt * self.loss_per_s * self.pore_water_ug_mm

    def _water_step(self, old, dt):
        return self._solve_capped_step(old, dt, self.diffusivity_mm2_s, dt * self.loss_per_s)

    def _solve_capped_step(self, old, dt, diffusivity, loss, *, sink=None):
        """Implicit transport with unit internal capacity and a sink on internal water.

        The default sink over this step is loss * S. An optional sink(S)
        provides a physical rate per second and its derivative with respect
        to S. The caller records the corresponding evaporation increment.
        """
        face_scale = dt / self._face_spacing_mm
        widths = self.widths_mm

        def residual(u):
            pore = np.minimum(u, 1.)
            potential = diffusivity * pore**self.power + self.surface_diffusivity_mm2_s * (u - pore)
            flux = -face_scale * np.diff(potential)
            removed = loss * pore if sink is None else dt * sink(pore)[0]
            error = u - old + removed
            error[:-1] += flux / widths[:-1]
            error[1:] -= flux / widths[1:]
            return error, flux

        u = old
        error, flux = residual(u)
        norm = np.max(abs(error))
        tol = 5e-13 * max(old.max(), 1e-90)
        bands = np.zeros((3, len(u)))
        for _ in range(32):
            if norm == 0.:
                return u, flux
            unsaturated = u <= 1.
            pore = np.minimum(u, 1.)
            slope = np.where(unsaturated,
                             self.power * diffusivity * pore**(self.power-1),
                             self.surface_diffusivity_mm2_s)
            loss_slope = loss if sink is None else dt * sink(pore)[1]
            bands[1] = 1. + loss_slope * unsaturated
            bands[1, :-1] += face_scale * slope[:-1] / widths[:-1]
            bands[1, 1:] += face_scale * slope[1:] / widths[1:]
            bands[0, 1:] = -face_scale * slope[1:] / widths[:-1]
            bands[2, :-1] = -face_scale * slope[:-1] / widths[1:]
            correction = solve_banded((1, 1), bands, -error, check_finite=False)
            for _ in range(16):
                proposed = np.maximum(0., u + correction)
                new_error, new_flux = residual(proposed)
                new_norm = np.max(abs(new_error))
                if new_norm <= tol:
                    return proposed, new_flux
                if new_norm < norm:
                    u, error, norm = proposed, new_error, new_norm
                    break
                correction *= .5
            else:
                return None
        return None
