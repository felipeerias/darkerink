# SPDX-License-Identifier: MPL-2.0
"""Steady continuous water supply over a fixed disk in the moving nozzle frame."""

import argparse
import json
from math import pi, sqrt

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.special import k0e

from .contact_hydraulics import ContactPotential
from reference.transport.planar_source import disk_coverage
from .print_mechanisms import CLOCK_LOSS, FROZEN_D
from .print_water import SHEET_MASS_UG_MM2
from .printed_line import CAPACITY_UG_MM2, DEPOSITION_WIDTH_MM


def _edges(length, spacing, growth, offset=0.):
    # Preserve small uniform cells across the entire disk, then grow the
    # width gradually. Keep the last two cells similar when closing the mesh.
    edges = [offset]
    step = spacing
    while edges[-1] + 1.5*step < length:
        edges.append(edges[-1]+step)
        if edges[-1] >= .3:
            step = min(step*(1.+growth), 1.)
    edges.append(length)
    return np.array(edges)


def _stiffness(centres):
    # Interior face flux for unit face length, with no diffusive flux at
    # the two ends. k+1/2 multiplies Phi(left)-Phi(right).
    face = 1./np.diff(centres)
    return sparse.diags((-face, np.r_[face, 0.] + np.r_[0., face], -face), (-1, 0, 1))


