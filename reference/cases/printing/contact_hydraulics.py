# SPDX-License-Identifier: MPL-2.0
"""Inverse supply to a .25 mm moving contact under Murali's in-plane hydraulic law."""

import argparse
import json

import numpy as np

from .contact_supply import PrescribedContact
from reference.transport.hydraulics import VanGenuchtenMualem
from .print_mechanisms import CLOCK_LOSS, FROZEN_D


TARGET = .99
# Ch. 3 Sec. 3.4.1 Eqs. 3.1–3.9 and Ch. 3 Table 3.2, m²/s to mm²/s.
# The capacity measured in Ch. 3 is 94 g/m² of added water.
TEXT_PREFACTOR = 1e6 * 1000. * .0001 * 1.e-13 * 2000. / (.001 * .094)
TABLE_PREFACTOR = TEXT_PREFACTOR * 12. * (.001/.00089)


class ContactPotential:
    """Piecewise linear Kirchhoff potential for n=4 and connectivity=0.3.

    The inverse contact is bounded by TARGET. Finite-dose prints may reach
    full internal capacity, so full_saturation adds knots from TARGET to 1.
    The last interior secant continues beyond the last tabulated saturation.
    """

    def __init__(self, magnitude, *, ambient=0., nodes=2049, full_saturation=False):
        if magnitude not in ("power", "matched", "text", "table"):
            raise ValueError("Unknown hydraulic magnitude")
        if not 0 <= ambient < 1 or isinstance(nodes, bool) or not isinstance(nodes, int) or nodes < 3:
            raise ValueError("Expected ambient fraction in [0,1) and at least three nodes")
        self.saturation = np.linspace(0., TARGET, nodes)
        if full_saturation:
            # The suction approaches zero as (1-S)^(1/4). Equal increments
            # in that variable resolve the finite potential at saturation.
            tail = 1. - (1.-TARGET)*np.linspace(1., 0., 65)[1:]**4
            self.saturation = np.r_[self.saturation, tail]
        # ambient is the equilibrium share of the full absolute water capacity.
        # S is the fraction filled between ambient and full. Prefactor retains
        # the measured *available* capacity in the mass balance.
        absolute = ambient + (1.-ambient)*self.saturation
        if magnitude == "power":
            dimensionless = self.saturation**8
        else:
            shape = VanGenuchtenMualem(n=4., connectivity=.3)
            dimensionless = shape(absolute)-shape(ambient)
        if magnitude == "power":
            self.prefactor = FROZEN_D
        elif magnitude == "matched":
            self.prefactor = FROZEN_D*TARGET**8/dimensionless[nodes-1]
        elif magnitude == "text":
            self.prefactor = TEXT_PREFACTOR
        else:
            self.prefactor = TABLE_PREFACTOR
        self.values = dimensionless*self.prefactor
        slopes = np.diff(self.values)/np.diff(self.saturation)
        if slopes.min() < 0:
            raise ArithmeticError("Water potential must increase with saturation")
        self.bound = slopes.max()
        self.tangent = slopes[-1]

    def __call__(self, saturation):
        return (np.interp(saturation, self.saturation, self.values) +
                self.tangent*np.maximum(0., saturation-self.saturation[-1]))


class HydraulicContact(PrescribedContact):
    def __init__(self, potential, **kwargs):
        super().__init__(.25, .05, target=TARGET, **kwargs)
        self.potential = potential

    def _transport(self, dt):
        # Both Phi(U)/B and U-Phi(U)/B are nonnegative and nondecreasing;
        # the inherited positive unit-sum solves then preserve the maximum,
        # the minimum and the water budget. The disk never exceeds TARGET.
        bound = self.potential.bound
        mobile = self.potential(self._water)/bound
        self._diffuse_mobile(mobile, dt, bound)


def measure(magnitude, spacing, step, *, ambient=0., margin=6., end=128.):
    if not np.isfinite(end) or end <= 0. or not np.isfinite(margin) or margin <= .25:
        raise ValueError("A positive finite duration and margin larger than the source radius are required")
    law = ContactPotential(magnitude, ambient=ambient)
    line = HydraulicContact(law, dx_mm=spacing, dy_mm=spacing, x_bounds_mm=(-margin,.05*end+margin),
                            half_width_mm=margin)
    windows = []
    for t in np.linspace(end/4, end, 4):
        initial, start = line.resupplied_water_ug, line.time_s
        line.advance_to(t, max_step_s=step)
        windows.append(dict(start_s=start, end_s=t, rate_ug_s=(line.resupplied_water_ug-initial)/(t-start)))
    return dict(magnitude=magnitude, target=TARGET, ambient_fraction=ambient, prefactor_mm2_s=law.prefactor,
                target_potential_mm2_s=law.values[-1], slope_bound_mm2_s=law.bound,
                dx_mm=line.dx_mm, dy_mm=line.dy_mm, step_s=step, margin_mm=margin,
                windows=windows, balance_ug=line.water_balance_error_ug, edge_saturation=line.edge_saturation,
                surface_water_ug=line.surface_water_ug, peak_saturation=line.pore_saturation.max())


