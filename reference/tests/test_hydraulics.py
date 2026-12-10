# SPDX-License-Identifier: MPL-2.0
"""Independent numerical checks for Richards transport on a uniform strip."""

from math import exp, expm1, inf, log, log1p, pi
import unittest

import numpy as np
from scipy.integrate import quad

from reference.transport.hydraulics import VanGenuchtenMualem
from reference.transport.water import Paper, WaterStrip


def suction(saturation, n):
    """Dimensionless suction from the van Genuchten retention law."""
    m = 1 - 1 / n
    return expm1(-log(saturation) / m)**(1 / n)


def relative_permeability_at_head(head, n, connectivity):
    m = 1 - 1 / n
    saturation = (1 + head**n)**(-m)
    if saturation == 1:
        return 1.
    # Evaluate the Mualem law directly in saturation while quad integrates
    # in head. expm1 retains the permeability of very dry material.
    mobile = -expm1(m * log1p(-saturation**(1 / m)))
    return saturation**connectivity * mobile**2


def integrated_permeability(saturation, n, connectivity):
    if saturation == 0:
        return 0.
    return quad(relative_permeability_at_head, suction(saturation, n), inf,
                args=(n, connectivity), epsabs=2e-12, epsrel=1e-10)[0]


class HydraulicTransportTest(unittest.TestCase):
    def test_potential_matches_integral_in_suction(self):
        samples = np.array([0., .05, .2, .42, .71, .95, .997, 1.])
        for n, connectivity in ((1.6, .5), (2., .8)):
            with self.subTest(n=n, connectivity=connectivity):
                potential = VanGenuchtenMualem(n=n, connectivity=connectivity, nodes=4097)
                expected = [integrated_permeability(s, n, connectivity) for s in samples]
                actual = potential(samples)
                self.assertEqual(actual[0], 0.)
                np.testing.assert_allclose(actual, expected, rtol=.001, atol=5e-10)
                self.assertTrue(np.all(np.diff(potential(np.linspace(0, 1, 2001))) >= 0))

    def test_wet_boundary_and_each_cell_balance(self):
        n, connectivity = 1.6, .5
        potential = VanGenuchtenMualem(n=n, connectivity=connectivity, nodes=4097)
        paper = Paper(2.3, .13, .65, .2)
        old = np.array([.6, .05, .8, 0.])
        width, length, dt = 3., 4., .1
        strip = WaterStrip(paper, length_mm=length, width_mm=width, cells=len(old),
                           initial_saturation=old, potential=potential)
        strip.advance_to(dt, max_step_s=dt, supplied=True)
        new = strip.saturation
        self.assertTrue(np.all((new >= 0) & (new <= 1)))
        self.assertGreater(new[-1], 0.)

        phi = np.array([integrated_permeability(s, n, connectivity) for s in new])
        wet = integrated_permeability(1., n, connectivity)
        dx = length / len(old)
        # Positive flux points right. The reservoir sits half a cell from
        # the first centre. The sealed, initially dry far end admits no flux.
        flux = paper.diffusivity_mm2_s / dx * np.r_[2 * (wet - phi[0]), -np.diff(phi), 0.]
        np.testing.assert_allclose(new - old, -dt * np.diff(flux) / dx - dt * paper.loss_per_s * new,
                                   rtol=0, atol=2e-6)
        cross_section = width * paper.thickness_mm * paper.pore_fraction
        self.assertAlmostEqual(strip.supplied_mg, dt * cross_section * flux[0], delta=2e-6)
        self.assertAlmostEqual(strip.evaporated_mg, dt * paper.loss_per_s * strip.stored_mg)
        self.assertLess(abs(strip.balance_error_mg), 1e-10)

    def test_sealed_strip_converges_to_linearized_mode(self):
        n, connectivity, base = 1.6, .5, .8
        potential = VanGenuchtenMualem(n=n, connectivity=connectivity, nodes=4097)
        m = 1 - 1 / n
        h = suction(base, n)
        retention_slope = m * n * h**(n - 1) * (1 + h**n)**(-m - 1)
        derivative = relative_permeability_at_head(h, n, connectivity) / retention_slope
        # D * Phi'(base) = 1 and L = pi, so the first no-flow cosine
        # mode of the linearized PDE decays as exp(-t).
        paper = Paper(1 / derivative, 0., .65, .2)
        amplitude = .002
        errors = []
        for cells, dt in ((16, .04), (32, .01)):
            phase = pi * (np.arange(cells) + .5) / cells
            mode = np.cos(phase)
            strip = WaterStrip(paper, length_mm=pi, width_mm=3., cells=cells,
                               initial_saturation=base + amplitude * mode, potential=potential)
            strip.advance_to(1., max_step_s=dt, supplied=False)
            measured_decay = np.dot(strip.saturation - base, mode) / (amplitude * np.dot(mode, mode))
            errors.append(abs(measured_decay - exp(-1.)))
            self.assertLess(abs(strip.stored_mg - strip.initial_mg), 1e-10)
        self.assertLess(errors[1], .5 * errors[0])
        self.assertLess(errors[1], .003)


if __name__ == "__main__":
    unittest.main()
