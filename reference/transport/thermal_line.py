# SPDX-License-Identifier: MPL-2.0
"""Transient sheet heat and water transport for a moving, finite-dose water print."""

import numpy as np
from scipy.linalg.lapack import dgtsv

from .hydraulic_line import HydraulicLine
from reference.paper.evaporation import (AMBIENT_C, AMBIENT_RH, HEAT_TRANSFER_W_M2_K, LATENT_HEAT_J_KG,
                                MASS_TRANSFER_M_S, gab_moisture, vapour_density_kg_m3)


SHEET_KG_M2 = .077
THICKNESS_M = .0001
CP_WATER = 4180.
DROP_DELTA_K = -.5
THETA_AMBIENT = gab_moisture(AMBIENT_RH)
VAPOUR_AMBIENT = AMBIENT_RH * vapour_density_kg_m3(AMBIENT_C)


class ThermalLine(HydraulicLine):
    """Murali Eqs. 3.10–3.19 on the fixed paper coordinates of HydraulicLine.

    T is stored relative to ambient. Heat capacities are in J/(m² K).
    Conductances carry mm² to match the spatial grid. Heat ledgers use joules
    on both halves of the sheet. The outer temperature is ambient, and y=0
    is sealed by symmetry. Incoming liquid carries its upstream temperature.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.loss_per_s or self.evaporation is not None:
            raise ValueError("ThermalLine computes water exchange from temperature and moisture")
        self.delta_k = np.zeros_like(self._water)
        self.capacity_si = .001*self.capacity_ug_mm2
        self.area_m2 = 2.e-6*self.dx_mm*self.dy_mm
        self._activities = np.linspace(AMBIENT_RH, 1., 2049)
        self._activity_knots = (gab_moisture(self._activities)-THETA_AMBIENT)*SHEET_KG_M2/self.capacity_si
        names = ("drops", "air", "latent", "vapour_sensible", "walls", "mixture")
        self.heat_j = dict.fromkeys(names, 0.)
        self.condensed_water_ug = 0.

    def _properties(self, water):
        # Eqs. 3.11 and 3.12 weight *volumetric* material properties by
        # water and paper masses. Treat the separate surface inventory as
        # liquid sensible storage; in-plane conduction is confined to paper.
        saturation = np.minimum(water, 1.)
        theta = THETA_AMBIENT + saturation*(self.capacity_si/SHEET_KG_M2)
        weight = theta/(1.+theta)
        capacity = (THICKNESS_M*(1500.*1400. + (1000.*CP_WATER-1500.*1400.)*weight) +
                    self.capacity_si*CP_WATER*(water-saturation))
        conductance = (THICKNESS_M*1.e6)*(.4+.2*weight)
        return capacity, conductance

    def _wetting(self, water):
        # Integral of 1.5e6 exp(-40 theta) dM in the internal compartment,
        # measured from ambient. Use its exact change for every substep.
        theta_excess = np.minimum(water,1.)*(self.capacity_si/SHEET_KG_M2)
        return (-SHEET_KG_M2*(1.5e6/40.)*np.exp(-40.*THETA_AMBIENT) *
                np.expm1(-40.*theta_excess))

    def _account_mixture(self, before, after, dm, temp):
        # C(M)dT is the published storage term. Rewriting it for the state
        # C(M)*(T-Tamb) introduces (dC-cp,w*dM)*(T-Tamb), since advection,
        # deposited droplets and evaporated water already carry cp,w*dM*T.
        self.heat_j["mixture"] += self.area_m2*np.sum((after-before-CP_WATER*dm)*temp)

    @property
    def sensible_heat_j(self):
        return self.area_m2*np.sum(self._properties(self._water)[0]*self.delta_k)

    @property
    def sorption_heat_j(self):
        return self.area_m2*self._wetting(self._water).sum()

    @property
    def heat_balance_error_j(self):
        return self.sorption_heat_j + sum(self.heat_j.values()) - self.sensible_heat_j

    def _deposit(self, start, end):
        if self.rate_ug_s == 0.:
            return
        # The source update is local for the fixed circle and square. The
        # adaptive contact can grow, so its bounding box is the whole sheet.
        region = np.s_[:,:]
        if self._disk is None or not self._disk.adaptive:
            r = self._source_extent
            i = max(0,self.x_edges_mm.searchsorted(self.speed_mm_s*start-r)-1)
            j = self.x_edges_mm.searchsorted(self.speed_mm_s*end+r)
            region = np.s_[i:j, :self.y_edges_mm.searchsorted(r)]
        water = self._water[region]
        old = water.copy()
        super()._deposit(start,end)
        temp = self.delta_k[region]
        before = self._properties(old)[0]
        dm = self.capacity_si*(water-old)
        incoming = CP_WATER*dm
        temp[:] = (before*temp + incoming*DROP_DELTA_K + self._wetting(water)-self._wetting(old))/(before+incoming)
        self.heat_j["drops"] += self.area_m2*DROP_DELTA_K*incoming.sum()
        self._account_mixture(before,self._properties(water)[0],dm,temp)

    def _sweep_coupled(self, water, temp, dt, h, mobility_factor, symmetry):
        old = water.copy()
        if mobility_factor:
            super()._sweep(water,dt*mobility_factor/h**2)
        before = self._properties(old)[0]
        after, conductivity = self._properties(water)
        dm = self.capacity_si*(water-old)
        # Sealed water faces uniquely determine their transfers from the
        # cell inventory changes on a line. Positive means left to right.
        transfers = -CP_WATER*np.cumsum(dm,axis=1)[:,:-1]
        k_left, k_right = conductivity[:,:-1],conductivity[:,1:]
        conduct = (dt/h**2)*2.*k_left*k_right/(k_left+k_right)
        incoming_left = conduct + np.maximum(transfers,0.)
        incoming_right = conduct - np.minimum(transfers,0.)
        diag = before.copy()
        diag[:,1:] += incoming_left
        diag[:,:-1] += incoming_right
        last = (2.*dt/h**2)*conductivity[:,-1]
        diag[:,-1] += last
        if not symmetry:
            first = (2.*dt/h**2)*conductivity[:,0]
            diag[:,0] += first
        lower = np.zeros_like(diag)
        upper = np.zeros_like(diag)
        lower[:,:-1] = -incoming_left
        upper[:,:-1] = -incoming_right
        rhs = (before*temp + self._wetting(water)-self._wetting(old)).reshape(-1,1)
        _, _, _, answer, info = dgtsv(lower.ravel()[:-1], diag.ravel(), upper.ravel()[:-1], rhs,
                                      overwrite_dl=1, overwrite_d=1, overwrite_du=1, overwrite_b=1)
        if info:
            raise ArithmeticError(f"Thermal line solve failed (LAPACK {info})")
        temp[:] = answer.reshape(water.shape)
        wall_work = -np.sum(last*temp[:,-1])
        if not symmetry:
            wall_work -= np.sum(first*temp[:,0])
        self.heat_j["walls"] += self.area_m2*wall_work
        self._account_mixture(before,after,dm,temp)

    def _transport(self, dt):
        self._sweep_coupled(self._water.T,self.delta_k.T,dt,self.dx_mm,self.longitudinal_factor,False)
        self._sweep_coupled(self._water,self.delta_k,dt,self.dy_mm,1.,True)

    def _evaporate(self, dt):
        old = self._water
        # Positive dm is water leaving the sheet. The signed vapour flux
        # admits condensation in a cooled, previously ambient area.
        activity = np.interp(old,self._activity_knots,self._activities)
        dm = dt*MASS_TRANSFER_M_S*(activity*vapour_density_kg_m3(AMBIENT_C+self.delta_k)-VAPOUR_AMBIENT)
        dm = np.minimum(dm, old*self.capacity_si)
        new = np.maximum(old-dm/self.capacity_si,0.)
        before = self._properties(old)[0]
        self.delta_k[:] = ((before*self.delta_k - LATENT_HEAT_J_KG*dm + self._wetting(new)-self._wetting(old)) /
                           (before+dt*HEAT_TRANSFER_W_M2_K))
        self.heat_j["air"] -= self.area_m2*dt*HEAT_TRANSFER_W_M2_K*self.delta_k.sum()
        self.heat_j["latent"] -= self.area_m2*LATENT_HEAT_J_KG*dm.sum()
        self.heat_j["vapour_sensible"] -= self.area_m2*CP_WATER*np.sum(dm*self.delta_k)
        self._account_mixture(before,self._properties(new)[0],-dm,self.delta_k)
        self.evaporated_water_ug += self.area_m2*1.e9*dm.sum()
        self.condensed_water_ug -= self.area_m2*1.e9*np.minimum(dm,0.).sum()
        self._water = new
