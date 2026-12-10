# SPDX-License-Identifier: MPL-2.0
"""Conservative, nonvolatile dissolved tracer on the one-dimensional water strip."""

from math import isfinite

import numpy as np
from scipy.linalg import solve_banded


def _wet_face(left, right):
    """Harmonic face saturation, including an exactly dry neighbour."""
    lo, hi = np.minimum(left, right), np.maximum(left, right)
    ratio = np.divide(lo, hi, out=np.zeros_like(hi), where=hi > 0.)
    return lo * (2. / (1. + ratio))


def _transport_inventory(old_inventory, capacity, forward, backward, *, inlet_mass=0.,
                         inlet_out=0., outlet_out=0.):
    """Conservative implicit donor-cell update in common liquid-volume units."""
    diagonal = capacity.copy()
    diagonal[:-1] += forward
    diagonal[1:] += backward
    diagonal[0] += inlet_out
    diagonal[-1] += outlet_out  # sealed end or imposed advective outflow
    rhs = old_inventory.copy()
    rhs[0] += inlet_mass
    # Solve for diagonal*C, scaling each column by its diagonal. This also
    # covers tiny water volumes near a wetting front. For a cell with no
    # capacity or outgoing flux the solved unknown is its dry residue.
    bands = np.zeros((3, capacity.size))
    bands[1] = 1.
    np.divide(-backward, diagonal[1:], out=bands[0, 1:], where=diagonal[1:] > 0)
    np.divide(-forward, diagonal[:-1], out=bands[2, :-1], where=diagonal[:-1] > 0)
    solved = solve_banded((1, 1), bands, rhs)
    fraction = np.divide(capacity, diagonal, out=np.ones_like(capacity), where=diagonal > 0)
    inventory = solved * fraction
    boundary = inlet_mass
    if inlet_out:
        boundary -= (inlet_out / diagonal[0]) * solved[0]
    outflow = (outlet_out / diagonal[-1]) * solved[-1] if outlet_out else 0.
    if not np.isfinite(inventory).all() or not isfinite(boundary) or not isfinite(outflow):
        raise ArithmeticError("Tracer step exceeds floating-point range")
    return inventory, boundary, outflow


