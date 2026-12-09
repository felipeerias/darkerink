# SPDX-License-Identifier: MPL-2.0
"""Infer horizontal moisture diffusivity from early sectional uptake profiles.

Bruce & Klute (1956), doi:10.2136/sssaj1956.03615995002000040004x.
The similarity solution assumes a dry, semi-infinite domain with a saturated
inlet and negligible water loss. Its constitutive law can also be evolved on
a finite strip, where the same similarity solution eventually ceases to apply.
"""

import numpy as np
from scipy.interpolate import PPoly
from scipy.optimize import least_squares


class SimilarityLaw:
    """Piecewise linear inverse wetting profile at six fixed saturation levels."""

    saturation_knots = np.linspace(0., 1., 6)

    def __init__(self, eta_mm_sqrt_s):
        s = self.saturation_knots
        eta = np.asarray(eta_mm_sqrt_s, dtype=float).copy()
        if (eta.shape != s.shape or not np.all(np.isfinite(eta)) or eta[-1] != 0.
                or np.any(np.diff(eta) >= 0.)):
            raise ValueError("Expected six decreasing similarity coordinates ending at zero")
        self.eta_mm_sqrt_s = eta

        # η = x / sqrt(t). Its slope depends on the saturation interval.
        slope = np.diff(eta) / np.diff(s)
        coordinate = PPoly(np.vstack((slope, eta[:-1])), s)
        area = coordinate.antiderivative()
        # D(S) = −η'(S)/2 * ∫₀ˢ η(v)dv. Multiplication operates on each
        # interval's polynomial, retaining any physical jump in diffusivity.
        self._diffusivity = PPoly(-.5 * slope * area.c, s)
        self._transport = self._diffusivity.antiderivative()
        self.integrated_diffusivity_mm2_s = float(self._transport(1.))

        # Integrate S(η) explicitly to get the water in each measured section.
        forward = PPoly(np.vstack((1 / slope[::-1], s[:0:-1])), eta[::-1])
        self._uptake = forward.antiderivative()

    def potential(self, saturation):
        """Dimensionless transport potential for WaterStrip."""
        return self._transport(np.clip(saturation, 0., 1.)) / self.integrated_diffusivity_mm2_s

    def diffusivity(self, saturation):
        """Dimensional local diffusivity in mm²/s, right-continuous at knots."""
        return self._diffusivity(np.clip(saturation, 0., 1.))

    def section_means(self, time_s, left_mm, right_mm):
        """Exact section averages of the semi-infinite similarity solution."""
        left, right = np.asarray(left_mm), np.asarray(right_mm)
        if not np.isfinite(time_s) or time_s <= 0 or not np.all((left >= 0.) & (right > left)):
            raise ValueError("Expected positive time and valid section bounds")
        root_time = np.sqrt(time_s)
        # Ahead of the finite observed front the moisture integral is constant.
        front = self.eta_mm_sqrt_s[0]
        integral_left = self._uptake(np.minimum(left / root_time, front))
        integral_right = self._uptake(np.minimum(right / root_time, front))
        return (integral_right - integral_left) * root_time / (right - left)


def fit_similarity(train):
    """Fit five positive knot spacings, weighting each supplied time equally."""
    if not train or any(len(rows) == 0 for rows in train.values()):
        raise ValueError("Expected measured sections at each training time")

    def law(spacings):
        eta = np.r_[np.cumsum(spacings[::-1])[::-1], 0.]
        return SimilarityLaw(eta)

    def residual(spacings):
        model = law(spacings)
        errors = []
        for t, rows in train.items():
            predicted = model.section_means(t, rows["x_left_mm"], rows["x_right_mm"])
            errors.extend((predicted - rows["saturation_fraction"]) / np.sqrt(len(rows)))
        return np.asarray(errors)

    # A linear ramp contains half its front length in equivalent filled water.
    filled_lengths = [np.dot(rows["saturation_fraction"], rows["x_right_mm"] - rows["x_left_mm"])
                      / np.sqrt(t) for t, rows in train.items()]
    front_guess = 2 * np.mean(filled_lengths)
    if not np.isfinite(front_guess) or front_guess <= 0:
        raise ValueError("The supplied profiles must contain a measurable amount of water")
    fit = least_squares(residual, np.full(5, front_guess / 5), bounds=(1e-8 * front_guess, np.inf))
    if not fit.success or fit.active_mask.any():
        raise RuntimeError("Similarity fit failed or collapsed a saturation interval")
    return law(fit.x)
