# SPDX-License-Identifier: MPL-2.0
"""Conservative, cell-centred sheet water and particulate-ink reference on a square grid."""
from math import isfinite

import numpy as np
from scipy.linalg import solve_banded

from .hydraulic_line import implicit_face_flux


def advect_with_water(water, pigments, flux):
    """Move water and each suspended species with the same sealed-row face transfers.

    The implicit upstream concentration uses each donor's starting inventory
    plus all its incoming transfers. Positive flux points to increasing column.
    Water has shape (rows, columns), pigments (species, rows, columns).
    """
    positive = np.maximum(flux, 0.)
    negative = np.maximum(-flux, 0.)
    available = water.copy()
    available[:, 1:] += positive
    available[:, :-1] += negative
    water[:] = available
    water[:, :-1] -= positive
    water[:, 1:] -= negative
    np.maximum(water, 0., out=water)  # round-off in an emptied cell
    if not np.any(pigments):
        return
    bands = np.zeros((3, *water.shape))
    bands[1] = 1.
    np.divide(-negative, available[:, 1:], out=bands[0, :, 1:], where=available[:, 1:] > 0.)
    np.divide(-positive, available[:, :-1], out=bands[2, :, :-1], where=available[:, :-1] > 0.)
    species_count = pigments.shape[0]
    loads = pigments.reshape(species_count, -1).T
    mixed = solve_banded((1, 1), bands.reshape(3, -1), loads, check_finite=False)
    retained = np.divide(water, available, out=np.ones_like(water), where=available > 0.)
    pigments[:] = mixed.T.reshape(pigments.shape) * retained


