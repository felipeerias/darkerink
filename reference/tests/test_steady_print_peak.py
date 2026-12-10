# SPDX-License-Identifier: MPL-2.0
"""Checks for the steady translating finite-flux print."""
from math import pi, sqrt
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad
from scipy.special import i0, k0

from reference.cases.printing.print_mechanisms import CLOCK_LOSS
from reference.cases.printing.printed_line import CAPACITY_UG_MM2
from reference.cases.printing.steady_print_peak import SteadyPrint


class SteadyPrintTest(unittest.TestCase):
    def test_nozzle_against_linear_moving_disk_green_function(self):
        # Convolve the infinite-plane advection/diffusion/reaction Green
        # function with a uniform disk. The angular average of exp(b*x) is I0.
        diffusion = .015
        law = SimpleNamespace(saturation=np.array([0.,1.]), values=np.array([0.,diffusion]))
        errors = []
        for spacing in (.05,.0125):
            with patch("reference.cases.printing.steady_print_peak.ContactPotential", return_value=law):
                solver = SteadyPrint("linear", spacing=spacing, inlet=8., side=6., outlet=12.)
                result, _ = solver.solve(30.)
            b = solver.speed/(2.*diffusion)
            decay = sqrt(b*b + CLOCK_LOSS/diffusion)
            integral, _ = quad(lambda r: r*i0(b*r)*k0(decay*r), 0., solver.radius)
            predicted = result["rate_ug_s"]*integral/(CAPACITY_UG_MM2*pi*solver.radius**2*diffusion)
            errors.append(abs(result["nozzle_saturation"]-predicted))
        self.assertLess(errors[-1], .0015)
        self.assertLess(errors[-1], .25*errors[0])

    def test_exact_rate_under_disk_translation_and_wet_outlet(self):
        peaks = []
        for phase in (0.,.5):
            solver = SteadyPrint("table", spacing=.05, phase=phase, inlet=5., side=5., outlet=9.)
            row, _ = solver.solve(100.)
            self.assertAlmostEqual(row["integrated_source_ug_s"], 2.6, places=13)
            self.assertLess(abs(row["balance_ug_s"]), 1e-8)
            self.assertGreater(row["evaporated_ug_s"], 0.)
            self.assertGreater(row["outlet_ug_s"], 0.)
            self.assertEqual(row["pool_ug"], 0.)
            peaks.append(row["peak_saturation"])
        self.assertLess(abs(peaks[1]-peaks[0]), .004)

    def test_source_can_fill_surface_pool(self):
        solver = SteadyPrint("text", spacing=.05, inlet=5., side=5., outlet=9.)
        row, _ = solver.solve(1500.)
        self.assertEqual(row["peak_saturation"], 1.)
        self.assertGreater(row["peak_total_water"], 1.)
        self.assertGreater(row["pool_ug"], 0.)
        self.assertLess(abs(row["balance_ug_s"]), 1e-8)


if __name__ == "__main__":
    unittest.main()
