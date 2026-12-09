# SPDX-License-Identifier: MPL-2.0
"""Checks for empirical footprint and time-dependent multi-species brush supply."""
import csv
from pathlib import Path
import unittest

import numpy as np

from reference.paint_brush import BrushStroke, footprint_mm


class PaintBrushTest(unittest.TestCase):
    def test_reported_contact_tracks_the_sweep_and_clears_on_lift(self):
        shape, h = (80,150), .2
        points = [(0,12,7,0), (1,14,7,2), (2,20,7,2), (2.5,23,7,0),
                  (3,23,9,0), (4,23,12,1), (5,23,15,0)]
        brush = BrushStroke(shape,h,points,water_ug=350.,pigment_ug=[4.,3.])
        self.assertIsNone(brush.contact_footprint)
        brush.advance_to(1.60)
        water,_ = brush.advance_to(1.61)
        root,tail,width,drag = brush.contact_footprint
        expected_width,_,expected_drag = footprint_mm(2.)
        np.testing.assert_allclose(tail,[-1.,0.],atol=1.e-10)
        self.assertAlmostEqual(width,expected_width)
        self.assertAlmostEqual(drag,expected_drag)
        y,x = np.nonzero(water)
        centres = h*(np.column_stack((x,y))+.5)
        for point in (root,root+drag*tail):
            self.assertLess(np.linalg.norm(centres-point,axis=1).min(),1.5*h)
        root[:] = -999.
        self.assertGreater(brush.contact_footprint[0][0],0.)
        brush.advance_to(2.8)
        self.assertIsNone(brush.contact_footprint)
        self.assertFalse(brush.advance_to(2.9)[0].any())
        brush.advance_to(3.8)
        self.assertIsNotNone(brush.contact_footprint)
        brush.advance_to(5.)
        self.assertIsNone(brush.contact_footprint)

    def test_reserved_geometry(self):
        path = Path(__file__).resolve().parents[1] / "studies/reference/marks/brush-points.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        for index, name, depths, zero, scale, target in (
            (0, "width", (3, 6, 9, 12), 358, 166.5, .714),
            (1, "offset", (3, 6, 9, 12), 353, 287/.6, 1.132),
            (2, "chen_drag", (4, 8, 12), 410, 140., 1.650),
        ):
            errors = []
            for row in rows:
                depth = round(float(row["depth_cm"]) * 10)
                if row["measure"] == name and depth in depths:
                    observed = 10*(zero-np.mean(list(map(float, row["marker_y_px"].split()))))/scale
                    errors.append(footprint_mm(depth)[index]-observed)
            self.assertEqual(len(errors), len(depths))
            self.assertAlmostEqual(np.sqrt(np.mean(np.square(errors))), target, delta=.008)

    def test_move_dwell_lift_and_edge_have_analytic_dose(self):
        shape, h = (72, 120), .4
        # The stationary +x brush is exactly half on the sheet at y=0.
        for y, coverage in ((10., 1.), (0., .5), (-20., 0.)):
            path = [[1, 10, y, 4], [3, 33, y, 4], [5, 33, y, 4]]
            stroke = BrushStroke(shape, h, path, water_ug=3000, pigment_ug=[12, 27])
            water, colour = stroke.advance_to(6.)
            width = footprint_mm(4.)[0]
            # An even transverse quadrature at this width and spacing splits
            # the contact evenly on the sheet boundary.
            retained = np.exp(-coverage*(23+4)*width/(25*6))
            self.assertAlmostEqual(stroke.remaining_water_ug, 3000*retained, places=8)
            self.assertAlmostEqual(water.sum()*h*h, 3000*(1-retained), places=8)
            np.testing.assert_allclose(colour.sum(axis=(1, 2))*h*h, np.array([12, 27])*(1-retained),
                                       atol=1.e-12)
            np.testing.assert_allclose(stroke.remaining_pigment_ug, np.array([12, 27])*retained)
        air = BrushStroke(shape, h, [[1, 13, 4, 0], [50, 39, 7, 0]], water_ug=120, pigment_ug=[3])
        self.assertFalse(air.advance_to(80.)[0].any())
        self.assertEqual(air.remaining_water_ug, 120)

    def test_chunking_and_identical_resampled_path(self):
        shape, h = (72, 120), .4
        path = np.array([[1., 10., 16., 2.], [3., 32., 15., 5.], [5., 17., 14., 3.],
                         [7., 14., 17., 0.], [9., 31., 11., 0.], [13., 30., 12., 3.]])
        expanded = np.empty((len(path)*2-1, 4))
        expanded[::2] = path
        expanded[1::2] = (path[1:]+path[:-1])*.5
        texture = np.random.default_rng(73).uniform(0., 1., size=shape)
        elevation = np.broadcast_to(3.*np.sin(.2*np.arange(shape[1])), shape)
        options = dict(water_ug=1200, pigment_ug=[40., 16.], full_water_ug=2000,
                       paper_contact=texture, elevation_um=elevation)
        one = BrushStroke(shape, h, path, **options)
        many = BrushStroke(shape, h, expanded, **options)
        water, pigments = one.advance_to(14.)
        many_water, many_pigments = many.advance_to(.25)
        for end in np.linspace(.25, 14., 76):
            dw, dp = many.advance_to(end)
            many_water += dw
            many_pigments += dp
        np.testing.assert_allclose(water, many_water, atol=1.e-12)
        np.testing.assert_allclose(pigments, many_pigments, atol=5.e-14)
        np.testing.assert_allclose(many.remaining_water_ug, one.remaining_water_ug, atol=1.e-10)
        self.assertAlmostEqual(water.sum()*h*h+one.remaining_water_ug, 1200., places=9)
        np.testing.assert_allclose(pigments.sum(axis=(1, 2))*h*h+one.remaining_pigment_ug, [40., 16.])

    def test_parabolic_footprint_centroid_and_second_moments(self):
        depth = 6.
        x_handle, y_handle = 26.237, 15.313
        width, offset, drag = footprint_mm(depth)
        centre = np.array([x_handle-offset-.4*drag, y_handle])
        deviation = np.array([drag*np.sqrt(12/175), width/np.sqrt(20)])
        errors = []
        for h in (1., .5, .25):
            shape = (round(30/h), round(40/h))
            path = [[0, x_handle, y_handle, depth], [.3, x_handle, y_handle, depth]]
            stroke = BrushStroke(shape, h, path, water_ug=1000., pigment_ug=[])
            water, _ = stroke.advance_to(.3)
            y, x = (np.indices(shape)+.5)*h
            mean = np.array([(water*v).sum()/water.sum() for v in (x, y)])
            std = np.array([np.sqrt((water*(v-m)**2).sum()/water.sum()) for v, m in zip((x,y), mean)])
            errors.append(max(np.abs(mean-centre).max(), np.abs(std-deviation).max()))
        self.assertLess(errors[2], .004)
        self.assertLess(errors[2], errors[1])
        self.assertLess(errors[1], errors[0])

    def test_sparse_contact_gate_leaves_low_areas_clean(self):
        shape = (36, 90)
        paper = np.zeros(shape)
        paper[:, ::3] = 1.
        path = [[0, 5, 9, 2], [2, 32, 9, 2]]
        brush = BrushStroke(shape, .5, path, water_ug=150, full_water_ug=1500, pigment_ug=[7],
                            paper_contact=paper)
        water, _ = brush.advance_to(3.)
        self.assertGreater(water.max(), 0.)
        self.assertFalse(water[paper == 0].any())
        self.assertAlmostEqual(water.sum()*.25 + brush.remaining_water_ug, 150., places=10)

    def test_partial_brush_reaches_shallow_hollow_until_depleted(self):
        # A stationary, symmetric footprint straddles the 1 µm step. Ratios
        # across its centre line isolate the effect of local bristle support.
        shape, h = (64, 80), .125
        bed = np.full(shape, .5)
        bed[:32] = -.5
        path = [[0, 7, 4, 2], [.1, 7, 4, 2]]

        def dose(height, fill):
            brush = BrushStroke(shape, h, path, elevation_um=height, water_ug=100*fill,
                                full_water_ug=100, pigment_ug=[2*fill])
            water, colour = brush.advance_to(.1)
            self.assertAlmostEqual(water.sum()*h*h + brush.remaining_water_ug, 100*fill)
            np.testing.assert_allclose(colour[0], .02*water)
            return water

        damp = dose(bed, .55)
        # A thin trace should carry appreciable pigment on this shallow step.
        valley_to_crest = damp[:32].sum() / damp[32:].sum()
        self.assertGreater(valley_to_crest, .8)
        self.assertLess(valley_to_crest, 1.)
        dry = dose(bed, .10)
        self.assertEqual(dry[:32].sum(), 0.)
        self.assertGreater(dry[32:].sum(), 0.)
        # Neither a different elevation datum nor a remote ridge can change
        # the dose where the brush is touching the page.
        raised = bed + 70.
        raised[:4] += 100.
        np.testing.assert_allclose(dose(raised, .55), damp, rtol=1e-12, atol=1e-12)