class SoluteStrip:
    """Passive tracer with local equilibrium between water and a linear reservoir.

    Advance the coupled system through advance_to(). S is water saturation, K
    is retention_capacity, and cell dye inventory is V_pore * (S + K) * C.
    K is dimensionless. C is dye per microlitre of water, or a concentration
    relative to the source. Mass outputs use the corresponding C times µL.
    """

    def __init__(self, water, *, retention_capacity=0., diffusivity_mm2_s=0.,
                 initial_concentration=0.):
        for value in (retention_capacity, diffusivity_mm2_s):
            if not isfinite(value) or value < 0:
                raise ValueError("Retention capacity and diffusivity must be nonnegative and finite")
        saturation = water.saturation
        concentration = np.broadcast_to(np.asarray(initial_concentration, dtype=float), saturation.shape)
        if not np.all(np.isfinite(concentration) & (concentration >= 0)):
            raise ValueError("Initial concentration must be nonnegative and finite")
        self.water = water
        self.retention_capacity = retention_capacity
        self.diffusivity_mm2_s = diffusivity_mm2_s
        self._inventory = (saturation + retention_capacity) * concentration
        self._water_time = water.time_s
        # 1 mg water occupies 1 µL in WaterStrip's density convention.
        self._pore_volume_ul = water._cell_capacity_mg
        self.initial_mass = self.stored_mass
        self.supplied_mass = 0.
        self.discharged_mass = 0.

    @property
    def concentration(self):
        """Cell equilibrium concentration, reported as zero for cells with S+K=0."""
        capacity = self.water.saturation + self.retention_capacity
        return np.divide(self._inventory, capacity, out=np.zeros_like(capacity), where=capacity > 0)

    def _mobile_inventory(self):
        saturation = self.water.saturation
        capacity = saturation + self.retention_capacity
        fraction = np.divide(saturation, capacity, out=np.zeros_like(capacity), where=capacity > 0)
        return self._inventory * fraction

    @property
    def mobile_mass_by_cell(self):
        return self._pore_volume_ul * self._mobile_inventory()

    @property
    def mobile_mass(self):
        return float(self.mobile_mass_by_cell.sum())

    @property
    def retained_mass(self):
        if self.retention_capacity == 0:
            return 0.
        capacity = self.water.saturation + self.retention_capacity
        return self._pore_volume_ul * float(np.sum(self._inventory * (self.retention_capacity / capacity)))

    @property
    def dry_mass(self):
        """Unmobilised residue when a cell has neither water nor equilibrium capacity."""
        dry = self.water.saturation + self.retention_capacity == 0
        return self._pore_volume_ul * float(self._inventory[dry].sum())

    @property
    def stored_mass(self):
        return self._pore_volume_ul * float(self._inventory.sum())

    @property
    def balance_error(self):
        return self.initial_mass + self.supplied_mass - self.discharged_mass - self.stored_mass

    def section_concentrations(self, left_mm, right_mm):
        """Mobile dye divided by water in each section. An entirely dry section gives NaN."""
        left, right = np.broadcast_arrays(np.asarray(left_mm), np.asarray(right_mm))
        if not np.all((left >= 0) & (left < right) & (right <= self.water.length_mm)):
            raise ValueError("Each section must lie inside the strip and have positive length")
        edges = np.linspace(0, self.water.length_mm, self._inventory.size + 1)
        # Integrate locally to keep small inventories at the wetting front
        # resolvable even when dye upstream exceeds them by orders of magnitude.
        overlap = np.maximum(0., np.minimum(right[..., None], edges[1:]) -
                             np.maximum(left[..., None], edges[:-1]))
        water = overlap @ self.water.saturation
        dye = overlap @ self._mobile_inventory()
        return np.divide(dye, water, out=np.full_like(water, np.nan), where=water > 0)

    def advance_to(self, time_s, *, max_step_s, supplied, inlet_concentration=1.):
        """Advance water and dye together, with a constant reservoir C over the interval.

        The supplied reservoir has prescribed C for inflow and diffusion.
        Advective outflow carries the first cell's C. Detachment seals the inlet
        to both water and dye. Evaporation removes only water.
        """
        if self.water.time_s != self._water_time:
            raise ValueError("Advance the coupled water and dye through SoluteStrip.advance_to")
        if not isfinite(inlet_concentration) or inlet_concentration < 0:
            raise ValueError("Inlet concentration must be nonnegative and finite")

        def transport(dt, saturation, faces):
            self._transport(dt, saturation, faces, supplied, inlet_concentration)

        try:
            self.water._advance_to(time_s, max_step_s=max_step_s, supplied=supplied, transport=transport)
        finally:
            # A failed solve leaves both inventories at the last completed step.
            self._water_time = self.water.time_s

    def _transport(self, dt, saturation, faces, supplied, inlet_c):
        # Integrated flux across an internal face is forward*C_left -
        # backward*C_right. Diffusion acts through connected liquid.
        forward = np.maximum(faces[1:-1], 0.)
        backward = np.maximum(-faces[1:-1], 0.)
        inlet_in, inlet_out = max(faces[0], 0.), max(-faces[0], 0.)
        if self.diffusivity_mm2_s:
            scale = self.diffusivity_mm2_s * dt / self.water.dx_mm**2
            diffusion = scale * _wet_face(saturation[:-1], saturation[1:])
            forward += diffusion
            backward += diffusion
            if supplied:
                inlet_diffusion = 2 * scale * _wet_face(self.water.inlet_saturation, saturation[0])
                inlet_in += inlet_diffusion
                inlet_out += inlet_diffusion

        capacity = saturation + self.retention_capacity
        inventory, boundary, outflow = _transport_inventory(
            self._inventory, capacity, forward, backward, inlet_mass=inlet_in * inlet_c,
            inlet_out=inlet_out, outlet_out=faces[-1])
        self.supplied_mass += self._pore_volume_ul * boundary
        self.discharged_mass += self._pore_volume_ul * outflow
        self._inventory = inventory
