# SPDX-License-Identifier: MPL-2.0
"""Lake, spill, tracer and dry-deposit checks on a discretised paper surface."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import solve_ivp

from reference.transport import sheet as paint_transport
from reference.transport.sheet import Colourant, PaintSheet, Paper


FILM = Paper(capacity_ug_mm2=10., pore_diffusivity_mm2_s=0., surface_diffusivity_mm2_s=1.,
             infiltration_per_s=0., evaporation_ug_mm2_s=0.)
PASSIVE = Colourant(capture_per_s=0.)


def make_sheet(bed, *, paper=FILM, species=(PASSIVE,), **kwargs):
    bed = np.asarray(bed, dtype=float)
    return PaintSheet(bed.shape, spacing_mm=1., paper=paper, colourants=species, elevation_um=bed, **kwargs)


class PaintReliefTest(unittest.TestCase):
    def check_balance(self, sheet, tol=2.e-11):
        self.assertLessEqual(abs(sheet.balance()["water_error_ug"]), tol)
        np.testing.assert_allclose(sheet.balance()["pigment_error_ug"], 0., atol=tol)
        for field in (sheet.surface_water, sheet.pore_water, sheet.surface_pigment,
                      sheet.pore_pigment, sheet.deposited):
            self.assertGreaterEqual(field.min(), 0.)

    def test_constant_elevation_matches_flat_path_bit_for_bit(self):
        shape = (8, 11)
        species = (Colourant(capture_per_s=.03, passage=.4, surface_dispersion_mm2_s=.06),)
        reference = PaintSheet(shape, spacing_mm=.5, colourants=species)
        shifted = PaintSheet(shape, spacing_mm=.5, colourants=species, elevation_um=np.full(shape, -287.))
        dose = np.zeros(shape)
        dose[1:4, 6:9] = 37.
        for sheet in (reference, shifted):
            sheet.add(water=dose, pigment=dose**2*.003)
            for dt in (.03, .1, .8, 7., 23.):
                sheet.step(dt)
        for name in ('pore_water', 'surface_water', 'pore_pigment', 'surface_pigment', 'deposited'):
            np.testing.assert_array_equal(getattr(reference, name), getattr(shifted, name))
        self.assertEqual(reference.evaporated_water_ug, shifted.evaporated_water_ug)

    def test_signed_elevation_shape_and_immutability(self):
        bed = np.arange(-4., 4.).reshape(2,4)
        sheet = make_sheet(bed)
        bed[0,0] = 200.
        self.assertEqual(sheet.elevation_um[0,0], -4.)
        with self.assertRaises(ValueError):
            sheet.elevation_um[0,0] = 1.
        for invalid in (np.zeros((2,1)), complex(1., 4.), [[0., 0.], [0., np.inf]]):
            with self.assertRaises(ValueError):
                PaintSheet((2,2), spacing_mm=1., elevation_um=invalid)

    def test_level_lakes_and_dry_saddle_stay_at_rest(self):
        # Independent waterlines, with two cells exactly at the spill height.
        bed = np.tile([-4., -1., 1., 1., 5., 8., 2., 0., -2.], (4, 1))
        depth = np.maximum(np.where(np.arange(9) < 5, 1., 2.)-bed, 0.)
        sheet = make_sheet(bed)
        sheet.add(water=depth, pigment=.125*depth)
        for dt in (.1, 4., 1.e6):
            sheet.step(dt)
        np.testing.assert_array_equal(sheet.surface_water, depth)
        np.testing.assert_array_equal(sheet.surface_pigment[0], .125*depth)
        self.check_balance(sheet)

    def test_basin_fills_before_spilling_then_converges_to_the_shared_level(self):
        for transpose in (False, True):
            bed = np.tile([0., 0., 10., 0., 0.], (3, 1))
            depth = np.tile([6., 6., 0., 0., 0.], (3, 1))
            if transpose:
                bed, depth = bed.T, depth.T
            sheet = make_sheet(bed, species=(PASSIVE, PASSIVE))
            def dose(w):
                sheet.add(water=w, pigment=np.stack((.08*w, .3*w)))
            dose(depth)
            sheet.step(1.e6)
            np.testing.assert_array_equal(sheet.surface_water, depth)
            dose(depth*3.)
            for _ in range(10):
                sheet.step(1.e4)
            expected = (48.+10.)/5.-bed
            np.testing.assert_allclose(sheet.surface_water, expected, atol=1.e-10, rtol=0.)
            for mass, ratio in zip(sheet.surface_pigment, (.08,.3)):
                np.testing.assert_allclose(mass, ratio*expected, atol=1.e-11, rtol=0.)
            self.check_balance(sheet)

    def test_temporal_refinement_against_two_connected_columns(self):
        # Both cells remain above the 10 µm sill. Total clearance = 10 µm,
        # hence D_face=1/3 mm²/s and the free-level difference decays at 2/3 /s.
        e = []
        for dt in (.5, .25, .125):
            sheet = make_sheet(np.tile([0., 10.], (3, 1)))
            sheet.add(water=[18., 2.])
            for _ in range(round(3./dt)):
                sheet.step(dt)
            exact = 15.+3.*np.exp(-2.)
            e.append(abs(sheet.surface_water[0,0]-exact))
        self.assertLess(e[1], .54*e[0])
        self.assertLess(e[2], .54*e[1])

    def test_water_and_tracer_converge_to_unsplit_2d_face_ode(self):
        # An asymmetric, partly wet bed with different tracer concentrations.
        # Both axes transport liquid and pigment. Only exterior faces are sealed.
        x, y = np.meshgrid(np.arange(7)+.5, np.arange(5)+.5)
        bed = 4*np.sin(.57*x+.2*y) + 2*np.cos(.8*y-.36*x)
        water = np.maximum(0., 4.4+2.5*np.cos(.81*x)-1.8*np.sin(.67*y)-bed)
        pigment = water*(.06+.05*np.sin(.81*x+.15*y))
        dx, end = .2, .4
        paper = replace(FILM, capacity_ug_mm2=65., surface_diffusivity_mm2_s=1.1)

        # Connect all horizontal and vertical neighbours in a single edge list.
        # The ODE integrates both directions simultaneously, evaluating mobility
        # and donor concentration at each stage of an independent Runge–Kutta solve.
        cells = np.arange(bed.size).reshape(bed.shape)
        left = np.concatenate((cells[:,:-1].ravel(), cells[:-1,:].ravel()))
        right = np.concatenate((cells[:,1:].ravel(), cells[1:,:].ravel()))
        z = bed.ravel()
        sill = np.maximum(z[left], z[right])

        def rate(time, state):
            h, m = state.reshape(2, -1)
            level = z+h
            a, b = np.maximum(level[left]-sill, 0.), np.maximum(level[right]-sill, 0.)
            mobility = paper.surface_diffusivity_mm2_s*(a+b)/(2*paper.capacity_ug_mm2+a+b)
            flow = mobility*(a-b)/dx**2
            concentration = np.divide(m, h, out=np.zeros_like(m), where=h>0.)
            tracer = flow*np.where(flow>0., concentration[left], concentration[right])
            derivatives = np.zeros((2, bed.size))
            for field, flux in zip(derivatives, (flow, tracer)):
                np.add.at(field, left, -flux)
                np.add.at(field, right, flux)
            return derivatives.ravel()

        initial = np.concatenate((water.ravel(), pigment.ravel()))
        solution = solve_ivp(rate, (0., end), initial, method='DOP853', atol=5.e-13, rtol=3.e-11)
        self.assertTrue(solution.success, solution.message)
        target = solution.y[:,-1].reshape(2, *bed.shape)
        errors = []
        for dt in (.04, .02, .01, .005):
            sheet = PaintSheet(bed.shape, spacing_mm=dx, elevation_um=bed, paper=paper,
                               colourants=(PASSIVE,))
            sheet.add(water=water, pigment=pigment)
            for _ in range(round(end/dt)):
                sheet.step(dt)
            self.check_balance(sheet)
            state = np.stack((sheet.surface_water, sheet.surface_pigment[0]))
            errors.append(np.sqrt(np.mean((state-target)**2, axis=(1,2))))
        for coarse, fine in zip(errors, errors[1:]):
            self.assertTrue(np.all(fine < .56*coarse), (coarse, fine))
        self.assertLess(errors[-1][0], .002)   # water depth, µm
        self.assertLess(errors[-1][1], .00008) # pigment, µg/mm²

    def test_spatial_refinement_on_a_fully_flooded_smooth_bed(self):
        # A spatially uniform 15 µm film has continuum mobility 15/(10+15).
        # On the cosine bed its instantaneous rate is 0.6 times the bed Laplacian.
        errors = []
        for n in (16, 32, 64):
            dx = 1./n
            bed = 2.*np.cos(np.pi*(np.arange(n)+.5)*dx)
            sheet = PaintSheet((3,n), spacing_mm=dx, paper=FILM, colourants=(PASSIVE,),
                               elevation_um=np.tile(bed, (3,1)))
            sheet.add(water=15.)
            dt = .005*dx**2
            sheet.step(dt)
            rate = (sheet.surface_water[1]-15.)/dt
            errors.append(np.sqrt(np.mean((rate+.6*np.pi**2*bed)**2)))
        self.assertLess(errors[1], .55*errors[0])
        self.assertLess(errors[2], .55*errors[1])

    def test_dispersion_needs_connected_liquid_above_sill(self):
        sheet = make_sheet(np.tile([0., 10.], (4, 1)), paper=replace(FILM, surface_diffusivity_mm2_s=0.),
                           species=(replace(PASSIVE, surface_dispersion_mm2_s=.4),))
        sheet.add(water=[4., 2.], pigment=[[1., 0.]])
        sheet.step(1.e4)
        np.testing.assert_array_equal(sheet.surface_pigment[0,:,1], 0.)
        sheet.add(water=[8., 0.])
        sheet.step(4.)
        self.assertGreater(sheet.surface_pigment[0,:,1].min(), 0.)
        self.check_balance(sheet)

    def test_mask_blocks_discharge_and_pigment_from_the_high_side(self):
        bed = np.tile([15., 4., 0., -20.], (3,1))
        mask = np.tile([True, True, False, True], (3,1))
        colour = replace(PASSIVE, surface_dispersion_mm2_s=.3)
        sheet = make_sheet(bed, species=(colour,), surface_mask=mask)
        sheet.add(water=[12.,0.,0.,0.], pigment=[[1.,0.,0.,0.]])
        for _ in range(6):
            sheet.step(100.)
        np.testing.assert_array_equal(sheet.surface_water[:,2:], 0.)
        np.testing.assert_array_equal(sheet.surface_pigment[:,:,2:], 0.)
        self.assertGreater(sheet.surface_water[:,1].min(), 10.)
        self.check_balance(sheet)

    def test_even_wash_leaves_a_heavier_deposit_in_the_height_valley(self):
        bed = np.tile([12., 7., 0., 7., 12.], (3, 1))
        sheet = make_sheet(bed, paper=replace(FILM, evaporation_ug_mm2_s=.4))
        sheet.add(water=7., pigment=.35)
        for _ in range(120):
            sheet.step(.5)
        np.testing.assert_array_equal(sheet.surface_water, 0.)
        np.testing.assert_array_equal(sheet.surface_pigment, 0.)
        self.assertGreater(sheet.deposited[0,1,2], 2.*sheet.deposited[0,1,0])
        self.check_balance(sheet)

    def test_stiff_sharp_relief_conserves_a_passive_tracer(self):
        rng = np.random.default_rng(474)
        bed = rng.choice([-51., 0., 4., 5., 31., 80.], size=(17, 39))
        w = rng.exponential(scale=27.,size=bed.shape)*(rng.random(bed.shape)>.25)
        sheet = make_sheet(bed)
        sheet.add(water=w, pigment=.03*w)
        for dt in (1.e-4, 1., 100., 1.e6):
            sheet.step(dt)
            self.check_balance(sheet, tol=1.e-9)
            np.testing.assert_allclose(sheet.surface_pigment[0], .03*sheet.surface_water, atol=1.e-12)

    def test_closed_face_seals_trace_carrier_next_to_a_mobile_pool(self):
        # The second column starts dry and the pool to its right lies below
        # their common sill. A tiny incoming film can carry concentrated dye
        # left from evaporation. The closed face must transmit exactly zero.
        bed = np.tile([12., 8., 4., 1., -3., -5.], (3,1))
        sheet = make_sheet(bed, species=(PASSIVE, PASSIVE))
        water = np.tile([1.e-13, 0., 2., 6., 10., 3.], (3,1))
        tracer = np.zeros_like(water)
        tracer[:,0] = .1
        sheet.add(water=water, pigment=np.stack((tracer, .02*water)))
        sheet.step(80.)
        self.assertGreater(sheet.surface_water[:,1].min(), 0.)
        np.testing.assert_array_equal(sheet.surface_pigment[0,:,2:], 0.)
        self.check_balance(sheet)

    def test_almost_empty_donor_cannot_transfer_more_tracer_than_it_holds(self):
        sheet = make_sheet(np.tile([12., 4., 4.], (3,1)))
        sheet.add(water=[1.e-20, 14., 1.e-50], pigment=.05)
        sheet.step(100.)
        self.check_balance(sheet, tol=1.e-13)

    def test_outflow_correction_follows_the_transfers_downstream(self):
        # Split a nearly dry donor's inventory and propagate its reduced
        # supply to the two downstream cells previously counting on it.
        water = np.array([[0., 1.e-27, 0., 0., 0.]])
        flux = np.array([[-2.e-15, 1.e-14, 8.e-15, 5.e-15]])
        paint_transport._limit_relief_outflow(water, flux)
        self.assertGreater(-flux[0,0], 0.)
        self.assertTrue(np.all(flux[0,1:] > 0.))
        self.assertLessEqual(-flux[0,0]+flux[0,1], water[0,1])
        self.assertTrue(np.all(np.diff(flux[0,1:]) <= 0.))

    def test_retry_an_unresolved_interface_on_unmodified_water_and_pigment(self):
        bed = np.tile([20., -5., 8., 0.], (3, 1))
        sheet, halves = make_sheet(bed), make_sheet(bed)
        for m in (sheet, halves):
            m.add(water=[1.,4.,13.,3.], pigment=[[0.,4.,2.,1.]])
        original = paint_transport._relief_flux
        def retry_once(*args):
            if args[2] == 8.:
                return None
            return original(*args)
        with patch.object(paint_transport, '_relief_flux', side_effect=retry_once):
            sheet._sweep(0, 8.)
        for _ in range(2):
            halves._sweep(0, 4.)
        np.testing.assert_array_equal(sheet.surface_water, halves.surface_water)
        np.testing.assert_array_equal(sheet.surface_pigment, halves.surface_pigment)
