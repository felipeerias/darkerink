# SPDX-License-Identifier: MPL-2.0
"""Check conservative water–dye coupling and independent transport solutions."""

import unittest
from unittest.mock import patch

import numpy as np

from reference.transport.solute import SoluteStrip
from reference.transport.water import Paper, WaterStrip


def strip(*, cells=24, initial=0., inlet=1., water_diffusivity=1., loss=0., potential=None):
    return WaterStrip(Paper(water_diffusivity, loss, .6, .2), length_mm=12., width_mm=5.,
                      cells=cells, initial_saturation=initial, inlet_saturation=inlet,
                      potential=potential)


class SoluteTest(unittest.TestCase):
    def test_uniform_tracer_follows_water_through_initially_dry_cells(self):
        for potential in (None, lambda s: s**4):
            water = strip(potential=potential)
            water_only = strip(potential=potential)
            dye = SoluteStrip(water)
            for t, supplied in [(1., True), (3., False), (4., True)]:
                water_only.advance_to(t, max_step_s=.1, supplied=supplied)
                dye.advance_to(t, max_step_s=.1, supplied=supplied, inlet_concentration=.9)
                np.testing.assert_array_equal(water.saturation, water_only.saturation)
                np.testing.assert_allclose(dye.mobile_mass_by_cell,
                                           .9 * water.saturation * water._cell_capacity_mg, atol=1e-14)
                self.assertAlmostEqual(dye.supplied_mass, .9 * water.supplied_mg, places=13)
                self.assertAlmostEqual(dye.balance_error, 0., places=13)

    def test_reverse_faces_use_donor_and_export_boundary_dye(self):
        water = strip(cells=2, initial=[.4, .8], inlet=.1)
        dye = SoluteStrip(water, retention_capacity=.3, initial_concentration=[.2, .9])
        dye.advance_to(1., max_step_s=1., supplied=True, inlet_concentration=4.)
        # Reconstruct signed transfers by water continuity from the sealed end.
        # Both are leftward. The right cell feeds the left cell, which drains.
        s0, s1 = water.saturation
        leftward_internal = .8 - s1
        leftward_inlet = 1.2 - (s0 + s1)
        self.assertGreater(leftward_internal, 0.)
        self.assertGreater(leftward_inlet, 0.)
        c1 = (.8 + .3) * .9 / (s1 + .3 + leftward_internal)
        c0 = ((.4 + .3) * .2 + leftward_internal*c1) / (s0 + .3 + leftward_inlet)
        np.testing.assert_allclose(dye.concentration, [c0, c1], atol=1e-14)
        self.assertAlmostEqual(dye.supplied_mass, -leftward_inlet * c0 * water._cell_capacity_mg)
        self.assertAlmostEqual(dye.balance_error, 0.)

    def test_evaporation_preserves_dye_and_shifts_equilibrium(self):
        for k in (0., .3):
            water = strip(cells=6, initial=.8, loss=.25)
            dye = SoluteStrip(water, retention_capacity=k, diffusivity_mm2_s=.1, initial_concentration=.4)
            dye.advance_to(2., max_step_s=.25, supplied=False)
            s = .8 / (1 + .25*.25)**8
            c = (.8 + k) * .4 / (s + k)
            np.testing.assert_allclose(water.saturation, s)
            np.testing.assert_allclose(dye.concentration, c)
            self.assertAlmostEqual(dye.mobile_mass, water.stored_mg*c)
            self.assertAlmostEqual(dye.retained_mass, k * c * 6 * water._cell_capacity_mg)
            self.assertAlmostEqual(dye.mobile_mass + dye.retained_mass, dye.initial_mass)
            self.assertEqual(dye.supplied_mass, 0.)

    def test_dry_residue_remobilises_on_rewetting(self):
        # Drive water below floating-point range to exercise exactly dry storage.
        water = strip(cells=2, initial=.1, loss=1e24)
        dye = SoluteStrip(water, initial_concentration=.3)
        dye.advance_to(20., max_step_s=1., supplied=False)
        self.assertEqual(water.stored_mg, 0.)
        self.assertAlmostEqual(dye.dry_mass, dye.initial_mass)
        self.assertEqual(dye.mobile_mass, 0.)
        dye.advance_to(21., max_step_s=1., supplied=True, inlet_concentration=0.)
        self.assertGreater(dye.mobile_mass, 0.)
        self.assertAlmostEqual(dye.mobile_mass + dye.dry_mass, dye.initial_mass)
        self.assertAlmostEqual(dye.balance_error, 0.)

    def test_neumann_diffusion_mode_has_predicted_retardation(self):
        # At uniform S and zero water flow, the transport equation reduces to
        # C_t = D*S/(S+K) C_xx. The first cosine is an exact no-flux mode.
        for k in (0., .8):
            water = strip(cells=48, initial=.4, water_diffusivity=0.)
            mode = np.cos(np.pi*water.centres_mm / water.length_mm)
            dye = SoluteStrip(water, initial_concentration=.5 + .25*mode,
                              retention_capacity=k, diffusivity_mm2_s=.75)
            dye.advance_to(8., max_step_s=.125, supplied=False)
            rate = .75 * .4 / (.4+k) * (np.pi/water.length_mm)**2
            np.testing.assert_allclose(dye.concentration, .5 + .25*np.exp(-8*rate)*mode, atol=.0003)
            self.assertAlmostEqual(dye.stored_mass, dye.initial_mass, places=12)

    def test_inlet_diffusion_and_disconnected_dry_face(self):
        water = strip(cells=3, initial=[1., 0., 1.], water_diffusivity=0.)
        dye = SoluteStrip(water, retention_capacity=.2, diffusivity_mm2_s=1.)
        dye.advance_to(1., max_step_s=1., supplied=True)
        inlet_g = 2. / water.dx_mm**2
        c = inlet_g / (1.2 + inlet_g)
        np.testing.assert_allclose(dye.concentration, [c, 0., 0.])
        self.assertAlmostEqual(dye.supplied_mass, inlet_g * (1.-c) * water._cell_capacity_mg)
        dye.advance_to(2., max_step_s=1., supplied=False)
        np.testing.assert_allclose(dye.concentration, [c, 0., 0.])
        self.assertAlmostEqual(dye.balance_error, 0.)

    def test_section_concentration_weights_mobile_water_and_partial_cells(self):
        water = strip(cells=3, initial=[1., .5, 0.])
        dye = SoluteStrip(water, initial_concentration=[.1, .7, .3], retention_capacity=.2)
        c = dye.section_concentrations([2., 8.], [7., 12.])
        self.assertAlmostEqual(c[0], (2*.1 + 3*.5*.7)/(2 + 3*.5))
        self.assertTrue(np.isnan(c[1]))

    def test_transport_failure_keeps_water_and_dye_at_previous_step(self):
        water = strip()
        dye = SoluteStrip(water)
        transport = dye._transport

        def fail_later(*args):
            if water.time_s > 0:
                raise ArithmeticError("Injected failure")
            transport(*args)

        with patch.object(dye, "_transport", side_effect=fail_later):
            with self.assertRaises(ArithmeticError):
                dye.advance_to(1., max_step_s=.5, supplied=True)
        self.assertEqual(water.time_s, .5)
        self.assertAlmostEqual(water.stored_mg, dye.stored_mass)
        dye.advance_to(1., max_step_s=.5, supplied=True)
        self.assertAlmostEqual(water.stored_mg, dye.stored_mass)
        self.assertAlmostEqual(dye.balance_error, 0.)
        water.advance_to(2., max_step_s=.5, supplied=False)
        with self.assertRaises(ValueError):
            dye.advance_to(2., max_step_s=.5, supplied=False)
