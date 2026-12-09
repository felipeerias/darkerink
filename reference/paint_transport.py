# SPDX-License-Identifier: MPL-2.0
"""Depth-integrated, two-water-layer transport for a finite painting on paper."""
from dataclasses import dataclass
from math import isfinite

import numpy as np
from scipy.linalg import solve_banded

from .hydraulic_line import implicit_face_flux
from .paper_ink import advect_with_water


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


def _load(value, shape):
    """Copy inputs before any state mutation, including caller views of state."""
    a = np.broadcast_to(np.array(value, dtype=float), shape)
    if np.any(~np.isfinite(a)) or np.any(a < 0.):
        raise ValueError("Expected a finite nonnegative areal load")
    return a


def _fraction(numerator, denominator):
    return np.divide(numerator, denominator, out=np.zeros_like(denominator), where=denominator > 0.)


def _threshold_crossing(start, end, switching):
    """Fraction of a correction at which the clearance first changes sign."""
    return np.divide(start, start-end, out=np.full_like(start, 2.), where=switching & (start != end))


def _limit_relief_outflow(water, flux):
    """Make round-off corrections to infeasible transfers before moving any tracer."""
    rows = np.arange(len(water))
    current = flux
    while True:
        positive, negative = np.maximum(current, 0.), np.maximum(-current, 0.)
        available = water.copy()
        available[:, 1:] += positive
        available[:, :-1] += negative
        outgoing = np.zeros_like(water)
        outgoing[:, :-1] += positive
        outgoing[:, 1:] += negative
        overdrawn = outgoing > available
        affected = np.flatnonzero(np.any(overdrawn, axis=1))
        if not len(affected):
            return flux
        # Even an absolute error of one ulp of the neighbouring pool may
        # exceed the whole film of a nearly dry donor. Reduce its outgoing
        # transfers together. Only downstream donors can need a further
        # correction; directed transfers in each sealed row have no cycles.
        rows = rows[affected]
        water = water[affected]
        current = current[affected]
        overdrawn = overdrawn[affected]
        factor = np.divide(available[affected], outgoing[affected], out=np.ones_like(water), where=overdrawn)
        factor[overdrawn] *= 1.-4.*np.finfo(float).eps
        current *= np.where(current > 0., factor[:, :-1], factor[:, 1:])
        flux[rows] = current


def _relief_flux(water, rises, scale, capacity, allowed):
    """Implicit face transfers between columns of a stepped, impermeable bed.

    Each cell presents only the film above the higher of the two bed elevations
    to its neighbour. The mobility is frozen at the start of this sweep while
    the accessible depths and wet/dry boundary are solved at its end.
    """
    old_left, old_right = water[:, :-1], water[:, 1:]
    sill_left, sill_right = rises
    above_left = old_left-sill_left
    above_right = old_right-sill_right
    depth_sum = np.maximum(above_left, 0.)+np.maximum(above_right, 0.)
    conductance = scale*(depth_sum/(2.*capacity+depth_sum))*allowed
    root = np.sqrt(conductance)
    coupling = root[:, :-1]*root[:, 1:]
    # For fixed active sides the backward-Euler face equations are
    # tridiagonal. Using fluxes as unknowns cancels a level free surface
    # directly on the right hand side and seals the ends of each row.
    left_active = (above_left > 0.) | (sill_left == 0.)
    right_active = (above_right > 0.) | (sill_right == 0.)
    bands = np.zeros((3, *conductance.shape))
    tolerance = 64.*np.finfo(float).eps*np.maximum(1., water.max(axis=1, keepdims=True))
    # Fast full Newton steps handle most sweeps. A full step can switch
    # several competing spill thresholds on a sharply stepped bed. If it
    # cycles, trace the piecewise linear residual from zero flux, limiting
    # each correction to the first threshold crossing on that row.
    for attempt in range(12 + 8*water.shape[1]):
        if attempt == 4:
            current_left, current_right = above_left, above_right
            left_active = (above_left > 0.) | (sill_left == 0.)
            right_active = (above_right > 0.) | (sill_right == 0.)
        # Solve for flux / sqrt(conductance). This decouples a closed face
        # exactly on *both* sides of the matrix and scales round-off at a
        # nearly dry face with its own conductance, including under pivoting.
        bands[1] = 1.+conductance*left_active+conductance*right_active
        bands[0, :, 1:] = -coupling*right_active[:, :-1]
        bands[2, :, :-1] = -coupling*left_active[:, 1:]
        rhs = root*(above_left*left_active-above_right*right_active)
        solution = solve_banded((1, 1), bands.reshape(3, -1), rhs.ravel(), check_finite=False)
        flux = root*solution.reshape(conductance.shape)
        updated = water.copy()
        updated[:, :-1] -= flux
        updated[:, 1:] += flux
        next_left, next_right = updated[:, :-1]-sill_left, updated[:, 1:]-sill_right
        switch_left = (conductance > 0.) & (sill_left > 0.) & ((next_left > 0.) != left_active)
        switch_right = (conductance > 0.) & (sill_right > 0.) & ((next_right > 0.) != right_active)
        if not (np.any(switch_left & (np.abs(next_left) > tolerance)) or
                np.any(switch_right & (np.abs(next_right) > tolerance))):
            return _limit_relief_outflow(water, flux)
        if attempt < 4:
            left_active ^= switch_left
            right_active ^= switch_right
            continue
        l_cross = _threshold_crossing(current_left, next_left, switch_left)
        r_cross = _threshold_crossing(current_right, next_right, switch_right)
        fraction = np.clip(np.minimum(l_cross.min(axis=1, keepdims=True),
                                      r_cross.min(axis=1, keepdims=True)), 0., 1.)
        current_left = current_left + fraction*(next_left-current_left)
        current_right = current_right + fraction*(next_right-current_right)
        left_active ^= l_cross <= fraction + 8.*np.finfo(float).eps
        right_active ^= r_cross <= fraction + 8.*np.finfo(float).eps
    # The caller can retry a shorter interval without mutating the inventories.
    return None


