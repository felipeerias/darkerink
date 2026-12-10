# SPDX-License-Identifier: MPL-2.0
"""Independent transient checks for tabulated planar sheet and pool transport."""

import unittest

import numpy as np
from scipy.integrate import quad_vec

from reference.cases.printing.contact_hydraulics import ContactPotential
from reference.transport.finite_line import FiniteLine
from reference.transport.hydraulic_line import HydraulicLine
from reference.paper.evaporation import PaperEvaporation
from reference.cases.printing.print_mechanisms import FROZEN_D


class HydraulicLineTest(unittest.TestCase):
    def test_half_sheet_matches_independently_normalized_full_disk(self):
        # Impose the measured full dose over an entire disk by integrating
        # its vertical chords, independently of the half-sheet source code.
        args = dict(hydraulic=ContactPotential("text", full_saturation=True), source="fixed_disk",
                    capacity_ug_mm2=94., surface_diffusivity_mm2_s=FROZEN_D, loss_per_s=.02,
                    dx_mm=.05, dy_mm=.025, x_bounds_mm=(-.6, .6))
        half = HydraulicLine(26., 0., half_width_mm=.5, **args)
        full = HydraulicLine(0., 0., half_width_mm=1., **args)
        radius = half.source_radius_mm
        y = full.y_edges_mm - .5
        def chord(x):
            height = np.sqrt(max(0., radius**2-x**2))
            return np.maximum(0., np.minimum(y[1:], height) - np.maximum(y[:-1], -height))

        dose = 26.  # one second of injection before transport begins
        cell_capacity = full.capacity_ug_mm2 * full.dx_mm * full.dy_mm
        for i, (left, right) in enumerate(zip(full.x_edges_mm[:-1], full.x_edges_mm[1:])):
            left, right = max(-radius, left), min(radius, right)
            if left < right:
                areas = quad_vec(chord, left, right, epsabs=1e-13, epsrel=1e-11)[0]
                full._water[i] = areas * dose / (np.pi * radius**2 * cell_capacity)
        half._deposit(0., 1.)
        self.assertAlmostEqual(cell_capacity * full._water.sum(), dose, places=9)
        self.assertAlmostEqual(cell_capacity * half._water.sum(), dose/2., places=10)
        for _ in range(10):
            for line in (half, full):
                line._transport(.05)
                line._evaporate(.05)
        midpoint = len(y)//2
        np.testing.assert_allclose(full._water[:, midpoint:], half._water, atol=5e-10, rtol=0.)
        np.testing.assert_allclose(full._water[:, :midpoint][:, ::-1], half._water, atol=5e-10, rtol=0.)
        self.assertAlmostEqual(cell_capacity*full._water.sum() + half.evaporated_water_ug, dose, places=9)

    def test_sealed_cosine_mode_in_sheet_pool_and_dry_tail(self):
        # A mode within a linear interval of the combined potential has
        # known FV Laplacian eigenvalues and an exact per-step attenuation.
        law = ContactPotential("text", full_saturation=True)
        ds = .043
        line = HydraulicLine(0., 0., hydraulic=law, capacity_ug_mm2=94.,
                             surface_diffusivity_mm2_s=ds, longitudinal_factor=.4,
                             x_bounds_mm=(-1.,1.), half_width_mm=1., dx_mm=.05, dy_mm=.05)
        mode = (np.cos(np.pi*(line.x_centres_mm+1.)/2.)[:, None] *
                np.cos(np.pi*line.y_centres_mm))
        for k in (0, 1051, len(law.saturation)-15, None):
            if k is None:
                mean, amplitude, slope = 2., .15, ds
            else:
                lo, hi = law.saturation[k:k+2]
                mean, amplitude = (lo+hi)/2., .4*(hi-lo)
                slope = (law.values[k+1]-law.values[k])/(hi-lo)
            dt = .04/max(1., slope)
            line._water[:] = mean+amplitude*mode
            mass = line.total_water_ug
            line._transport(dt)
            lam_x = .4*(2*np.sin(np.pi*line.dx_mm/4.)/line.dx_mm)**2
            lam_y = (2*np.sin(np.pi*line.dy_mm/2.)/line.dy_mm)**2
            attenuation = 1./((1.+dt*slope*lam_x)*(1.+dt*slope*lam_y))
            np.testing.assert_allclose(line._water, mean+amplitude*attenuation*mode, rtol=0., atol=4e-13)
            self.assertAlmostEqual(line.total_water_ug, mass, places=10)

    def test_drainage_through_saturation_transition_against_two_cell_integral(self):
        # At zero longitudinal mobility the two y cells satisfy b=M-a and
        # da/dt=(Phi(b)-Phi(a))/h². Integrated elapsed time is exact on
        # each segment of the piecewise linear difference between potentials.
        law = ContactPotential("text", full_saturation=True)
        a, b, goal, h = .65, 1.12, .835, .2
        total = a+b
        for ds in (0., .014):
            def phi(s):
                return law(np.minimum(s, 1.)) + ds*np.maximum(s-1., 0.)
            knots = np.r_[law.saturation, total-law.saturation]
            steps = np.unique(np.r_[a, knots[(a<knots)&(knots<goal)], goal])
            driving = phi(total-steps) - phi(steps)
            relative = np.diff(driving)/driving[:-1]
            ratio = np.ones_like(relative)
            np.divide(np.log1p(relative), relative, out=ratio, where=relative!=0.)
            elapsed = h*h*np.sum(np.diff(steps)*ratio/driving[:-1])
            errors = []
            for sub in (4,32,128):
                line = HydraulicLine(0., 0., hydraulic=law, capacity_ug_mm2=94., longitudinal_factor=0.,
                                     surface_diffusivity_mm2_s=ds, x_bounds_mm=(-.4,.4), half_width_mm=2*h,
                                     dx_mm=h, dy_mm=h)
                line._water[:] = [a,b]
                line.advance_to(elapsed, max_step_s=elapsed/sub)
                self.assertTrue(np.all((line._water>=a) & (line._water<=b)))
                np.testing.assert_allclose(line._water[:,0]+line._water[:,1],total, atol=2.e-13, rtol=0.)
                self.assertEqual(line.surface_water_ug,0.)
                errors.append(abs(line._water[0,0]-goal))
            self.assertLess(errors[-1], .05*errors[0])
            self.assertLess(errors[-1], .0003)

    def test_printed_section_against_independent_nonlinear_transverse_solver(self):
        # At the selected sheet position, the square moves over the section
        # for width/v. The 1D Newton solver applies precisely that dose history.
        v, q, width, x, end = .25, 13., .2, 1., 8.
        args = dict(capacity_ug_mm2=94., diffusivity_mm2_s=FROZEN_D, surface_diffusivity_mm2_s=.012,
                    loss_per_s=.04, power=8, footprint_mm=width)
        ref = FiniteLine(q/v, dye_mass_fraction=0., half_length_mm=1., cells=400,
                         application_duration_s=width/v, **args)
        ref.advance_to(end-(x-.5*width)/v, max_step_s=.0025)
        law = ContactPotential("power", full_saturation=True)
        errors = []
        for spacing, step in ((.05,.05),(.0125,.00625)):
            line = HydraulicLine(q, v, hydraulic=law, longitudinal_factor=0., x_bounds_mm=(-.4,2.4),
                                 half_width_mm=1., dx_mm=.05, dy_mm=spacing, **args)
            line.advance_to(end, max_step_s=step)
            station = line.pore_width_mm(v*end-x)
            errors.append(abs(station-ref.pore_width_mm(.5)))
            self.assertLess(abs(line.water_balance_error_ug), 5e-11)
            self.assertGreater(line.evaporated_water_ug,0.)
        self.assertLess(errors[-1], .6*errors[0])
        self.assertLess(errors[-1], .018)

    def test_uniform_and_partial_plateau_in_last_saturation_interval(self):
        law = ContactPotential("table", full_saturation=True)
        line = HydraulicLine(0., 0., hydraulic=law, capacity_ug_mm2=94., x_bounds_mm=(-1.,1.),
                             dx_mm=.025, dy_mm=.025, half_width_mm=1.)
        # The large endpoint secant makes the cell-value matrix very stiff.
        # A uniform initial liquid level should remain exactly stationary.
        value = 1.-1.e-10
        line._water.fill(value)
        line._transport(.25)
        np.testing.assert_array_equal(line._water, value)
        line._water[:len(line._water)//2] = 0.
        mass = line.total_water_ug
        line._transport(.25)
        self.assertAlmostEqual(line.total_water_ug, mass, places=11)
        self.assertTrue(np.all((line._water >= 0.) & (line._water <= value)))

        line = HydraulicLine(0., 0., hydraulic=law, capacity_ug_mm2=94., longitudinal_factor=0.,
                             x_bounds_mm=(-.5,.5), dx_mm=.5, dy_mm=.5, half_width_mm=1.)
        line._water[0, 0] = 1.
        line._transport(.25)
        self.assertAlmostEqual(line._water[0].sum(), 1., places=14)
        self.assertGreater(line._water[0,1], 0.)
        np.testing.assert_array_equal(line._water[1],0.)

    def test_all_source_modes_with_evaporation_and_a_wet_wall(self):
        law = ContactPotential("table", full_saturation=True)
        evaporation = PaperEvaporation(94., 77., cooled=True)
        for source in ("square", "fixed_disk", "adaptive_disk"):
            line = HydraulicLine(13., .05, hydraulic=law, capacity_ug_mm2=94., evaporation=evaporation,
                                 source=source, source_target=.95, x_bounds_mm=(-.35,.8), half_width_mm=.35,
                                 dx_mm=.05, dy_mm=.05, surface_diffusivity_mm2_s=.01)
            line.advance_to(5., max_step_s=.0625)
            self.assertGreater(line.edge_saturation, .01)
            self.assertGreater(line.evaporated_water_ug, 0.)
            self.assertLess(abs(line.water_balance_error_ug), 1e-10)
            self.assertTrue(np.all((line.pore_saturation>=0.) & (line.pore_saturation<=1.)))


if __name__ == "__main__":
    unittest.main()
