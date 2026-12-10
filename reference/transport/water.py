# SPDX-License-Identifier: MPL-2.0
"""One-dimensional, cell-centred water transport in a uniform paper strip."""

from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.linalg import solve_banded


@dataclass(frozen=True)
class Paper:
    diffusivity_mm2_s: float
    loss_per_s: float
    pore_fraction: float
    thickness_mm: float
    mobility_power: int = 2

    def __post_init__(self):
        for value in (self.diffusivity_mm2_s, self.loss_per_s, self.pore_fraction, self.thickness_mm):
            if not isfinite(value):
                raise ValueError("Material parameters must be finite")
        if self.diffusivity_mm2_s < 0 or self.loss_per_s < 0 or self.thickness_mm <= 0:
            raise ValueError("Diffusivity and loss must be nonnegative, thickness positive")
        if not 0 < self.pore_fraction <= 1:
            raise ValueError("Pore fraction must be in (0, 1]")
        if self.mobility_power not in (2, 4, 8):
            raise ValueError("Supported powers of the transport potential are 2, 4 and 8")


class WaterStrip:
    """A strip with a sealed far end and a fixed-saturation or sealed near end."""

    def __init__(self, paper, *, length_mm, width_mm, cells, initial_saturation=0.0,
                 potential=None, inlet_saturation=1.):
        """A custom dimensionless transport potential replaces S**mobility_power."""
        if not all(isfinite(v) and v > 0 for v in (length_mm, width_mm)):
            raise ValueError("Strip dimensions must be positive and finite")
        if isinstance(cells, bool) or not isinstance(cells, int) or cells < 2:
            raise ValueError("Expected at least two cells")
        if not 0 <= inlet_saturation <= 1:
            raise ValueError("Inlet saturation must be in [0, 1]")
        self.inlet_saturation = inlet_saturation
        self.paper = paper
        self._potential = potential
        self.length_mm = length_mm
        self.dx_mm = length_mm / cells
        self.centres_mm = (np.arange(cells) + .5) * self.dx_mm
        initial = np.broadcast_to(np.asarray(initial_saturation, dtype=float), (cells,))
        if not np.all((initial >= 0) & (initial <= 1)):
            raise ValueError("Initial saturation must be in [0, 1]")
        self._saturation = initial.copy()
        # Water density 1 mg/mm³. Capacity is the saturated pore water per cell.
        self._cell_capacity_mg = self.dx_mm * width_mm * paper.thickness_mm * paper.pore_fraction
        self.initial_mg = self.stored_mg
        self.time_s = 0.0
        self.supplied_mg = 0.0
        self.evaporated_mg = 0.0
        self._supplied_boundary = False

    @property
    def saturation(self):
        return self._saturation.copy()

    @property
    def stored_mg(self):
        return float(self._saturation.sum()) * self._cell_capacity_mg

    @property
    def balance_error_mg(self):
        return self.initial_mg + self.supplied_mg - self.evaporated_mg - self.stored_mg

    def front_mm(self, threshold):
        """Furthest crossing above threshold, interpolated between cell centres."""
        return self.front_in_profile(self._saturation, threshold, supplied=self._supplied_boundary)

    def front_in_profile(self, saturation, threshold, *, supplied):
        """Apply the front observation to a cell profile on this strip's grid."""
        if not 0 < threshold < 1:
            raise ValueError("Saturation threshold must be in (0, 1)")
        s = np.asarray(saturation)
        if s.shape != self.centres_mm.shape:
            raise ValueError("Profile and strip grid have different shapes")
        wet = np.flatnonzero(s >= threshold)
        if wet.size:
            i = wet[-1]
            if i == s.size - 1:
                return self.length_mm
            return float(self.centres_mm[i] + self.dx_mm * (s[i] - threshold) / (s[i] - s[i+1]))
        if supplied and self.paper.diffusivity_mm2_s > 0 and s[0] > 0 and self.inlet_saturation > threshold:
            return self.centres_mm[0] * (self.inlet_saturation - threshold) / (self.inlet_saturation - s[0])
        return 0.0

    def advance_to(self, time_s, *, max_step_s, supplied):
        """Advance to absolute time. Set supplied=False for the entire detached interval."""
        self._advance_to(time_s, max_step_s=max_step_s, supplied=supplied)

    def _advance_to(self, time_s, *, max_step_s, supplied, transport=None):
        if not isfinite(time_s) or time_s < self.time_s:
            raise ValueError("Expected a finite target at or after the current time")
        if not isfinite(max_step_s) or max_step_s <= 0:
            raise ValueError("Maximum step size must be positive and finite")
        if not isinstance(supplied, (bool, np.bool_)):
            raise ValueError("The supplied boundary flag must be boolean")
        step = max_step_s
        while self.time_s < time_s:
            end = min(self.time_s + step, time_s)
            dt = end - self.time_s
            if dt == 0:
                raise ArithmeticError("Time increment is below floating-point resolution")
            if self._try_step(dt, supplied, transport):
                self.time_s = end
                self._supplied_boundary = supplied
            else:
                step = .5 * dt

    def _try_step(self, dt, supplied, transport=None):
        old = self._saturation
        trial = old
        scale = self.paper.diffusivity_mm2_s * dt / self.dx_mm**2
        loss = self.paper.loss_per_s * dt
        bands = np.zeros((3, old.size))
        if self._potential is not None:
            trial = self._solve_potential(old, scale, loss, supplied)
            if trial is None:
                return False
        # Picard iteration to the fully implicit flux, proportional to the
        # difference in transport potential. Updating mobility within the step
        # lets a front travel through more than one initially dry cell.
        for _ in range(80):
            internal, inlet = self._face_mobilities(trial, scale, supplied)
            bands[0, 1:] = -internal
            bands[2, :-1] = -internal
            bands[1, :] = 1 + loss
            bands[1, 0] += inlet
            bands[1, :-1] += internal
            bands[1, 1:] += internal
            rhs = old.copy()
            rhs[0] += inlet * self.inlet_saturation
            new = solve_banded((1, 1), bands, rhs, check_finite=False)
            if np.max(np.abs(new - trial)) <= 1e-11:
                if transport is not None:
                    # Rightward water transfer in units of a cell's saturated
                    # pore volume. Use the mobilities from this accepted solve.
                    faces = np.empty(new.size + 1)
                    faces[0] = inlet * (self.inlet_saturation - new[0])
                    faces[1:-1] = internal * (new[:-1] - new[1:])
                    faces[-1] = 0.
                    transport(dt, new, faces)
                self.supplied_mg += self._cell_capacity_mg * inlet * (self.inlet_saturation - new[0])
                self.evaporated_mg += self._cell_capacity_mg * loss * float(new.sum())
                self._saturation = new
                return True
            trial = new
        return False

    def _solve_potential(self, old, scale, loss, supplied):
        # Measured pressure curves can have plateaus and sharp changes of
        # slope. Use damped Newton to approach the implicit solution before the
        # conservative face solve above records the actual transfers.
        wet = self._potential(self.inlet_saturation) if supplied else 0.

        def residual(s):
            potential = self._potential(s)
            increment = (1 + loss) * s - old
            flux = scale * np.diff(potential)
            increment[:-1] -= flux
            increment[1:] += flux
            if supplied:
                increment[0] -= 2 * scale * (wet - potential[0])
            return increment

        trial = old
        error = residual(trial)
        bands = np.zeros((3, old.size))
        for _ in range(60):
            if np.max(abs(error)) < 2e-12:
                return trial
            lo = np.maximum(0., trial - 1e-7)
            hi = np.minimum(1., trial + 1e-7)
            slope = scale * (self._potential(hi) - self._potential(lo)) / (hi - lo)
            if not np.all(np.isfinite(slope) & (slope >= 0)):
                raise ValueError("The transport potential must be finite and nondecreasing")
            bands[0, 1:] = -slope[1:]
            bands[2, :-1] = -slope[:-1]
            bands[1] = 1 + loss + 2 * slope
            bands[1, 0] += slope[0] if supplied else -slope[0]
            bands[1, -1] -= slope[-1]
            correction = solve_banded((1, 1), bands, -error, check_finite=False)
            if np.max(abs(correction)) < 2e-13:
                return trial
            previous_norm = np.linalg.norm(error)
            for _ in range(24):
                proposed = np.clip(trial + correction, 0., 1.)
                error = residual(proposed)
                if np.linalg.norm(error) < previous_norm:
                    trial = proposed
                    break
                correction *= .5
            else:
                return None
        return None

    def _face_mobilities(self, s, scale, supplied):
        if self._potential is not None:
            # Face 0 connects the reservoir to the first cell. At equal states
            # use a local secant to precondition the iteration. The converged
            # flux there vanishes because the saturation difference is zero.
            previous = np.r_[self.inlet_saturation, s[:-1]]
            close = abs(s - previous) < 1e-10
            lo = np.where(close, np.maximum(0., s - 1e-7), np.minimum(s, previous))
            hi = np.where(close, np.minimum(1., s + 1e-7), np.maximum(s, previous))
            mobility = scale * (self._potential(hi) - self._potential(lo)) / (hi - lo)
            if not np.all(np.isfinite(mobility) & (mobility >= 0)):
                raise ValueError("The transport potential must be finite and nondecreasing")
            return mobility[1:], 2 * mobility[0] if supplied else 0.

        # Repeated difference-of-squares factorisation gives the secant of
        # S**m even for equal neighbouring saturations, including two dry cells.
        internal = scale * (s[:-1] + s[1:])
        inlet = 2 * scale * (self.inlet_saturation + s[0]) if supplied else 0.
        if self.paper.mobility_power >= 4:
            power = s * s
            internal *= power[:-1] + power[1:]
            inlet *= self.inlet_saturation**2 + power[0]
            if self.paper.mobility_power == 8:
                power *= power
                internal *= power[:-1] + power[1:]
                inlet *= self.inlet_saturation**4 + power[0]
        return internal, inlet


class SaturatedFlowStrip(WaterStrip):
    """A fully saturated strip with a prescribed uniform pore-water velocity."""

    def __init__(self, paper, *, length_mm, width_mm, cells, velocity_mm_s):
        if not isfinite(velocity_mm_s) or velocity_mm_s < 0 or paper.loss_per_s != 0:
            raise ValueError("Saturated throughflow requires nonnegative finite velocity and zero water loss")
        super().__init__(paper, length_mm=length_mm, width_mm=width_mm, cells=cells, initial_saturation=1.)
        self.velocity_mm_s = velocity_mm_s
        self.discharged_mg = 0.

    @property
    def balance_error_mg(self):
        return self.initial_mg + (self.supplied_mg - self.discharged_mg) - self.stored_mg

    def _try_step(self, dt, supplied, transport=None):
        # Equal pore-volume transfers at every face preserve S=1 in each cell.
        transfer = self.velocity_mm_s * dt / self.dx_mm if supplied else 0.
        if transport is not None:
            transport(dt, self._saturation, np.full(self._saturation.size + 1, transfer))
        self.supplied_mg += self._cell_capacity_mg * transfer
        self.discharged_mg += self._cell_capacity_mg * transfer
        return True
