# SPDX-License-Identifier: MPL-2.0
import unittest
from dataclasses import replace

import numpy as np
from scipy.ndimage import label

from reference.cases.painting.wash_research import CaptureBandSheet, PAPER, PIGMENT, RADIUS, SPAN, quadrant, water_pattern


class WashResearchControls(unittest.TestCase):
    def test_masks_change_connectivity_at_matched_inventory_and_source(self):
        for spacing in (.9375, .625):
            radius = quadrant(SPAN, spacing)
            for name, expected in (("grid", .36), ("islands", .0225)):
                mask = water_pattern(radius.shape, spacing, name)
                self.assertAlmostEqual(mask.mean(), .36)
                self.assertTrue(mask[radius <= RADIUS].all())
                components, _ = label(mask)
                self.assertAlmostEqual(np.mean(components == components[0, 0]), expected)

    def test_band_binds_only_local_surface_pigment_and_conserves_species(self):
        paper = replace(PAPER, surface_diffusivity_mm2_s=0., pore_diffusivity_mm2_s=0.,
                        infiltration_per_s=0., evaporation_ug_mm2_s=0.)
        rate = np.array([[0., 2.], [1., .1]])
        sheet = CaptureBandSheet(rate.shape, spacing_mm=.5, paper=paper, band_rate=rate,
                                 colourants=[replace(PIGMENT, capture_per_s=0., surface_dispersion_mm2_s=0.)])
        sheet.add(water=1., pigment=3.)
        sheet.add(layer="pore", water=1., pigment=2.)
        sheet.step(.5)
        expected = 3.*(-np.expm1(-rate*.5))
        np.testing.assert_allclose(sheet.deposited[0], expected)
        np.testing.assert_allclose(sheet.surface_pigment[0], 3.-expected)
        np.testing.assert_allclose(sheet.pore_pigment[0], 2.)
        self.assertAlmostEqual(sheet.pore_deposit.sum(), 0.)
        self.assertAlmostEqual(sheet.band_total_ug, .25*expected.sum())
        np.testing.assert_allclose(sheet.balance()["pigment_error_ug"], 0., atol=1e-12)
