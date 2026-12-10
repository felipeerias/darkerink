# SPDX-License-Identifier: MPL-2.0

import unittest

import numpy as np
from scipy.integrate import quad

from reference.cases.strips.swelling import DATA, evaluate, fit_swelling, prediction, thickness_response


class SwellingTest(unittest.TestCase):
    def test_integrated_response_matches_local_relaxation_through_depth(self):
        transit = .065
        t = np.array([0., 1e-14, .001, .03, transit, .4, 20.])
        for k in (.02, 3., 200.):
            exact = [quad(lambda z: -np.expm1(-k*(age-transit*z*z)),
                          0., min(1., np.sqrt(age/transit)))[0] for age in t]
            np.testing.assert_allclose(thickness_response(t, transit_s=transit, rate_per_s=k),
                                       exact, rtol=1e-12, atol=1e-30)
        np.testing.assert_allclose(thickness_response(t, transit_s=0., rate_per_s=3), -np.expm1(-3*t))

    def test_fit_recovers_rate_and_amplitude(self):
        t = [.03, .065, .1, .3, .8, 1.6]
        y = 37*thickness_response(t, transit_s=.065, rate_per_s=2.7)
        fit = fit_swelling(t, y, transit_s=.065, delayed=True)
        self.assertAlmostEqual(fit["rate_per_s"], 2.7, places=5)
        self.assertAlmostEqual(fit["equilibrium_growth_percent"], 37., places=5)
        np.testing.assert_allclose(prediction(fit, t), y, atol=1e-6)

    def test_held_out_observations_do_not_set_parameters(self):
        front, swell = (np.genfromtxt(DATA / file, delimiter=",", names=True)
                        for file in ("front.csv", "swelling.csv"))
        original = evaluate(front, swell)
        swell["swelling_percent"][swell["time_s"] > .4] += 34.
        front["front_um"][front["time_s"] > .04] -= 40.
        changed = evaluate(front, swell)
        self.assertEqual(original["through_front"]["predicted_um"], changed["through_front"]["predicted_um"])
        for key in original["cases"]:
            self.assertEqual(original["cases"][key]["predicted_percent"], changed["cases"][key]["predicted_percent"])
            self.assertNotEqual(original["cases"][key]["later_rmse_pp"], changed["cases"][key]["later_rmse_pp"])