def _advect_relief(water, pigments, rises, scale, capacity, allowed):
    flux = _relief_flux(water, rises, scale, capacity, allowed)
    if flux is None:
        # A short interval crosses fewer wet/dry thresholds. Advect the
        # pigments with each accepted water transfer, including a reversal.
        _advect_relief(water, pigments, rises, scale/2., capacity, allowed)
        _advect_relief(water, pigments, rises, scale/2., capacity, allowed)
    else:
        advect_with_water(water, pigments, flux)


def _infiltration(surface, vacant, rate_dt_over_capacity):
    # For dH/dt = dV/dt = -k H V/C, the difference H-V remains constant.
    # This form also gives the exact rational solution at H=V.
    difference = np.abs(surface-vacant)
    factor = np.full_like(surface, rate_dt_over_capacity)
    np.divide(-np.expm1(-rate_dt_over_capacity*difference), difference, out=factor, where=difference > 0.)
    small, large = np.minimum(surface, vacant), np.maximum(surface, vacant)
    return np.minimum(small, small * (large*factor/(1.+small*factor)))


def _disperse(mobile, water, coefficient):
    """Implicit diffusion of concentration with harmonic liquid loading on wet faces."""
    left, right = water[:, :-1], water[:, 1:]
    total = left+right
    wet = (left > 0.) & (right > 0.)
    from_left = np.divide(2.*coefficient*right, total, out=np.zeros_like(left), where=wet)
    from_right = np.divide(2.*coefficient*left, total, out=np.zeros_like(left), where=wet)
    bands = np.zeros((3, *water.shape))
    bands[1] = 1.
    bands[1, :, :-1] += from_left
    bands[1, :, 1:] += from_right
    bands[0, :, 1:] = -from_right
    bands[2, :, :-1] = -from_left
    result = solve_banded((1, 1), bands.reshape(3, -1), mobile.ravel(), check_finite=False)
    mobile[:] = result.reshape(water.shape)


