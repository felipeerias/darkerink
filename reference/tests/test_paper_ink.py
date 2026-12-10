# SPDX-License-Identifier: MPL-2.0
"""Water, tracer and wet/dry limits of the shared strip and drop reference."""
import unittest

import numpy as np

from reference.transport.ink_sheet import InkSheet
from reference.transport.solute import _transport_inventory


def sheet(shape=(9,11), **options):
    settings = dict(spacing_mm=.25, capacity_ug_mm2=40., diffusivity_mm2_s=.7,
                    surface_diffusivity_mm2_s=.9, evaporation_ug_mm2_s=0.,
                    capture_per_s=0., release_per_s=0.)
    return InkSheet(shape, **(settings | options))


class PaperInkTest(unittest.TestCase):
    def test_passive_tracer_preserves_concentration_through_pool_and_dry_front(self):
        line = sheet()
        load = np.zeros(line.water.shape)
        load[2:5,3:8] = 150.
        line.add(water=load, mobile=.12*load)
        for _ in range(16):
            line.step(.25)
            self.assertGreaterEqual(line.water.min(),0.)
            self.assertGreaterEqual(line.mobile.min(),0.)
            np.testing.assert_allclose(line.mobile,.12*line.water,atol=2e-13)
        self.assertLess(max(abs(x) for x in line.balance().values()),1.e-10)

    def test_tracer_cross_section_matches_the_existing_strip_transport(self):
        line = sheet()
        water = np.tile([0.,12.,14.,32.,78.,50.,4.,3.,0.,0.,0.],(9,1))
        dye = water*np.linspace(.1,.8,11)
        line.add(water=water,mobile=dye)
        before_w = water.copy()
        line._sweep(line.water,line.mobile,line._faces[0],.03)
        # Recover the same sealed row's integrated water transfers from
        # successive local budgets, independently of the planar face solve.
        flux = np.cumsum(before_w[0]-line.water[0])[:-1]
        expected, _, _ = _transport_inventory(dye[0], line.water[0], np.maximum(flux,0.), np.maximum(-flux,0.))
        np.testing.assert_allclose(line.mobile[0],expected,atol=1.e-12)

    def test_wet_exchange_and_exhaustive_drydown(self):
        line=sheet(capture_per_s=.21,release_per_s=.09)
        line.add(water=40.,mobile=2.,deposited=1.)
        line.step(3.)
        mobile = .9+(2.-.9)*np.exp(-.30*3.)
        np.testing.assert_allclose(line.mobile,mobile,atol=2e-14)
        line.evaporation_ug_mm2_s=2.
        line.step(45.)
        np.testing.assert_array_equal(line.water,0.)
        np.testing.assert_array_equal(line.mobile,0.)
        np.testing.assert_allclose(line.deposited,3.)
        line.evaporation_ug_mm2_s=0.
        line.add(water=40.)
        line.step(1.)
        np.testing.assert_allclose(line.mobile,.9*(1.-np.exp(-.30)),atol=2e-14)
        self.assertLess(max(abs(x) for x in line.balance().values()),1e-10)

    def test_radial_porous_medium_solution_under_refinement(self):
        d=.4
        errors=[]
        for h, dt in ((.15,.02),(.075,.01)):
            n=round(6/h)
            x=(np.arange(n)+.5)*h-3.
            r2=x*x+(x*x)[:,None]
            def exact(t):
                return np.maximum(0.,.5/np.sqrt(t)-r2/(16.*d*t))
            line=sheet((n,n),spacing_mm=h, capacity_ug_mm2=1., diffusivity_mm2_s=d)
            line.add(water=exact(1.))
            for _ in range(round(1/dt)):
                line.step(dt)
            errors.append(np.sum(abs(line.water-exact(2.)))*h*h)
        self.assertLess(errors[1], .8*errors[0])
        self.assertLess(errors[1], .02)

    def test_bad_dose_is_atomic(self):
        line=sheet()
        with self.assertRaises(ValueError):
            line.add(water=1.,mobile=np.nan)
        self.assertEqual(line.supplied_water_ug,0.)
        self.assertEqual(line.water.max(),0.)

    def test_dose_from_current_inventory_and_evaporation_above_bath(self):
        line = sheet(evaporation_ug_mm2_s=2.)
        line.add(water=1.)
        line.add(water=line.water, mobile=line.water)
        line.step(1., exposed_rows=slice(1, None))
        np.testing.assert_array_equal(line.water[0], 2.)
        np.testing.assert_array_equal(line.mobile[0], 1.)
        self.assertTrue(np.all(line.water[1:] < 2.))
        self.assertTrue(np.all(line.deposited[1:] > 0.))
        self.assertLess(max(map(abs, line.balance().values())), 1.e-12)
