# SPDX-License-Identifier: MPL-2.0
"""Check the inverse diffusivity with a compact analytical wetting profile."""

import unittest

import numpy as np

from reference.transport.similarity import SimilarityLaw, fit_similarity
from reference.transport.water import Paper, WaterStrip


class SimilarityTest(unittest.TestCase):
    def test_linear_wetting_ramp_has_polynomial_diffusivity(self):
        speed = 3.4
        law = SimilarityLaw(speed * (1 - SimilarityLaw.saturation_knots))
        s = np.linspace(0., 1., 61)
        # For η = a(1-S), direct integration gives D = a²(S-S²/2)/2.
        np.testing.assert_allclose(law.diffusivity(s), speed**2 * (s - s**2 / 2) / 2)
        self.assertAlmostEqual(law.integrated_diffusivity_mm2_s, speed**2 / 6)
        np.testing.assert_allclose(law.potential(s), 1.5*s**2 - .5*s**3)

    def test_cell_averages_converge_to_compact_wetting_solution(self):
        speed, t, length = 3., 4., 16.
        law = SimilarityLaw(speed * (1 - SimilarityLaw.saturation_knots))
        paper = Paper(law.integrated_diffusivity_mm2_s, 0., .7, .18)
        errors = []
        for count, steps in ((64, 64), (128, 256)):
            strip = WaterStrip(paper, length_mm=length, width_mm=10., cells=count,
                               potential=law.potential)
            strip.advance_to(t, supplied=True, max_step_s=t/steps)
            edges = np.linspace(0., length, count + 1)
            front = speed*np.sqrt(t)
            clipped = np.minimum(edges, front)
            exact = np.diff(clipped - clipped**2 / (2*front)) / np.diff(edges)
            np.testing.assert_allclose(law.section_means(t, edges[:-1], edges[1:]), exact, atol=2e-14)
            errors.append(np.mean(abs(strip.saturation - exact)))
            self.assertLess(abs(strip.balance_error_mg), 1e-9)
        self.assertLess(errors[1], .6 * errors[0])
        self.assertLess(errors[1], .001)

    def test_recovers_nonlinear_profile_from_finite_sections(self):
        actual = SimilarityLaw([5.5, 3.9, 2.7, 1.8, 1.3, 0.])
        train = {}
        for time_s in (50, 80):
            edges = np.linspace(0., 60., 21)
            rows = np.zeros(len(edges)-1, dtype=[("x_left_mm", float), ("x_right_mm", float),
                                                 ("saturation_fraction", float)])
            rows["x_left_mm"], rows["x_right_mm"] = edges[:-1], edges[1:]
            rows["saturation_fraction"] = actual.section_means(time_s, edges[:-1], edges[1:])
            train[time_s] = rows
        recovered = fit_similarity(train)
        np.testing.assert_allclose(recovered.eta_mm_sqrt_s, actual.eta_mm_sqrt_s, atol=3e-5)


if __name__ == "__main__":
    unittest.main()