def steady_supply(magnitude, spacing, *, ambient=0., margin=6., length=18., phase=0.):
    """Steady conservative stencil in the nozzle frame, with downstream x positive."""
    from scipy import sparse
    from scipy.sparse.linalg import spsolve
    from scipy.special import k0e

    if not np.isfinite(spacing) or spacing <= 0 or not np.isfinite(margin) or not np.isfinite(length):
        raise ValueError("Expected positive finite spacing and finite domain lengths")
    if min(margin, length) < .25 + spacing or not 0 <= phase < 1.:
        raise ValueError("The contact must fit inside the sheet with a valid grid phase")
    law = ContactPotential(magnitude, ambient=ambient)
    v, radius, loss, capacity = .05, .25, CLOCK_LOSS, 94.
    # Origin on a face at phase=0. Move the grid half a cell to test disk sampling.
    nx, ny = int(np.ceil((length+margin)/spacing)), int(np.ceil(margin/spacing))
    x = -margin + spacing*(np.arange(nx)+.5+phase)
    y = spacing*(np.arange(ny)+.5)
    disk = ((x[:, None]**2 + y**2) <= radius**2).ravel()
    if not disk.any():
        raise ValueError("No cells in the contact")

    def sealed_laplace(n):
        diagonal = np.full(n, 2.)
        diagonal[[0, -1]] = 1.
        return sparse.diags((-np.ones(n-1), diagonal, -np.ones(n-1)), (-1,0,1), format="csr")

    # L = negative Laplacian, no exterior Darcy flux. Advection supplies dry
    # inflow at xmin and leaves the sheet at xmax. Its one-sided stencil is
    # conservative and monotone. The y=0 face is the symmetry boundary.
    L = sparse.kronsum(sealed_laplace(ny), sealed_laplace(nx), format="csr") / spacing**2
    n = nx*ny
    A = sparse.diags((np.full(n-ny, -v/spacing), np.full(n, v/spacing+loss)), (-ny,0), format="csr")
    free = ~disk
    lap, adv = L[free][:, free], A[free][:, free]
    s = np.zeros(n)
    s[disk] = TARGET
    b = (A @ s + L @ law(s))[free]
    slopes = np.diff(law.values)/np.diff(law.saturation)
    ds = law.saturation[1]
    # Seed the nonlinear solve with a translating 2D linear point-source
    # Green function. Its effective diffusivity is the endpoint secant.
    # This prevents Newton iterates expanding the wet region one cell at a
    # time when the published permeability is large.
    effective = law.values[-1]/TARGET
    drift = v/(2*effective)
    inverse_length = np.sqrt(drift**2 + loss/effective)
    r = np.maximum(radius, np.hypot(x[:, None], y))
    seed = (TARGET*k0e(inverse_length*r)/k0e(inverse_length*radius) *
            np.exp(drift*x[:, None] - inverse_length*(r-radius)))
    values = np.minimum(TARGET, seed.ravel()[free])

    def residual(u):
        return adv @ u + lap @ law(u) + b

    error = residual(values)
    for iteration in range(180):
        norm = np.abs(error).max()
        if norm < 1e-10:
            break
        i = np.clip((values/ds).astype(int), 0, len(slopes)-1)
        jacobian = adv + lap.multiply(slopes[i])
        update = spsolve(jacobian.tocsc(), -error)
        weight = 1.
        for _ in range(28):
            trial = np.clip(values+weight*update, 0., TARGET)
            new_error = residual(trial)
            if np.abs(new_error).max() < norm:
                values, error = trial, new_error
                break
            weight *= .5
        else:
            raise ArithmeticError(f"Steady residual stalled at {norm:g}")
    else:
        raise ArithmeticError(f"Steady solver failed to converge, residual {norm:g}")
    s[free] = values
    area_capacity = 2*spacing**2*capacity
    darcy = area_capacity*(L @ law(s))[disk].sum()
    swept_and_dried = area_capacity*(A @ s)[disk].sum()
    disk_evap = area_capacity*loss*s[disk].sum()
    supplied = darcy + swept_and_dried
    evaporated = area_capacity*loss*s.sum()
    outlet = 2*capacity*v*spacing*s[-ny:].sum()
    return dict(magnitude=magnitude, prefactor_mm2_s=law.prefactor, dx_mm=spacing, phase=phase, margin_mm=margin,
                downstream_length_mm=length, ambient_fraction=ambient, rate_ug_s=supplied,
                contact_darcy_ug_s=darcy, contact_advection_ug_s=swept_and_dried-disk_evap,
                contact_evaporation_ug_s=disk_evap,
                evaporated_ug_s=evaporated, outlet_ug_s=outlet, balance_ug_s=supplied-outlet-evaporated,
                peak_side_saturation=s.reshape(nx, ny)[:, -1].max(), peak_inlet_saturation=s[:ny].max(),
                center_outlet_saturation=s[-ny], target_potential_mm2_s=law.values[-1], iterations=iteration)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--law", choices=("power", "matched", "text", "table"), default="matched")
    parser.add_argument("--step", type=float, default=.03125)
    parser.add_argument("--spacing", type=float, default=.05)
    parser.add_argument("--ambient", type=float, default=0.)
    parser.add_argument("--margin", type=float, default=6.)
    parser.add_argument("--end", type=float, default=128.)
    parser.add_argument("--steady", action="store_true", help="solve the stationary moving-frame balance")
    parser.add_argument("--length", type=float, default=18.)
    parser.add_argument("--phase", type=float, choices=(0., .5), default=0.)
    args = parser.parse_args()
    if args.steady:
        result = steady_supply(args.law, args.spacing, ambient=args.ambient, margin=args.margin,
                               length=args.length, phase=args.phase)
    else:
        result = measure(args.law, args.spacing, args.step, ambient=args.ambient, margin=args.margin, end=args.end)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
