# SPDX-License-Identifier: MPL-2.0
"""Limiting cases and measurements for the scene's spectral observation model."""
import unittest

import numpy as np

from reference.optics.reflectance import dry_spectrum, finite_layer, paper_spectrum, render_srgb, spectrum_srgb


class PaintOpticsTest(unittest.TestCase):
    def test_beer_and_nonabsorbing_backed_layers(self):
        thickness = np.array([0., .09, 2., 20.])
        backing = .72
        np.testing.assert_allclose(finite_layer(thickness, 0., backing), backing * np.exp(-2 * thickness))
        expected = (backing + thickness * (1 - backing)) / (1 + thickness * (1 - backing))
        np.testing.assert_allclose(finite_layer(0., thickness, backing), expected)
        np.testing.assert_allclose(finite_layer(0., thickness, 1.), 1.)
        np.testing.assert_array_equal(dry_spectrum({}), paper_spectrum())

    def test_optical_depth_composition_and_glaze_order(self):
        premix = {"permanent_carmin": .3, "ultramarine": .7}
        split = {name: .5 * q for name, q in premix.items()}
        np.testing.assert_allclose(dry_spectrum([split, split]), dry_spectrum(premix), atol=1e-13)
        top = {"permanent_carmin": .3}
        bottom = {"ultramarine": .7}
        self.assertGreater(np.max(abs(dry_spectrum([bottom, top]) - dry_spectrum([top, bottom]))), .01)

    def test_d65_conversion_and_load_units(self):
        levels = np.stack([np.zeros(31), np.ones(31), np.full(31, .18)])
        expected = np.array([[0, 0, 0], [255, 255, 255], [118, 118, 118]])
        np.testing.assert_array_equal(spectrum_srgb(levels), expected)
        fields = {"carbon": np.array([[0., .5], [1., .2]]), "ultramarine": .2}
        rgb = render_srgb(fields, substrate=.86)
        self.assertEqual(rgb.shape, (2, 2, 3))
        self.assertEqual(rgb.dtype, np.uint8)
        scaled = {paint: amount * 3 for paint, amount in fields.items()}
        np.testing.assert_array_equal(rgb, render_srgb(scaled, mass_scale_ug_mm2=3., substrate=.86))

    def test_spatial_backing_and_invalid_fields(self):
        backing = np.array([[.4, .7], [.8, .9]])[..., None]
        spectrum = dry_spectrum({"carbon": np.zeros((2, 2))}, substrate=backing)
        np.testing.assert_allclose(spectrum, np.broadcast_to(backing, (2, 2, 31)))
        with self.assertRaises(ValueError):
            render_srgb({"carbon": np.nan})
        with self.assertRaises(ValueError):
            render_srgb({"carbon": -.01})
        with self.assertRaises(ValueError):
            render_srgb({"unknown": 1.})
        with self.assertRaises(ValueError):
            render_srgb({}, substrate=[.8, .7])
        with self.assertRaises(ValueError):
            render_srgb({}, mass_scale_ug_mm2=0.)

    def test_reserved_carbon_lightness_on_polyester(self):
        # Wada & Aoki Fig. 4. The fit used 25 and 100%; 70% is evaluated here.
        substrate = ((96.25 + 16) / 116)**3
        levels = np.array([.25, .70, 1.])
        spectrum = dry_spectrum({"carbon": levels}, substrate=substrate)
        lightness = 116 * np.cbrt(spectrum[:, 0]) - 16
        np.testing.assert_allclose(lightness[[0, -1]], [64.646, 33.737], atol=.001)
        self.assertAlmostEqual(lightness[1] - 39.596, -1.2523, places=3)


if __name__ == "__main__":
    unittest.main()
