# SPDX-License-Identifier: MPL-2.0
"""Check that the film resolves the expanding drop on the native HD grid."""
import unittest

import numpy as np

from .render import DROP_CENTRE_MM, PAPER, advance_drop, water_dose
from reference.paint_transport import PaintSheet


class GradientDropTest(unittest.TestCase):
    def test_round_front_and_time_refinement_on_level_paper(self):
        ppm = 15
        half_width = 8
        cx, cy = DROP_CENTRE_MM
        box = tuple(round(mm*ppm) for mm in (cx-half_width, cy-half_width,
                                              cx+half_width, cy+half_width))
        dose = water_dose(box, ppm)
        trial = PaintSheet(dose.shape, spacing_mm=1/ppm, paper=PAPER)
        finer = PaintSheet(dose.shape, spacing_mm=1/ppm, paper=PAPER)
        for sheet in (trial, finer):
            sheet.add(water=dose)
        for i in range(8):
            advance_drop(trial, i/8, 1/8)
        for _ in range(80):
            finer.step(.0125)

        # An isotropic flat sheet must spread equally along grid axes and
        # diagonals. A single large solve per film interval makes a square.
        coords = (np.arange(dose.shape[0])+.5)/ppm - half_width
        x, y = np.meshgrid(coords, coords)
        radius = np.hypot(x,y)
        direction = np.cos(4*np.arctan2(y,x))
        wet = trial.surface_water + trial.pore_water > 5.
        on_axis = radius[wet & (direction > .98)].max()
        on_diagonal = radius[wet & (direction < -.98)].max()
        self.assertLess(abs(on_axis-on_diagonal), 1/ppm)

        finer_wet = finer.surface_water + finer.pore_water > 5.
        equivalent_radii = np.sqrt(np.array([wet.sum(), finer_wet.sum()])/np.pi)/ppm
        self.assertLess(abs(equivalent_radii[0]-equivalent_radii[1]), .5/ppm)
