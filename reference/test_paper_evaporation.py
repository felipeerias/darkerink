# SPDX-License-Identifier: MPL-2.0

import unittest

import numpy as np

from reference.paper_evaporation import (
    AMBIENT_C, AMBIENT_RH, HEAT_TRANSFER_W_M2_K, LATENT_HEAT_J_KG, MASS_TRANSFER_M_S,
    ActivityLine, PaperEvaporation, gab_moisture, vapour_density_kg_m3,
)


class EvaporationTest(unittest.TestCase):
    def test_source_flux_and_energy_balance(self):
        activity = np.array([.3, .35, .66, .9, 1.])
        saturation = (gab_moisture(activity) - gab_moisture(.3)) * 77. / 94.
        for cooled in (True, False):
            evap = PaperEvaporation(94., 77., cooled=cooled)
            rate, _ = evap.rate(saturation)
            cooling = evap.cooling_k(saturation)
            j = MASS_TRANSFER_M_S * (activity * vapour_density_kg_m3(AMBIENT_C - cooling) -
                                     AMBIENT_RH * vapour_density_kg_m3(AMBIENT_C))
            np.testing.assert_allclose(rate * .094, j, atol=1e-10)
            if cooled:
                np.testing.assert_allclose(HEAT_TRANSFER_W_M2_K * cooling,
                                           LATENT_HEAT_J_KG * rate * .094, atol=1e-8)
            self.assertEqual(evap.rate(0.)[0], 0.)
            self.assertEqual(evap.rate(1.)[0], evap.rates[-1])
            self.assertEqual(evap.rate(1.)[1], 0.)
            self.assertTrue(np.all(np.diff(rate) > 0))

    def test_implicit_local_loss_including_pool_and_long_steps(self):
        initial = np.array([0., 1e-12, .003, .11, .23, .9, 1.1, 5.])
        for capacity in (24.,94.):
            law = PaperEvaporation(capacity, 77., cooled=True)
            for dt in (0., .25, 400., 6000.):
                removed = law.implicit_removal(initial, dt)
                self.assertTrue(np.all((removed >= 0.) & (removed <= initial)))
                rate, _ = law.rate(np.minimum(initial-removed, 1.))
                np.testing.assert_allclose(removed, dt*rate, atol=1e-13)

    def test_ponded_flux_and_water_budget(self):
        evap = PaperEvaporation(94., 77., cooled=False)
        line = ActivityLine(52., evaporation=evap, diffusivity_mm2_s=0., dye_mass_fraction=0.)
        line.advance_to(8., max_step_s=.7)
        self.assertAlmostEqual(line.evaporated_water_ug_mm, .2 * 94. * 8. * evap.rates[-1], places=11)
        self.assertLess(abs(line.water_balance_error_ug_mm), 1e-10)
        moving = ActivityLine(13., evaporation=evap, diffusivity_mm2_s=.005,
                              surface_diffusivity_mm2_s=.005, power=8, dye_mass_fraction=0.)
        moving.advance_to(125., max_step_s=1.)
        self.assertLess(abs(moving.water_balance_error_ug_mm), 1e-9)
        self.assertGreater(moving.evaporated_water_ug_mm, 0.)
        self.assertTrue(np.all(moving.pore_saturation >= 0.))