class PaintSheet:
    """A sealed square-cell mesh. All water and pigment fields are in µg/mm².

    Array indices are (y, x), with a leading species axis on pigment fields.
    The grain is aligned with x. surface_mask can confine the film to a
    prescribed pinned footprint; pore water may imbibe beyond that footprint.
    Fixed signed elevations are in µm above an arbitrary common datum.
    """
    def __init__(self, shape, *, spacing_mm, paper=Paper(), colourants=(Colourant(),),
                 mobility=1., surface_mask=None, evaporation_factor=1., elevation_um=0.):
        if len(shape) != 2 or any(not isinstance(n, (int, np.integer)) or n < 2 for n in shape):
            raise ValueError("The sheet requires at least two cells in each direction")
        if not isfinite(spacing_mm) or spacing_mm <= 0.:
            raise ValueError("Spacing must be finite and positive")
        self.colourants = tuple(colourants)
        if not isinstance(paper, Paper) or not self.colourants or not all(isinstance(c, Colourant) for c in self.colourants):
            raise ValueError("A sheet requires a paper and at least one colourant")
        self.paper = paper
        self.spacing_mm = spacing_mm
        self.shape = tuple(shape)
        if np.iscomplexobj(elevation_um):
            raise ValueError("Bed elevations must be real")
        elevation = np.array(elevation_um, dtype=float)
        if elevation.shape not in ((), self.shape) or not np.all(np.isfinite(elevation)):
            raise ValueError("Bed elevation must be a finite scalar or a sheet-sized array in µm")
        elevation.setflags(write=False)
        self._elevation_um = np.broadcast_to(elevation, self.shape)
        # At water density 1 mg/mm³ a 1 µm film weighs 1 µg/mm².
        # Cache both sides' rise to each connecting sill on the static bed.
        self._sill_rises = []
        if np.any(self.elevation_um != self.elevation_um[0, 0]):
            for bed in (self.elevation_um, self.elevation_um.T):
                difference = bed[:, 1:]-bed[:, :-1]
                self._sill_rises.append((np.maximum(difference, 0.), np.maximum(-difference, 0.)))
        self.surface_water = np.zeros(shape)
        self.pore_water = np.zeros(shape)
        species_shape = (len(self.colourants), *shape)
        self.surface_pigment = np.zeros(species_shape)
        self.pore_pigment = np.zeros(species_shape)
        self.deposited = np.zeros(species_shape)
        # Subset of deposited whose most recent binding was from pore water.
        self.pore_deposit = np.zeros(species_shape)
        self.deposit_survival = np.ones(species_shape)
        self.wet_before_evaporation = np.zeros(shape, dtype=bool)
        self._passage = np.array([c.passage for c in self.colourants])[:, None, None]
        self._capture = np.array([c.capture_per_s for c in self.colourants])[:, None, None]
        self._release = np.array([c.release_per_s for c in self.colourants])[:, None, None]
        self._releasing = bool(np.any(self._release))
        self._evaporation = _load(evaporation_factor, shape) * paper.evaporation_ug_mm2_s
        self._surface_mask = np.ones(shape, dtype=bool) if surface_mask is None else np.broadcast_to(
            np.array(surface_mask, dtype=bool), shape)
        factors = _load(mobility, shape)
        self._paper_faces = []
        for axis, m in enumerate((factors, factors.T)):
            left, right = m[:, :-1], m[:, 1:]
            harmonic = _fraction(2.*left*right, left+right)
            self._paper_faces.append(harmonic if axis == 0 else harmonic*paper.crossgrain_ratio)
        self._surface_faces = [m[:, :-1] & m[:, 1:] for m in (self._surface_mask, self._surface_mask.T)]
        self.supplied_water_ug = self.evaporated_water_ug = self.time_s = 0.
        self.supplied_pigment_ug = np.zeros(len(self.colourants))
        self.lifted_water_ug = 0.
        self.lifted_pigment_ug = np.zeros(len(self.colourants))
        self._reverse = False

    @property
    def elevation_um(self):
        """Static bed heights in micrometres, sampled at cell centres."""
        return self._elevation_um

    def add(self, *, water=0., pigment=0., layer="surface"):
        """Supply an areal dose to a compartment. A (species,) vector is uniform in space."""
        w = _load(water, self.shape)
        pigment = np.asarray(pigment)
        if pigment.shape == (len(self.colourants),):
            pigment = pigment[:, None, None]
        mass = _load(pigment, self.deposited.shape)
        if layer == "deposit":
            if np.any(w):
                raise ValueError("Dry deposit takes only pigment")
            self.deposited += mass
        else:
            if layer == "surface":
                carrier, mobile = self.surface_water, self.surface_pigment
                if np.any((w > 0.) & ~self._surface_mask):
                    raise ValueError("Surface dose extends beyond the pinned footprint")
            elif layer == "pore":
                carrier, mobile = self.pore_water, self.pore_pigment
                if np.any(carrier+w > self.paper.capacity_ug_mm2):
                    raise ValueError("Pore dose exceeds the available pore capacity")
            else:
                raise ValueError("Expected surface, pore or deposit layer")
            if np.any((carrier+w == 0.) & np.any(mass > 0., axis=0)):
                raise ValueError("Suspended pigment requires a water carrier")
            carrier += w
            mobile += mass
        self.supplied_water_ug += self.spacing_mm**2*w.sum()
        self.supplied_pigment_ug += self.spacing_mm**2*mass.sum(axis=(1, 2))

    def lift(self, water_ug_mm2):
        """Remove surface suspension up to a specified local demand and return both areal loads."""
        demand = _load(water_ug_mm2, self.shape)
        removed = np.minimum(demand, self.surface_water)
        pigment = self.surface_pigment*_fraction(removed, self.surface_water)
        self.surface_water -= removed
        self.surface_pigment -= pigment
        self.lifted_water_ug += self.spacing_mm**2*removed.sum()
        self.lifted_pigment_ug += self.spacing_mm**2*pigment.sum(axis=(1, 2))
        return removed, pigment

    def immerse(self, rows, ratios):
        """Maintain saturated pores and specified bath concentrations in a band of rows."""
        if not isinstance(rows, slice):
            raise ValueError("Bath band must be a row slice")
        concentration = _load(ratios, (len(self.colourants),))
        surface, pore = self.surface_water[rows], self.pore_water[rows]
        surface_mass = self.surface_pigment[:, rows]
        pore_mass = self.pore_pigment[:, rows]
        target = concentration[:, None, None]*self.paper.capacity_ug_mm2
        area = self.spacing_mm**2
        self.supplied_water_ug += area*(self.paper.capacity_ug_mm2-pore-surface).sum()
        self.supplied_pigment_ug += area*(target-pore_mass-surface_mass).sum(axis=(1, 2))
        surface.fill(0.)
        surface_mass.fill(0.)
        pore.fill(self.paper.capacity_ug_mm2)
        pore_mass[:] = target

    def _sweep(self, axis, dt):
        film, pore = self.surface_water, self.pore_water
        surface_mass, pore_mass = self.surface_pigment, self.pore_pigment
        if axis:
            film, pore = film.T, pore.T
            surface_mass, pore_mass = surface_mass.swapaxes(1, 2), pore_mass.swapaxes(1, 2)
        scale = dt/self.spacing_mm**2
        capacity = self.paper.capacity_ug_mm2
        if self.paper.surface_diffusivity_mm2_s and np.any(film):
            if self._sill_rises:
                _advect_relief(film, surface_mass, self._sill_rises[axis], scale*self.paper.surface_diffusivity_mm2_s,
                               capacity, self._surface_faces[axis])
            else:
                neighbours = film[:, :-1]+film[:, 1:]
                mobility = self.paper.surface_diffusivity_mm2_s*(neighbours/(2.*capacity+neighbours))
                flux = implicit_face_flux(film, scale*mobility*self._surface_faces[axis])
                advect_with_water(film, surface_mass, flux)
        for mobile, pigment in zip(surface_mass, self.colourants):
            if pigment.surface_dispersion_mm2_s and np.any(mobile):
                coefficient = scale*pigment.surface_dispersion_mm2_s
                if self._sill_rises:
                    # Scale the harmonic wet-face thickness used by _disperse
                    # to the harmonic *connected* thickness. Concentration
                    # on each side is still species mass / total film.
                    sill_left, sill_right = self._sill_rises[axis]
                    l, r = film[:, :-1], film[:, 1:]
                    pl, pr = np.maximum(0., l-sill_left), np.maximum(0., r-sill_right)
                    connected = _fraction(pl, l)*_fraction(pr, pl+pr) + _fraction(pr, r)*_fraction(pl, pl+pr)
                    coefficient = coefficient*connected*self._surface_faces[axis]
                _disperse(mobile, film, coefficient)
        if self.paper.pore_diffusivity_mm2_s and np.any(pore):
            mobility = self._paper_faces[axis]*self.paper.pore_diffusivity_mm2_s
            if self.paper.clog_mass_ug_mm2 is not None:
                load = self.deposited.sum(axis=0)
                if axis:
                    load = load.T
                mobility = mobility/(1.+(load[:, :-1]+load[:, 1:])/(2.*self.paper.clog_mass_ug_mm2))
            conductance = scale*mobility*((pore[:, :-1]+pore[:, 1:])/capacity)
            advect_with_water(pore, pore_mass, implicit_face_flux(pore, conductance))

    def _exchange(self, dt):
        capacity = self.paper.capacity_ug_mm2
        if self.paper.infiltration_per_s and np.any(self.surface_water):
            vacant = np.maximum(capacity-self.pore_water, 0.)
            absorbed = _infiltration(self.surface_water, vacant, dt*self.paper.infiltration_per_s/capacity)
            transferred = self.surface_pigment*_fraction(absorbed, self.surface_water)
            self.surface_water -= absorbed
            self.pore_water += absorbed
            self.surface_pigment -= transferred
            self.pore_pigment += self._passage*transferred
            self.deposited += (1.-self._passage)*transferred
        total_water = self.surface_water+self.pore_water
        mobile = self.surface_pigment+self.pore_pigment
        release = self._release*np.minimum(total_water/capacity, 1.)
        self.deposit_survival[:] = np.exp(-dt*release)
        capture = self._capture*(total_water > 0.)
        # Capture and release form a two-state linear system. The fraction
        # returning to each water layer is its share of local carrier water.
        rate = capture+release
        survival = np.exp(-dt*capture)
        # Integrated release includes material captured and released again
        # within the same time step.
        from_deposit = _fraction(release, rate)*(-np.expm1(-dt*rate))
        # Integrated release of initially mobile species is b/r*(1-exp(-r*t))
        # minus exp(-a*t)*(1-exp(-b*t)). Near zero, round-off is possible.
        from_mobile = np.maximum(0., from_deposit-survival*(-np.expm1(-dt*release)))
        released = from_deposit*self.deposited+from_mobile*mobile
        surface_share = _fraction(self.surface_water, total_water)
        captured = _fraction(capture, rate)*(-np.expm1(-dt*rate))
        stays_bound = np.exp(-dt*rate)+captured
        if self._releasing:
            # Probability of starting mobile, then binding and remaining bound
            # without an intervening release: integral of a e^-as e^-b(dt-s).
            delta = np.abs(capture-release)
            integral = np.full_like(delta, dt)
            np.divide(-np.expm1(-dt*delta), delta, out=integral, where=delta > 0.)
            first_capture = capture*np.exp(-dt*np.minimum(capture, release))*integral
            # Material which released and rebound takes the local water shares.
            rebound = (np.maximum(0., stays_bound-self.deposit_survival)*self.deposited
                       + np.maximum(0., captured-first_capture)*mobile)
            self.pore_deposit *= self.deposit_survival
            self.pore_deposit += first_capture*self.pore_pigment+_fraction(self.pore_water, total_water)*rebound
        else:
            self.pore_deposit += captured*self.pore_pigment
        self.deposited[:] = stays_bound*self.deposited+captured*mobile
        np.minimum(self.pore_deposit, self.deposited, out=self.pore_deposit)  # round-off at equality
        self.surface_pigment *= survival
        self.pore_pigment *= survival
        self.surface_pigment += surface_share*released
        self.pore_pigment += (1.-surface_share)*released

    def _evaporate(self, dt, exposed_rows):
        film = self.surface_water[exposed_rows]
        pore = self.pore_water[exposed_rows]
        demand = self._evaporation[exposed_rows]*dt
        film_loss = np.minimum(film, demand)
        film -= film_loss
        # Square-root activity in partially filled pores integrates to zero
        # in finite time. The overlying film consumes the available air-side
        # evaporative demand first.
        root = np.sqrt(pore)
        root_loss = np.minimum(root, (demand-film_loss)/(2.*np.sqrt(self.paper.capacity_ug_mm2)))
        pore_loss = np.where(root_loss == root, pore, np.minimum(pore, root_loss*(2.*root-root_loss)))
        pore -= pore_loss
        self.evaporated_water_ug += (film_loss.sum()+pore_loss.sum())*self.spacing_mm**2
        # An evaporating suspension concentrates. Remaining mobile solids
        # become retained when their own water compartment dries completely.
        for carrier, mobile in ((film, self.surface_pigment[:, exposed_rows]), (pore, self.pore_pigment[:, exposed_rows])):
            settled = np.where(carrier == 0., mobile, 0.)
            self.deposited[:, exposed_rows] += settled
            if carrier is pore:
                self.pore_deposit[:, exposed_rows] += settled
            mobile -= settled

    def step(self, dt, *, exposed_rows=slice(None)):
        """Advance by dt seconds. Mask rows submerged in a bath from evaporation."""
        if not isfinite(dt) or dt <= 0. or not isinstance(exposed_rows, slice):
            raise ValueError("Expected a positive finite timestep and an exposed row slice")
        if np.any(self.surface_water) or np.any(self.pore_water):
            for axis in ((1, 0) if self._reverse else (0, 1)):
                self._sweep(axis, dt)
            self._exchange(dt)
            self.wet_before_evaporation[:] = (self.surface_water > 0.) | (self.pore_water > 0.)
            self._evaporate(dt, exposed_rows)
            self._reverse = not self._reverse
        else:
            self.deposit_survival.fill(1.)
            self.wet_before_evaporation.fill(False)
        self.time_s += dt

    def balance(self):
        area = self.spacing_mm**2
        water = (self.surface_water.sum()+self.pore_water.sum())*area
        mass = (self.surface_pigment+self.pore_pigment+self.deposited).sum(axis=(1, 2))*area
        return dict(water_error_ug=self.supplied_water_ug-water-self.evaporated_water_ug-self.lifted_water_ug,
                    pigment_error_ug=self.supplied_pigment_ug-mass-self.lifted_pigment_ug)
