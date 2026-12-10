# SPDX-License-Identifier: MPL-2.0
"""Independent concentration, material history and transport checks for the painting sheet."""
from dataclasses import replace
import unittest

import numpy as np
from scipy.integrate import solve_ivp
from scipy.linalg import expm

from reference.transport.sheet import Colourant, PaintSheet, Paper


STILL = Paper(capacity_ug_mm2=10., pore_diffusivity_mm2_s=0., surface_diffusivity_mm2_s=0.,
              infiltration_per_s=0., evaporation_ug_mm2_s=0.)
PASSIVE = Colourant(capture_per_s=0.)


def film(shape=(4, 7), *, paper=STILL, species=(PASSIVE,), spacing=1., **kwargs):
    return PaintSheet(shape, spacing_mm=spacing, paper=paper, colourants=species, **kwargs)


class PaintTransportTest(unittest.TestCase):
    def assertBalanced(self, sheet, atol=2.e-9):
        self.assertLessEqual(abs(sheet.balance()["water_error_ug"]), atol)
        np.testing.assert_allclose(sheet.balance()["pigment_error_ug"], 0., atol=atol)
        self.assertTrue(all(np.min(f) >= -1.e-13 for f in (sheet.surface_water, sheet.pore_water,
                            sheet.surface_pigment, sheet.pore_pigment, sheet.deposited)))

    def test_infiltration_and_interfacial_filtration(self):
        # Unequal pools, exactly equal pools, saturated and dry limits.
        for surface, pore in ((7., 5.), (4., 6.), (2., 1.), (3., 10.), (0., 6.)):
            sheet = film(paper=replace(STILL, infiltration_per_s=.4),
                         species=(PASSIVE, replace(PASSIVE, passage=.3)))
            sheet.add(water=surface, pigment=np.array([.7, .2])*surface)
            sheet.add(water=pore, layer="pore")
            sheet.step(3.7)
            expected = solve_ivp(lambda t, y: .4*(surface-y)*(1.-(pore+y)/10.), (0., 3.7), [0.],
                                 rtol=1.e-12, atol=1.e-13).y[0, -1]
            np.testing.assert_allclose(sheet.pore_water, pore+expected, atol=1.e-11)
            np.testing.assert_allclose(sheet.surface_pigment[0], .7*(surface-expected), atol=1.e-11)
            np.testing.assert_allclose(sheet.pore_pigment[1], .2*.3*expected, atol=1.e-11)
            np.testing.assert_allclose(sheet.deposited[1], .2*.7*expected, atol=1.e-11)
            np.testing.assert_array_equal(sheet.pore_deposit, 0.)
            self.assertBalanced(sheet)

    def test_capture_and_rewet_are_a_three_compartment_reaction(self):
        capture, release = .31, .17
        sheet = film(species=(Colourant(capture_per_s=capture, release_per_s=release),))
        sheet.add(water=2., pigment=.3)
        sheet.add(layer="pore", water=3., pigment=.7)
        sheet.add(layer="deposit", pigment=1.9)
        # Effective release at 50% saturation, partitioned by relative water load.
        b = release*.5
        generator = np.array([[-capture, 0., .4*b], [0., -capture, .6*b], [capture, capture, -b]])
        expected = expm(3.5*generator) @ [.3, .7, 1.9]
        sheet.step(3.5)
        for value, check in zip((sheet.surface_pigment, sheet.pore_pigment, sheet.deposited), expected):
            np.testing.assert_allclose(value, check, atol=1.e-13)
        np.testing.assert_allclose(sheet.deposit_survival, np.exp(-3.5*b))
        self.assertTrue(np.all(sheet.deposited >= 1.9*sheet.deposit_survival))
        self.assertBalanced(sheet)

    def test_pore_deposit_distinguishes_equal_surface_and_pore_doses_through_drying(self):
        sheet = film(paper=replace(STILL, evaporation_ug_mm2_s=.7),
                     species=(Colourant(.2, 0.), Colourant(.2, 0.)))
        sheet.add(water=2., pigment=[3., 0.])
        sheet.add(layer="pore", water=2., pigment=[0., 3.])
        sheet.step(.5)
        self.assertGreater(sheet.pore_deposit[1].min(), 0.)
        np.testing.assert_allclose(sheet.deposited[0], sheet.deposited[1])
        np.testing.assert_array_equal(sheet.pore_deposit[0], 0.)
        np.testing.assert_allclose(sheet.pore_deposit[1], sheet.deposited[1])
        sheet.step(30.)
        np.testing.assert_allclose(sheet.deposited, 3.)
        np.testing.assert_array_equal(sheet.pore_deposit[0], 0.)
        np.testing.assert_allclose(sheet.pore_deposit[1], 3.)
        self.assertBalanced(sheet)

    def test_released_and_recaptured_depth_tracer_matches_four_compartment_solution(self):
        for b in (.17, .31):
            a = .31
            sheet = film(species=(Colourant(capture_per_s=a, release_per_s=b/.5),))
            sheet.add(water=2., pigment=.3)
            sheet.add(layer="pore", water=3., pigment=.7)
            sheet.add(layer="deposit", pigment=.8)
            # Independent Markov system with a bound state for each last carrier.
            generator = np.array([[-a, 0., .4*b, .4*b], [0., -a, .6*b, .6*b],
                                  [a, 0., -b, 0.], [0., a, 0., -b]])
            expected = np.array([.3, .7, .8, 0.])
            for dt in (.01, 3., 100.):
                expected = expm(dt*generator) @ expected
                sheet.step(dt)
                result = (sheet.surface_pigment, sheet.pore_pigment,
                          sheet.deposited-sheet.pore_deposit, sheet.pore_deposit)
                for field, target in zip(result, expected):
                    np.testing.assert_allclose(field, target, atol=2.e-13)
                self.assertTrue(np.all((sheet.pore_deposit >= 0.) & (sheet.pore_deposit <= sheet.deposited)))
                self.assertBalanced(sheet)

    def test_loading_distributions_and_pinned_boundary(self):
        n = 17
        yy, xx = np.indices((n, n))
        wet = (xx-8)**2+(yy-8)**2 < 4**2
        prop = replace(STILL, surface_diffusivity_mm2_s=2., pore_diffusivity_mm2_s=.12)
        sheet = film((n, n), paper=prop, surface_mask=wet)
        inside = np.where((xx == 8) & (yy == 8), 8., 0.)
        sheet.add(water=inside, pigment=.11*inside)
        sheet.add(water=8.*wet, pigment=.11*8.*wet, layer="pore")
        for _ in range(20):
            sheet.step(.4)
        np.testing.assert_array_equal(sheet.surface_water[~wet], 0.)
        self.assertGreater(np.sum(sheet.pore_water[~wet]), 0.)
        np.testing.assert_allclose(sheet.surface_pigment[0], .11*sheet.surface_water, atol=1.e-13)
        np.testing.assert_allclose(sheet.pore_pigment[0], .11*sheet.pore_water, atol=1.e-13)
        self.assertBalanced(sheet)

    def test_surface_dispersion_converges_to_neumann_diffusion(self):
        # Uniform 1D film, initial cos(pi*x) on [0,1] and D=.3. The second
        # species stays at uniform concentration under the same dispersive law.
        def error(n, dt):
            x = (np.arange(n)+.5)/n
            species = replace(PASSIVE, surface_dispersion_mm2_s=.3)
            sheet = film((3, n), spacing=1./n, species=(species, species))
            initial = np.broadcast_to(1.+.5*np.cos(np.pi*x), (3, n))
            sheet.add(water=2., pigment=np.stack([initial, np.ones_like(initial)]))
            for _ in range(round(.2/dt)):
                sheet.step(dt)
            prediction = 1.+.5*np.exp(-.3*np.pi**2*.2)*np.cos(np.pi*x)
            np.testing.assert_allclose(sheet.surface_pigment[1], 1., atol=1.e-12)
            self.assertBalanced(sheet)
            return np.max(np.abs(sheet.surface_pigment[0][1]-prediction))
        self.assertLess(error(24, .001), .45*error(12, .001))
        self.assertLess(error(80, .01), .58*error(80, .02))

    def test_pore_spreading_with_two_species_matches_barenblatt(self):
        errors = []
        for h, dt in ((.15, .02), (.075, .01)):
            n = round(6/h)
            x = (np.arange(n)+.5)*h-3.
            r2 = x*x+(x*x)[:, None]
            def exact(t):
                return np.maximum(0., .5/np.sqrt(t)-r2/(16.*.4*t))
            sheet = film((n, n), spacing=h, species=(PASSIVE, PASSIVE),
                         paper=replace(STILL, capacity_ug_mm2=1., pore_diffusivity_mm2_s=.4))
            wet = exact(1.)
            sheet.add(water=wet, pigment=np.stack([.31*wet, .73*wet]), layer="pore")
            for _ in range(round(1./dt)):
                sheet.step(dt)
            for mass, fraction in zip(sheet.pore_pigment, (.31, .73)):
                np.testing.assert_allclose(mass, fraction*sheet.pore_water, atol=8.e-13)
            errors.append(h*h*np.sum(abs(sheet.pore_water-exact(2.))))
            self.assertBalanced(sheet)
        self.assertLess(errors[1], .8*errors[0])
        self.assertLess(errors[1], .02)

    def test_evaporation_drying_bath_and_atomic_invalid_dose(self):
        sheet = film(paper=replace(STILL, evaporation_ug_mm2_s=2.))
        sheet.add(water=2., pigment=.2)
        sheet.add(water=4., pigment=.4, layer="pore")
        sheet.add(water=sheet.surface_water, pigment=sheet.surface_pigment)
        with self.assertRaises(ValueError):
            sheet.add(water=10., pigment=.1, layer="pore")
        sheet.step(3., exposed_rows=slice(1, None))
        np.testing.assert_array_equal(sheet.surface_water[0], 4.)
        np.testing.assert_array_equal(sheet.surface_water[1:], 0.)
        np.testing.assert_allclose(sheet.pore_water[1:], (2.-1./np.sqrt(10.))**2)
        np.testing.assert_allclose(sheet.deposited[0, 1:], .4)
        sheet.immerse(slice(0, 1), [.2])
        self.assertEqual(sheet.surface_water[0, 0], 0.)
        self.assertEqual(sheet.pore_water[0, 0], 10.)
        self.assertEqual(sheet.pore_pigment[0, 0, 0], 2.)
        sheet.step(30.)
        for f in (sheet.surface_water, sheet.pore_water, sheet.surface_pigment, sheet.pore_pigment):
            np.testing.assert_array_equal(f, 0.)
        np.testing.assert_allclose(sheet.deposited[0, 0], 2.)
        np.testing.assert_allclose(sheet.deposited[0, 1:], .8)
        self.assertBalanced(sheet)

    def test_pickup_is_limited_to_the_local_surface_suspension(self):
        sheet = film(species=(PASSIVE, PASSIVE))
        sheet.add(water=4., pigment=[1., .5])
        sheet.add(water=3., pigment=[.4, .1], layer="pore")
        sheet.add(pigment=[.7, .11], layer="deposit")
        demand = np.zeros(sheet.shape)
        demand[0, :] = 8.
        demand[1, :] = .4
        removed, pigment = sheet.lift(demand)
        np.testing.assert_array_equal(removed, np.minimum(demand, 4.))
        for f, c in zip(pigment, [.25, .125]):
            np.testing.assert_allclose(f, c*removed)
        np.testing.assert_array_equal(sheet.pore_water, 3.)
        np.testing.assert_array_equal(sheet.pore_pigment[0], .4)
        np.testing.assert_array_equal(sheet.deposited[1], .11)
        np.testing.assert_allclose(sheet.lifted_pigment_ug, [.25*removed.sum(), .125*removed.sum()])
        self.assertBalanced(sheet)
