# SPDX-License-Identifier: MPL-2.0
"""Conservative in-plane transport for a moving water source with tabulated hydraulics."""

import numpy as np
from scipy.linalg.lapack import dptsv

from .planar_line import PlanarLine


def implicit_face_flux(values, conductance):
    """Backward-Euler transfers on independent sealed rows, positive toward higher indices."""
    # The backward-Euler cell system's condition number can be large
    # when almost-saturated neighbours have enormous tangent mobility.
    # Eliminate the new cell values in favour of their face transfers:
    # f_i=c_i*(u'_i-u'_{i+1}), u'_i=u_i+f_{i-1}-f_i. For f_i=sqrt(c_i)*g_i
    # the system for g is symmetric positive definite, with zero RHS in
    # a uniform field. The zero off-diagonal between rows seals each end.
    diag = 1.+2.*conductance
    difference = values[:, :-1]-values[:, 1:]
    if conductance.shape[1] == 1:
        flux = conductance*difference/diag
    else:
        root = np.sqrt(conductance)
        off = np.zeros_like(root)
        off[:, :-1] = -root[:, :-1]*root[:, 1:]
        rhs = (root*difference).reshape(-1, 1)
        _, _, solution, info = dptsv(diag.ravel(), off.ravel()[:-1], rhs,
                                     overwrite_d=True, overwrite_e=True, overwrite_b=True)
        if info:
            raise ArithmeticError(f"Hydraulic line solve failed (LAPACK {info})")
        flux = root*solution.reshape(root.shape)
    return flux


class HydraulicLine(PlanarLine):
    """A moving print with an absolute in-sheet Kirchhoff potential in mm²/s.

    For total water U (units of added-water capacity), the continuous potential
    is hydraulic(min(U,1)) + Ds*max(U-1,0). The hydraulic argument carries
    its own dimensional scale. PlanarLine's diffusivity and power parameters
    are superseded for the in-sheet compartment; surface mobility, water
    inventories, source geometry, drying, and observations use its usual API.
    """

    def __init__(self, *args, hydraulic, **kwargs):
        kwargs.setdefault("diffusivity_mm2_s", hydraulic.prefactor)
        super().__init__(*args, **kwargs)
        self.hydraulic = hydraulic
        self._slopes = np.diff(hydraulic.values)/np.diff(hydraulic.saturation)

    def _potential(self, water):
        return (self.hydraulic(np.minimum(water, 1.)) +
                self.surface_diffusivity_mm2_s*np.maximum(water-1., 0.))

    def _face_conductance(self, water):
        potential = self._potential(water)
        jump = np.diff(water, axis=1)
        different = np.abs(jump) > 1.e-10*np.maximum(1., np.maximum(water[:, :-1], water[:, 1:]))
        # The potential difference includes both compartments when a face
        # straddles U=1. For near-equal states compute the secant using its
        # local linear segments; this avoids subtracting two large potentials.
        faces = np.empty_like(jump)
        np.divide(np.diff(potential, axis=1), jump, where=different, out=faces)
        near = ~different
        if near.any():
            lo = np.minimum(water[:, :-1][near], water[:, 1:][near])
            hi = lo + np.abs(jump[near])
            indices = np.clip(np.searchsorted(self.hydraulic.saturation, lo, side="right")-1,
                              0, len(self._slopes)-1)
            slope = np.where(lo >= 1., self.surface_diffusivity_mm2_s, self._slopes[indices])
            # A short interval may straddle a knot, including the change to
            # surface mobility. Integrate piecewise from that knot so numerical
            # cancellation cannot change the sign of the conductance.
            upper = np.where(indices < len(self._slopes)-1,
                             self.hydraulic.saturation[indices+1], 1.)
            crossing = (lo < upper) & (hi > upper)
            if crossing.any():
                knot = upper[crossing]
                next_slope = np.where(knot == 1., self.surface_diffusivity_mm2_s,
                                      self._slopes[np.minimum(indices[crossing]+1, len(self._slopes)-1)])
                slope[crossing] += ((hi[crossing]-knot)/(hi[crossing]-lo[crossing]) *
                                    (next_slope-slope[crossing]))
            faces[near] = slope
        return faces

    def _sweep(self, field, coefficient):
        # Each row is a separate sealed 1D problem. Entirely dry rows remain
        # dry during this direction's solve, even if an adjacent row is wet.
        wet = np.flatnonzero(np.any(field, axis=1))
        if not len(wet):
            return
        active = field[wet[0]:wet[-1]+1]
        # In the first table interval the law is exactly linear. Fill its
        # coefficients directly outside the wet region, retaining even the
        # smallest dry-tail inventories and all links across this rectangle.
        varying = active >= self.hydraulic.saturation[1]
        rows = np.flatnonzero(np.any(varying, axis=1))
        if not len(rows):
            if self._slopes[0] > 0.:
                active[:] = self._diffuse(active.T, coefficient*self._slopes[0]).T
            return
        cols = np.flatnonzero(np.any(varying, axis=0))
        i, j = rows[0], rows[-1]+1
        left, right = max(0, cols[0]-1), min(active.shape[1], cols[-1]+2)
        conductance = np.full((active.shape[0], active.shape[1]-1), coefficient*self._slopes[0])
        conductance[i:j, left:right-1] = coefficient*self._face_conductance(active[i:j, left:right])

        flux = implicit_face_flux(active, conductance)
        # The same face transfer debits one cell and credits its neighbour.
        active[:, 0] -= flux[:, 0]
        active[:, -1] += flux[:, -1]
        active[:, 1:-1] += flux[:, :-1]-flux[:, 1:]

    def _transport(self, dt):
        # Freeze the face secants at the start of each directional solve.
        # Each matrix is symmetric, has unit row sums, and is a strictly
        # diagonally dominant M-matrix. Its inverse therefore preserves the
        # integrated mass, positivity, and the bounds of the old field. The
        # composition is first-order accurate in time.
        if self.longitudinal_factor:
            self._sweep(self._water.T, dt*self.longitudinal_factor/self.dx_mm**2)
        self._sweep(self._water, dt/self.dy_mm**2)
