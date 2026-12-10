# SPDX-License-Identifier: MPL-2.0
"""Check the in-sheet hydraulic potential and the prescribed-contact inverse."""

import unittest

import numpy as np
from scipy.integrate import quad

from reference.cases.printing.contact_hydraulics import ContactPotential, HydraulicContact, TARGET, steady_supply
from reference.cases.printing.print_mechanisms import FROZEN_D


class HydraulicContactTest(unittest.TestCase):
    def test_shape_and_dimensional_scale_against_pressure_integral(self):
        n, m = 4., .75
        def dimensionless(s):
            pressure = (s**(-1./m)-1.)**(1./n)
            def permeability(h):
                s_h = (1. + h**n)**(-m)
                return s_h**.3 * (1. - (h**n/(1.+h**n))**m)**2
            return quad(permeability, pressure, np.inf, epsabs=1e-13)[0]
        for ambient in (0., .055):
            law = ContactPotential("text", ambient=ambient)
            for s in (.07, .5, .9, TARGET):
                val = dimensionless(ambient+(1.-ambient)*s)
                base = dimensionless(ambient) if ambient else 0.
                self.assertAlmostEqual(law(s), .2127659574468085*(val-base),
                                       delta=1.5e-7)
            self.assertEqual(law(0.), 0.)
        matched = ContactPotential("matched")
        self.assertAlmostEqual(matched(TARGET), FROZEN_D*TARGET**8, places=15)
        self.assertAlmostEqual(ContactPotential("table").prefactor/law.prefactor, 12./.89, places=13)

    def test_finite_dose_law_integrates_the_last_percent_of_pore_capacity(self):
        law = ContactPotential("text", full_saturation=True)
        for s in (.99, .999, .99999, 1.):
            lower = (s**(-1./.75)-1.)**.25
            area = quad(lambda h: (1.+h**4)**(-.225) * (1.-(h**4/(1.+h**4))**.75)**2,
                        lower, np.inf)[0]
            self.assertAlmostEqual(law(s), law.prefactor*area, delta=4.e-5)
        self.assertAlmostEqual(ContactPotential("matched", full_saturation=True)(TARGET),
                               FROZEN_D*TARGET**8, places=15)
        self.assertAlmostEqual(ContactPotential("power", full_saturation=True)(1.), FROZEN_D, places=15)
        self.assertTrue(np.all(np.diff(law.saturation) > 0.))

    def test_global_slope_bound_and_monotone_source_free_step(self):
        law = ContactPotential("text")
        grid = np.r_[law.saturation, np.linspace(1., 1.2, 16)]
        secants = np.diff(law(grid))/np.diff(grid)
        self.assertGreaterEqual(secants.min(), 0.)
        self.assertLessEqual(secants.max(), law.bound*(1.+1e-12))
        np.testing.assert_allclose(secants[-15:], law.tangent, rtol=1e-12)
        line = HydraulicContact(law, x_bounds_mm=(-1.,1.), half_width_mm=1., dx_mm=.05, dy_mm=.05)
        rng = np.random.default_rng(270)
        line._water[:] = rng.uniform(.2,.8,size=line._water.shape)
        lo, hi = line._water.min(), line._water.max()
        mass = line.pore_water_ug
        line._transport(.625)
        self.assertTrue(np.all((lo <= line._water) & (line._water <= hi)))
        self.assertAlmostEqual(mass, line.pore_water_ug, places=10)

    def test_moving_frame_fluxes_close_both_locally_and_across_the_sheet(self):
        s = steady_supply("matched", .1, margin=2., length=4.)
        self.assertLess(abs(s["balance_ug_s"]), 1.e-7)
        self.assertGreater(s["outlet_ug_s"], 0.)
        self.assertGreater(s["evaporated_ug_s"], 0.)
        self.assertAlmostEqual(s["rate_ug_s"], s["contact_darcy_ug_s"] +
                               s["contact_advection_ug_s"] + s["contact_evaporation_ug_s"], places=11)
        for params in (dict(margin=.1), dict(phase=np.nan)):
            with self.assertRaises(ValueError):
                steady_supply("text", .1, **params)


if __name__ == "__main__":
    unittest.main()
