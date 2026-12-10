# SPDX-License-Identifier: MPL-2.0
"""Finite-volume water transport from a moving nozzle on a symmetric, sealed sheet."""

from math import ceil, isfinite

import numpy as np
from scipy.linalg.lapack import dpttrf, dpttrs

from .planar_source import CircularContact


def _swept_box_fractions(edges, start, end, width):
    """Cell dose fractions for a uniform box moving from start to end at constant speed."""
    # Deposited x is the sum of two uniforms, one for travel and one for the
    # nozzle footprint. The trapezoidal density has a piecewise quadratic CDF.
    travel = end - start
    z = edges - (start - .5*width)
    if travel == 0.:
        return np.diff(np.clip(z / width, 0., 1.))
    short, long = sorted((travel, width))
    span = travel + width
    folded = np.clip(np.minimum(z, span-z), 0., .5*span)
    ramp = np.minimum(folded, short)
    cdf_left = .5 * (ramp / short) * (ramp / long) + np.maximum(folded - short, 0.) / long
    return np.diff(np.where(z < .5*span, cdf_left, 1.-cdf_left))


class PlanarLine:
    """A continuous pure-water source moving along +x at y=0.

    Both in-plane directions transport the potential D*S**m + Ds*H.
    longitudinal_factor multiplies the whole x flux. Internal S=min(U,1)
    and surface H=max(U-1,0) partition total water above ambient U. The
    exposed-area sink k*S removes water, in sheet capacity units per second.
    An optional evaporation law supplies a local implicit removal at the same
    capacity instead. The square nozzle distributes the measured rate over
    an assumed longitudinal footprint equal to the transverse footprint. A
    fixed equal-area disk and a disk that expands to accept the delivered
    water up to source_target are also available.
    Sheet coordinates are fixed. Positive downstream distance in an
    observation points from the current nozzle toward the start of the line.
    Mass budgets include both sides of the symmetry plane.
    """

    def __init__(self, rate_ug_s, speed_mm_s, *, capacity_ug_mm2, diffusivity_mm2_s,
                 loss_per_s=0., evaporation=None, surface_diffusivity_mm2_s=0., power=2.,
                 longitudinal_factor=1., footprint_mm=.2, x_bounds_mm=(-12., 42.),
                 half_width_mm=8., dx_mm=.2, dy_mm=.1, source="square", source_target=.99):
        rates = (rate_ug_s, speed_mm_s, diffusivity_mm2_s, surface_diffusivity_mm2_s,
                 loss_per_s, longitudinal_factor)
        if not all(isfinite(value) and value >= 0. for value in rates):
            raise ValueError("Source and transport coefficients must be finite and nonnegative")
        sizes = (capacity_ug_mm2, footprint_mm, half_width_mm, dx_mm, dy_mm)
        if not all(isfinite(value) and value > 0. for value in sizes) or not isfinite(power) or power < 1.:
            raise ValueError("Expected positive finite capacity and lengths, and finite transport power >= 1")
        if source not in ("square", "fixed_disk", "adaptive_disk"):
            raise ValueError("Unrecognized moving source")
        if not 0 < source_target <= 1.:
            raise ValueError("The contact target must be a saturation in (0, 1]")
        self._disk = (None if source == "square" else
                      CircularContact(footprint_mm, source_target, source == "adaptive_disk"))
        self._source_extent = .5*footprint_mm if self._disk is None else self._disk.minimum_radius
        left, right = x_bounds_mm
        if not isfinite(left) or not isfinite(right) or not left <= -self._source_extent < self._source_extent <= right:
            raise ValueError("The x interval must contain the footprint of the nozzle starting at x=0")
        if half_width_mm < self._source_extent:
            raise ValueError("The nozzle must fit inside the sheet")
        if evaporation is not None and (loss_per_s or evaporation.capacity_ug_mm2 != capacity_ug_mm2):
            raise ValueError("The evaporation law must use the same sheet capacity and replaces linear loss")
        self.rate_ug_s = rate_ug_s
        self.speed_mm_s = speed_mm_s
        self.capacity_ug_mm2 = capacity_ug_mm2
        self.diffusivity_mm2_s = diffusivity_mm2_s
        self.surface_diffusivity_mm2_s = surface_diffusivity_mm2_s
        self.longitudinal_factor = longitudinal_factor
        self.loss_per_s = loss_per_s
        self.evaporation = evaporation
        self.power = power
        self.footprint_mm = footprint_mm
        # The requested cell widths are upper bounds. Both walls are cell faces.
        nx = max(2, ceil((right-left) / dx_mm))
        ny = max(2, ceil(half_width_mm / dy_mm))
        self.x_edges_mm = np.linspace(left, right, nx+1)
        self.y_edges_mm = np.linspace(0., half_width_mm, ny+1)
        self.dx_mm = (right-left) / nx
        self.dy_mm = half_width_mm / ny
        self.x_centres_mm = (self.x_edges_mm[:-1] + self.x_edges_mm[1:]) / 2.
        self.y_centres_mm = (self.y_edges_mm[:-1] + self.y_edges_mm[1:]) / 2.
        self._water = np.zeros((nx, ny))
        self._mass_per_cell = 2. * capacity_ug_mm2 * self.dx_mm * self.dy_mm
        self._y_dose = np.diff(np.clip(self.y_edges_mm / (.5*footprint_mm), 0., 1.))
        self._mobility_bound = max(power * diffusivity_mm2_s, surface_diffusivity_mm2_s)
        self._factors = {}
        self.time_s = 0.
        self.evaporated_water_ug = 0.

    @property
    def pore_saturation(self):
        return np.minimum(self._water, 1.)

    @property
    def surface_water(self):
        return np.maximum(self._water - 1., 0.)

    @property
    def pore_water_ug(self):
        return self._mass_per_cell * self.pore_saturation.sum()

    @property
    def surface_water_ug(self):
        return self._mass_per_cell * self.surface_water.sum()

    @property
    def total_water_ug(self):
        return self._mass_per_cell * self._water.sum()

    @property
    def supplied_water_ug(self):
        return self.rate_ug_s * self.time_s

    @property
    def water_balance_error_ug(self):
        return self.supplied_water_ug - self.total_water_ug - self.evaporated_water_ug

    @property
    def edge_saturation(self):
        """Maximum occupied internal fraction at either x wall or the outer y wall."""
        water = self._water
        return min(1., max(water[0].max(), water[-1].max(), water[:, -1].max()))

    @property
    def source_radius_mm(self):
        return self._disk.radius if self._disk is not None else None

    @property
    def max_source_radius_mm(self):
        return self._disk.max_radius if self._disk is not None else None

    @property
    def mean_source_radius_mm(self):
        """Radius averaged over delivered mass since the start of the print."""
        if self._disk is not None and self.supplied_water_ug:
            return self._disk.radius_mass_sum / self.supplied_water_ug
        return None

    @property
    def source_expanded_mass_fraction(self):
        if self._disk is not None and self.supplied_water_ug:
            return self._disk.expanded_mass / self.supplied_water_ug
        return 0.

    @property
    def source_boundary_excess_ug(self):
        return self._disk.boundary_excess if self._disk is not None else 0.

    def _deposit(self, start, end):
        if self._disk is not None:
            self._disk.deposit(self, start, end)
            return
        x = _swept_box_fractions(self.x_edges_mm, self.speed_mm_s*start, self.speed_mm_s*end, self.footprint_mm)
        dose = self.rate_ug_s * (end-start) / self._mass_per_cell
        self._water += dose * x[:, None] * self._y_dose

    def _diffuse(self, fields, coefficient):
        # Each column is a line on a uniform grid. I-dt*B*L is symmetric
        # positive definite, with no exterior faces. Its inverse is positive
        # and preserves each column's sum. Reuse its tridiagonal factor.
        n = len(fields)
        key = (n, coefficient)
        if key not in self._factors:
            diagonal = np.full(n, 1. + 2.*coefficient)
            diagonal[[0, -1]] = 1. + coefficient
            lower = np.full(n-1, -coefficient)
            d, e, info = dpttrf(diagonal, lower)
            if info:
                raise ArithmeticError(f"Could not factor diffusion operator (LAPACK {info})")
            if len(self._factors) >= 40:
                self._factors.clear()
            self._factors[key] = (d, e)
        d, e = self._factors[key]
        out, info = dpttrs(d, e, np.asfortranarray(fields), overwrite_b=True)
        if info:
            raise ArithmeticError(f"Could not apply diffusion operator (LAPACK {info})")
        return out

    def _transport(self, dt):
        bound = self._mobility_bound
        if not bound:
            return
        # For potential Phi, V=Phi/B and U-V are both nonnegative and
        # nondecreasing since B bounds dPhi/dU. Diffusing just V for one
        # step gives U_new = U + dt*(Lx+Ly)Phi(U) + O(dt**2). The product
        # of the directional implicit solves is first-order in time.
        s = self.pore_saturation
        mobile = self.diffusivity_mm2_s / bound * s**self.power
        mobile += (self.surface_diffusivity_mm2_s / bound) * self.surface_water
        self._diffuse_mobile(mobile, dt, bound)

    def _diffuse_mobile(self, mobile, dt, bound):
        """Diffuse Phi(U)/B in both directions and retain the immobile remainder."""
        self._water -= mobile
        if self.longitudinal_factor:
            mobile = self._diffuse(mobile, dt * bound * self.longitudinal_factor / self.dx_mm**2)
        mobile = self._diffuse(mobile.T, dt * bound / self.dy_mm**2).T
        self._water += mobile

    def _evaporate(self, dt):
        if self.evaporation is not None:
            removed = self.evaporation.implicit_removal(self._water, dt)
        elif self.loss_per_s:
            # A pool loses water at constant rate k until U reaches 1. After
            # that time the remaining internal water decays exponentially.
            exposure = self.loss_per_s * dt
            pool = self.surface_water
            removed = np.minimum(pool, exposure)
            removed += self.pore_saturation * -np.expm1(-np.maximum(0., exposure-pool))
        else:
            return
        self.evaporated_water_ug += self._mass_per_cell * removed.sum()
        self._water -= removed

    def advance_to(self, time_s, *, max_step_s):
        """Print through absolute time_s with source motion resolved in each step."""
        if not isfinite(time_s) or time_s < self.time_s or not isfinite(max_step_s) or max_step_s <= 0.:
            raise ValueError("Expected a finite future time and a positive finite step")
        if self.speed_mm_s*time_s + self._source_extent > self.x_edges_mm[-1]:
            raise ValueError("The moving nozzle would leave the simulated sheet")
        while self.time_s < time_s:
            end = min(self.time_s + max_step_s, time_s)
            if end <= self.time_s:
                raise ArithmeticError("Time step is below floating-point resolution")
            mid = self.time_s + .5*(end-self.time_s)
            self._deposit(self.time_s, mid)
            self._transport(end-self.time_s)
            self._evaporate(end-self.time_s)
            self._deposit(mid, end)
            self.time_s = end

    def _section(self, downstream_mm):
        x = self.speed_mm_s * self.time_s - downstream_mm
        if not isfinite(x) or not self.x_edges_mm[0] <= x <= self.x_edges_mm[-1]:
            raise ValueError("Requested section lies outside the sheet")
        xs = self.x_centres_mm
        i = np.clip(np.searchsorted(xs, x), 1, len(xs)-1)
        w = np.clip((x-xs[i-1]) / self.dx_mm, 0., 1.)
        return (1.-w) * np.minimum(self._water[i-1], 1.) + w * np.minimum(self._water[i], 1.)

    def centre_saturation(self, downstream_mm):
        return self._section(downstream_mm)[0]

    def pore_width_mm(self, downstream_mm, fraction_of_current_peak=.5):
        """Transverse full width of excess internal water at the requested section."""
        if not 0. < fraction_of_current_peak < 1.:
            raise ValueError("Fraction of the current peak must be in (0, 1)")
        profile = self._section(downstream_mm)
        level = fraction_of_current_peak * profile.max()
        wet = np.flatnonzero(profile > level)
        if not len(wet):
            return 0.
        i = wet[-1]
        if i == len(profile)-1:
            return 2. * self.y_edges_mm[-1]
        w = (profile[i]-level) / (profile[i]-profile[i+1])
        return 2. * (self.y_centres_mm[i] + w*self.dy_mm)

    def wet_interval_mm(self, threshold_saturation):
        """Outermost interpolated centreline crossings, in nozzle-frame downstream distance.

        The finite-volume cell averages can put a crossing in a cell
        straddling the edge of the physical wet support.
        """
        if not 0. < threshold_saturation <= 1.:
            raise ValueError("Expected a threshold in (0, 1]")
        profile = np.minimum(self._water[:, 0], 1.)
        wet = np.flatnonzero(profile >= threshold_saturation)
        if not len(wet):
            return None, None
        first, last = wet[0], wet[-1]
        lo, hi = self.x_edges_mm[0], self.x_edges_mm[-1]
        if first:
            w = (profile[first]-threshold_saturation) / (profile[first]-profile[first-1])
            lo = self.x_centres_mm[first] - w*self.dx_mm
        if last < len(profile)-1:
            w = (profile[last]-threshold_saturation) / (profile[last]-profile[last+1])
            hi = self.x_centres_mm[last] + w*self.dx_mm
        nozzle = self.speed_mm_s * self.time_s
        return nozzle-hi, nozzle-lo