class SteadyPrint:
    """Finite volumes, sealed Darcy walls, dry advective inlet, open outlet.

    With x pointing downstream, v*dU/dx - laplacian(Phi) + k*min(U,1)
    balances the input rate per capacity and disk area. The upwind water
    flux and centred potential-gradient flux share each interior face. At
    the outlet the advective flux exports water still in the moving sheet.

    W = Phi(U) + c*U regularizes both the dry and nearly saturated ends
    of the implicit constitutive relation. The transformation changes no flux.
    """

    def __init__(self, magnitude, *, spacing=.025, growth=.1, phase=0., side=14., inlet=12., outlet=24.):
        if (not np.all(np.isfinite([spacing, growth, phase, side, inlet, outlet])) or
                not 0. < spacing <= .2 or not 0. <= growth <= .5 or not 0. <= phase < 1. or
                min(side, inlet, outlet) < .6):
            raise ValueError("Invalid near-source mesh, stretching, phase, or sheet size")
        self.spacing, self.growth, self.phase = spacing, growth, phase
        self.side, self.inlet, self.outlet = side, inlet, outlet
        left = -_edges(inlet, spacing, growth, offset=-phase*spacing)[::-1]
        right = _edges(outlet, spacing, growth, offset=phase*spacing)
        xe = np.r_[left[:-1], right]
        ye = _edges(side, spacing, growth)
        dx, self.dy = np.diff(xe), np.diff(ye)
        self.x = (xe[:-1]+xe[1:])/2.
        self.y = (ye[:-1]+ye[1:])/2.
        self.area = (dx[:, None]*self.dy).ravel()
        self.radius = DEPOSITION_WIDTH_MM/sqrt(pi)
        region, fraction = disk_coverage(xe, ye, 0., self.radius)
        self.disk = np.zeros((len(dx), len(self.y)))
        self.disk[region] = fraction
        self.disk = self.disk.ravel() * self.area
        self.disk /= pi*self.radius**2       # integrates to one half on this domain
        self.magnitude = magnitude
        hydraulic = ContactPotential(magnitude, full_saturation=True)
        self.scale = .01
        self.s = hydraulic.saturation
        self.phi = hydraulic.values
        self.w = self.phi + self.scale*self.s
        dw = np.diff(self.w)
        self.dudw = np.r_[np.diff(self.s)/dw, 1./(self.scale+FROZEN_D)]
        self.dpdw = np.r_[np.diff(self.phi)/dw, FROZEN_D/(self.scale+FROZEN_D)]
        self.speed = .05
        self.lap = (sparse.kron(_stiffness(self.x), sparse.diags(self.dy)) +
                    sparse.kron(sparse.diags(dx), _stiffness(self.y))).tocsc()
        upwind = sparse.diags((-np.ones(len(dx)-1), np.ones(len(dx))), (-1,0))
        self.advection = sparse.kron(upwind, sparse.diags(self.speed*self.dy)).tocsc()

    def _constitutive(self, w):
        excess = np.maximum(0., w-self.w[-1])
        u = np.interp(w, self.w, self.s) + self.dudw[-1]*excess
        phi = np.interp(w, self.w, self.phi) + self.dpdw[-1]*excess
        return u, phi

    def _initial_state(self, frequency):
        # Interpolate the potential of a converged coarser solution. This
        # prevents Newton from moving sharp wet fronts one fine cell at a time.
        if self.spacing < .025:
            coarse = SteadyPrint(self.magnitude, spacing=min(4.*self.spacing,.05),
                                 growth=self.growth, phase=self.phase, inlet=self.inlet,
                                 side=self.side, outlet=self.outlet)
            _, w = coarse.solve(frequency)
            field = w.reshape(len(coarse.x), len(coarse.y))
            along_y = np.array([np.interp(self.y, coarse.y, row) for row in field])
            return np.array([np.interp(self.x, coarse.x, col) for col in along_y.T]).T.ravel()
        # The translating linear point-source Green function provides a wet
        # wake for the initial Newton iterate. The effective diffusivity and
        # the near-origin cutoff are seed choices only.
        supply = .026*frequency/CAPACITY_UG_MM2
        trial_phi = min(supply/pi, self.phi[-1])
        effective = trial_phi/np.interp(trial_phi, self.phi, self.s)
        drift = self.speed/(2.*effective)
        decay = np.sqrt(drift**2 + CLOCK_LOSS/effective)
        x = self.x[:,None]
        r = np.maximum(.7*self.radius, np.hypot(x,self.y))
        phi = supply/(2.*pi)*k0e(decay*r)*np.exp(drift*x-decay*r)
        u = np.interp(phi, self.phi, self.s) + np.maximum(0.,phi-self.phi[-1])/FROZEN_D
        return (phi+self.scale*u).ravel()

    def solve(self, frequency):
        if not np.isfinite(frequency) or frequency <= 0.:
            raise ValueError("Frequency must be positive")
        q = .026*frequency
        rhs = self.disk*(q/CAPACITY_UG_MM2)
        w = self._initial_state(frequency)

        def residual(w):
            u, phi = self._constitutive(w)
            return (self.advection @ u + self.lap @ phi +
                    CLOCK_LOSS*self.area*np.minimum(1., u) - rhs)

        err = residual(w)
        for iteration in range(200):
            norm = np.max(np.abs(err)/self.area)
            if norm < 1.e-8:
                break
            j = np.clip(np.searchsorted(self.w, w, side="right")-1, 0, len(self.w)-1)
            deriv = self.dudw[j]
            jac = (self.advection.multiply(deriv) + self.lap.multiply(self.dpdw[j]) +
                   sparse.diags(CLOCK_LOSS*self.area*deriv*(w < self.w[-1])))
            update = spsolve(jac.tocsc(), -err)
            weight = 1.
            for _ in range(35):
                trial = np.maximum(0., w+weight*update)
                trial_err = residual(trial)
                if np.max(np.abs(trial_err)/self.area) < norm:
                    w, err = trial, trial_err
                    break
                weight *= .5
            else:
                raise ArithmeticError(f"Steady print line search stalled at {norm:g}")
        else:
            raise ArithmeticError(f"Steady print iteration limit, residual {norm:g}")

        u = self._constitutive(w)[0]
        s = np.minimum(u, 1.)
        field = s.reshape(len(self.x), -1)
        i = int(np.argmax(field[:,0]))
        factor = 2.*CAPACITY_UG_MM2
        evaporated = factor*CLOCK_LOSS*np.dot(self.area,s)
        discharged = factor*self.speed*np.dot(self.dy,u[-len(self.dy):])
        result = dict(magnitude=self.magnitude, near_spacing_mm=self.spacing, growth=self.growth, phase=self.phase,
                      inlet_mm=self.inlet, side_mm=self.side, outlet_mm=self.outlet, shape=list(field.shape),
                      frequency_hz=frequency, radius_mm=self.radius, rate_ug_s=q,
                      integrated_source_ug_s=2.*q*self.disk.sum(), peak_saturation=s.max(),
                      peak_excess_kg_kg=s.max()*CAPACITY_UG_MM2/SHEET_MASS_UG_MM2,
                      peak_downstream_mm=self.x[i], nozzle_saturation=np.interp(0., self.x, field[:,0]),
                      peak_total_water=u.max(),
                      pool_ug=factor*np.dot(self.area,u-s), evaporated_ug_s=evaporated,
                      outlet_ug_s=discharged, balance_ug_s=q-evaporated-discharged,
                      peak_inlet_saturation=field[0].max(), peak_side_saturation=field[:,-1].max(),
                      outlet_centre_saturation=field[-1,0], iterations=iteration, residual_per_s=norm)
        return result, w


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--law", choices=("text","table","matched","power"), default="table")
    parser.add_argument("--frequency", nargs="+", type=float, default=[30.,100.,300.,500.,1000.])
    parser.add_argument("--spacing", type=float, default=.025)
    parser.add_argument("--growth", type=float, default=.1)
    parser.add_argument("--phase", type=float, default=0.)
    parser.add_argument("--inlet", type=float, default=12.)
    parser.add_argument("--side", type=float, default=14.)
    parser.add_argument("--outlet", type=float, default=24.)
    args = parser.parse_args()
    solver = SteadyPrint(args.law, spacing=args.spacing, growth=args.growth, phase=args.phase,
                         inlet=args.inlet, side=args.side, outlet=args.outlet)
    results = []
    for frequency in sorted(args.frequency):
        row, _ = solver.solve(frequency)
        results.append(row)
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
