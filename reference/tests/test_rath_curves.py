# SPDX-License-Identifier: MPL-2.0
import unittest

import numpy as np
from scipy.integrate import quad
from scipy.special import erfc

from reference.cases.strips.rath_curves import CurvePotential, SCENARIOS, curve_for_scenario, evaluate


class CurvePotentialTest(unittest.TestCase):
    def test_distinct_knots_match_direct_quadrature(self):
        # Constant and exponential permeability segments cross independent
        # pressure intervals, including a plateau with zero transport.
        ps, p = [0, .25, .6, 1], [17, 17, 10, 0]
        ks, k = [0, .4, .8, 1], [2e-15, 2e-15, 8e-14, 1e-12]
        curve = CurvePotential(ps, p, ks, k)

        def integrand(s):
            i = min(np.searchsorted(ps, s, side="right") - 1, len(p) - 2)
            slope = (p[i] - p[i+1]) / (ps[i+1] - ps[i])
            return slope * np.exp(np.interp(s, ks, np.log(k)))

        samples = np.array([0., .15, .25, .35, .497, .6, .71, .95, 1.])
        values = [quad(integrand, 0., s, epsabs=1e-26,
                       points=[x for x in (.25, .4, .6, .8) if x < s])[0] for s in samples]
        self.assertAlmostEqual(curve.integral_kpa_m2 / values[-1], 1., places=12)
        np.testing.assert_allclose(curve(samples), np.array(values) / values[-1], atol=1e-12)

    def test_closure_sensitivity_preserves_order(self):
        pressure = np.array([(.2, 100., "diamond"), (.7, 8., "diamond"),
                             (.99, 2., "wet_cluster")], dtype=[
            ("saturation_fraction", float), ("suction_kpa", float), ("reading", "U20")])
        permeability = np.array([(.1, 1e-20), (.95, 1e-12)], dtype=[
            ("saturation_fraction", float), ("permeability_m2", float)])
        curves = {name: curve_for_scenario(pressure, permeability, name) for name in SCENARIOS}
        baseline = curves["linear"].integral_kpa_m2
        for name in ("wet_cluster_lower", "earlier_gap_drop"):
            self.assertLess(curves[name].integral_kpa_m2, baseline)
        for name in ("wet_cluster_upper", "later_gap_drop"):
            self.assertGreater(curves[name].integral_kpa_m2, baseline)
        for curve in curves.values():
            self.assertEqual(curve(.1), 0.)
            self.assertAlmostEqual(curve(1.), 1.)

    def test_constant_mobility_recovers_dimensional_diffusion(self):
        # A constant permeability with linear pressure gives the heat equation.
        # With an initially uniform strip the apparent saturation has the same
        # solution for any starting saturation. The far end is effectively dry
        # during this comparison.
        curve = CurvePotential([0, 1], [2, 0], [0, 1], [1e-12, 1e-12])
        sections = np.array([(15., 10., 20., 0.), (25., 20., 30., 0.)],
                            dtype=[("x_mm", float), ("x_left_mm", float), ("x_right_mm", float),
                                   ("saturation_fraction", float)])
        groups = {t: sections for t in (30, 60, 90)}
        diffusivity = 2e3 * 1e-12 / (.001 * .9) * 1e6
        result = evaluate(groups, curve, 100, 64, initial_saturation=.3)
        self.assertAlmostEqual(result["diffusivity_scale_mm2_s"], diffusivity)
        for t in groups:
            penetration = np.sqrt(4 * diffusivity * t)
            expected = [quad(lambda x: erfc(x / penetration), left, left + 10)[0] / 10
                        for left in sections["x_left_mm"]]
            np.testing.assert_allclose(result["profiles_by_second"][t]["predicted_sections"],
                                       expected, atol=.003)


if __name__ == "__main__":
    unittest.main()
