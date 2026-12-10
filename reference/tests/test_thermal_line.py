# SPDX-License-Identifier: MPL-2.0
"""Conservation and analytical checks for the coupled thermal sheet."""

import unittest
from unittest.mock import patch

import numpy as np

from reference.cases.printing.contact_hydraulics import ContactPotential
from reference.transport.hydraulic_line import HydraulicLine
from reference.paper.evaporation import AMBIENT_C, LATENT_HEAT_J_KG, MASS_TRANSFER_M_S, vapour_density_kg_m3
from reference.transport.thermal_line import ThermalLine, VAPOUR_AMBIENT


def line(rate=0.):
    return ThermalLine(rate,.05,hydraulic=ContactPotential("table",full_saturation=True),
                       capacity_ug_mm2=94.,source="fixed_disk",surface_diffusivity_mm2_s=.00477666,
                       x_bounds_mm=(-1.,1.),half_width_mm=1.,dx_mm=.1,dy_mm=.05)


class ThermalLineTest(unittest.TestCase):
    def test_analytical_heat_mode_and_flux_to_ambient_walls(self):
        model = line()
        model._water.fill(.15)
        c,k = model._properties(.15)
        mode = np.sin(np.pi*(model.x_centres_mm+1.)/2.)[:,None]*np.cos(.5*np.pi*model.y_centres_mm)
        model.delta_k[:] = mode
        initial = model.sensible_heat_j
        dt = .2
        model._transport(dt)
        lx = (2.*np.sin(np.pi*model.dx_mm/4.)/model.dx_mm)**2
        ly = (2.*np.sin(np.pi*model.dy_mm/4.)/model.dy_mm)**2
        expected = mode/((1.+lx*k*dt/c)*(1.+ly*k*dt/c))
        np.testing.assert_allclose(model.delta_k,expected,rtol=0.,atol=2.e-14)
        self.assertAlmostEqual(model.sensible_heat_j-initial,model.heat_j["walls"],places=15)
        np.testing.assert_array_equal(model._water,.15)

    def test_water_transfer_carries_the_donor_temperature_in_both_directions(self):
        model = line()
        # Prescribe one water face transfer and take the zero-conduction-time
        # limit to isolate the enthalpy carried by that known mass.
        for donor in (0,1):
            receiver = 1-donor
            water = np.array([[.4,.6]])
            old = water.copy()
            temp = np.array([[-3.,2.]])
            initial = temp.copy()
            def move_water(_line, field, coefficient):
                field[0,donor] -= .1
                field[0,receiver] += .1
            with patch.object(HydraulicLine,"_sweep",move_water):
                model._sweep_coupled(water,temp,0.,.1,1.,True)
            c = model._properties(old)[0][0]
            wet = (model._wetting(water)-model._wetting(old))[0]
            carried_capacity = .1*model.capacity_si*4180.
            expected_donor = initial[0,donor] + wet[donor]/c[donor]
            expected_receiver = ((initial[0,receiver]*c[receiver] + wet[receiver] +
                                  carried_capacity*expected_donor)/(c[receiver]+carried_capacity))
            self.assertAlmostEqual(temp[0,donor],expected_donor,places=13)
            self.assertAlmostEqual(temp[0,receiver],expected_receiver,places=13)

    def test_signed_vapour_flux_at_a_cold_ambient_sheet(self):
        model = line()
        model.delta_k.fill(-3.)
        initial = model.sensible_heat_j
        dt = .125
        model._evaporate(dt)
        uptake = dt*MASS_TRANSFER_M_S*(VAPOUR_AMBIENT-.30*vapour_density_kg_m3(AMBIENT_C-3.))
        np.testing.assert_allclose(model._water*model.capacity_si,uptake,rtol=1.e-12)
        self.assertGreater(model.condensed_water_ug,0.)
        self.assertAlmostEqual(model.heat_j["latent"],model.condensed_water_ug*1.e-9*LATENT_HEAT_J_KG,places=14)
        self.assertGreater(model.delta_k.min(),-3.)
        self.assertAlmostEqual(model.heat_balance_error_j+initial,0.,places=14)
        self.assertAlmostEqual(model.water_balance_error_ug,0.,places=12)

    def test_depositing_cold_water_releases_finite_wetting_heat(self):
        model = line(13.)
        model._deposit(0.,.15)
        self.assertGreater(model.sorption_heat_j,0.)
        self.assertAlmostEqual(model.heat_j["drops"],-.5*4180.*13.*.15e-9,places=15)
        self.assertAlmostEqual(model.heat_balance_error_j,0.,places=14)

    def test_moving_line_closes_water_and_heat_on_each_observation(self):
        model = line(7.8)
        for end in (1.,10.):
            model.advance_to(end,max_step_s=.0625)
            self.assertLess(abs(model.water_balance_error_ug),2.e-11)
            self.assertLess(abs(model.heat_balance_error_j),2.e-13)
            self.assertGreater(model.evaporated_water_ug,0.)
            self.assertLess(model.delta_k.min(),0.)
            self.assertLess(model.heat_j["latent"],0.)
        self.assertGreater(model.heat_j["air"],0.)
        self.assertGreater(model.heat_j["walls"],0.)


if __name__ == "__main__":
    unittest.main()