class InkSheet:
    """Loadings are µg/mm², lengths mm, time s. All four outside faces are sealed.

    Total water consists of pore water up to capacity and a mobile surface excess.
    The two share the local suspended concentration. Deposited solids can be
    released by wetting. Solids masses may represent an ink's nonvolatile
    mixture when pigment and binder have not been separately weighed.
    """
    def __init__(self, shape, *, spacing_mm, capacity_ug_mm2, diffusivity_mm2_s,
                 surface_diffusivity_mm2_s, evaporation_ug_mm2_s, capture_per_s,
                 release_per_s, mobility=1., clog_mass_ug_mm2=None):
        if len(shape) != 2 or any(not isinstance(n, (int, np.integer)) or n < 2 for n in shape):
            raise ValueError("Both grid dimensions must be integers of at least two")
        if not all(isfinite(v) and v > 0 for v in (spacing_mm, capacity_ug_mm2)):
            raise ValueError("Expected positive finite spacing and capacity")
        if not all(isfinite(v) and v >= 0 for v in (diffusivity_mm2_s, surface_diffusivity_mm2_s,
                   evaporation_ug_mm2_s, capture_per_s, release_per_s)):
            raise ValueError("Expected finite nonnegative transport and exchange coefficients")
        self.spacing_mm = spacing_mm
        self.capacity_ug_mm2 = capacity_ug_mm2
        self.diffusivity_mm2_s = diffusivity_mm2_s
        self.surface_diffusivity_mm2_s = surface_diffusivity_mm2_s
        self.evaporation_ug_mm2_s = evaporation_ug_mm2_s
        self.capture_per_s = capture_per_s
        self.release_per_s = release_per_s
        factors = np.broadcast_to(np.asarray(mobility, dtype=float), shape)
        if not np.all(np.isfinite(factors)) or np.any(factors < 0):
            raise ValueError("Invalid paper mobility")
        if clog_mass_ug_mm2 is not None and (not isfinite(clog_mass_ug_mm2) or clog_mass_ug_mm2 <= 0.):
            raise ValueError("Expected positive finite clogging load")
        self.clog_mass_ug_mm2 = clog_mass_ug_mm2
        self._faces = []
        for m in (factors, factors.T):
            left, right = m[:, :-1], m[:, 1:]
            self._faces.append(np.divide(2.*left*right, left+right,
                                         out=np.zeros_like(left), where=left+right > 0))
        self.water = np.zeros(shape)
        self.mobile = np.zeros(shape)
        self.deposited = np.zeros(shape)
        self.time_s = self.supplied_water_ug = self.supplied_solids_ug = self.evaporated_water_ug = 0.
        self._reverse = False

    @property
    def sheet_water(self):
        return np.minimum(self.water, self.capacity_ug_mm2)

    @property
    def surface_water(self):
        return np.maximum(self.water-self.capacity_ug_mm2, 0.)

    def add(self, *, water=0., mobile=0., deposited=0.):
        fields = [np.broadcast_to(np.asarray(v, dtype=float), self.water.shape)
                  for v in (water, mobile, deposited)]
        if any(not np.all(np.isfinite(v)) or np.any(v < 0) for v in fields):
            raise ValueError("Invalid applied areal load")
        # A caller may dose from a current state field. Read its original
        # values even if an earlier part of this dose updates that field.
        fields = [f.copy() if any(np.shares_memory(f, state) for state in
                                  (self.water, self.mobile, self.deposited)) else f for f in fields]
        w, m, d = fields
        if np.any((self.water+w == 0.) & (m > 0.)):
            raise ValueError("Mobile solids require some liquid")
        self.supplied_water_ug += self.spacing_mm**2 * w.sum()
        self.supplied_solids_ug += self.spacing_mm**2 * (m.sum()+d.sum())
        self.water += w
        self.mobile += m
        self.deposited += d

    def immerse(self, rows, solids_per_water):
        """Exchange with a well-mixed bath up to capacity; record signed net supply."""
        if not isfinite(solids_per_water) or solids_per_water < 0.:
            raise ValueError("Invalid suspended solids to water mass ratio")
        self.supplied_water_ug += (self.capacity_ug_mm2-self.water[rows]).sum()*self.spacing_mm**2
        target = self.capacity_ug_mm2*solids_per_water
        self.supplied_solids_ug += (target-self.mobile[rows]).sum()*self.spacing_mm**2
        self.water[rows] = self.capacity_ug_mm2
        self.mobile[rows] = target

    def _sweep(self, water, mobile, factor, dt):
        # The face conductance is the secant of D*S² + Ds*H. Interpolate
        # conductivity across the sheet/pool interface with the fraction of
        # the water jump inside the sheet. Exactly equal states use a tangent.
        s = np.minimum(water/self.capacity_ug_mm2, 1.)
        left, right = water[:, :-1], water[:, 1:]
        share = np.divide(np.minimum(left, self.capacity_ug_mm2)-np.minimum(right, self.capacity_ug_mm2),
                          left-right, out=(left < self.capacity_ug_mm2).astype(float), where=left != right)
        k = share*self.diffusivity_mm2_s*(s[:, :-1]+s[:, 1:]) + (1.-share)*self.surface_diffusivity_mm2_s
        flux = implicit_face_flux(water, factor*(dt/self.spacing_mm**2)*k)
        advect_with_water(water, mobile[None, ...], flux)

    def step(self, dt, *, exposed_rows=slice(None)):
        """Advance all cells. Only rows exposed to air lose water by evaporation."""
        if not isfinite(dt) or dt <= 0.:
            raise ValueError("Time step must be finite and positive")
        if not isinstance(exposed_rows, slice):
            raise ValueError("Expected a row slice for evaporation")
        for axis in ((1, 0) if self._reverse else (0, 1)):
            w, m = (self.water.T, self.mobile.T) if axis else (self.water, self.mobile)
            factor = self._faces[axis]
            if self.clog_mass_ug_mm2 is not None:
                d = self.deposited.T if axis else self.deposited
                factor = factor/(1.+.5*(d[:, :-1]+d[:, 1:])/self.clog_mass_ug_mm2)
            self._sweep(w, m, factor, dt)
        self._reverse = not self._reverse
        capacity = self.capacity_ug_mm2
        saturation = np.minimum(self.water/capacity, 1.)
        release = self.release_per_s*saturation
        rate = release + self.capture_per_s*(self.water>0.)
        exchanged = (self.mobile*rate-(self.mobile+self.deposited)*release)*np.divide(
            -np.expm1(-dt*rate), rate, out=np.zeros_like(rate), where=rate>0.)
        self.mobile -= exchanged
        self.deposited += exchanged
        if self.evaporation_ug_mm2_s:
            # Integrate dW/dt = -E*min(1,sqrt(W/C)). As a modelling closure
            # the fraction of carrier lost immobilises the same fraction of solids.
            water = self.water[exposed_rows]
            mobile = self.mobile[exposed_rows]
            deposited = self.deposited[exposed_rows]
            demand = self.evaporation_ug_mm2_s*dt
            pool_loss = np.minimum(np.maximum(water-capacity, 0.), demand)
            root = np.sqrt(np.minimum(water, capacity))
            root_loss = np.minimum(root, (demand-pool_loss)/(2.*np.sqrt(capacity)))
            inner_loss = root_loss*(2.*root-root_loss)
            removed = np.minimum(water, pool_loss+inner_loss)
            dry = (water <= capacity+pool_loss) & (root_loss == root)
            removed[dry] = water[dry]
            fraction = np.divide(removed, water, out=np.zeros_like(removed), where=water>0.)
            deposit = fraction*mobile
            mobile -= deposit
            deposited += deposit
            water -= removed
            self.evaporated_water_ug += removed.sum()*self.spacing_mm**2
        self.time_s += dt

    def balance(self):
        area = self.spacing_mm**2
        return dict(water_error_ug=self.supplied_water_ug-self.water.sum()*area-self.evaporated_water_ug,
                    solids_error_ug=self.supplied_solids_ug-(self.mobile.sum()+self.deposited.sum())*area)
