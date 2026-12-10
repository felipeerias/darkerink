# SPDX-License-Identifier: MPL-2.0
"""Check a moisture-only classifier against observed visible surface-water stages."""
from pathlib import Path

import numpy as np


def fit_threshold(mass, film):
    values = np.unique(mass)
    thresholds = np.r_[-np.inf, (values[:-1]+values[1:])/2, np.inf]
    errors = (thresholds[:, None] <= mass) != film
    loss = (errors[:, film].mean(axis=1) + errors[:, ~film].mean(axis=1))/2
    winners = thresholds[np.isclose(loss, loss.min())]
    return winners[len(winners)//2]


def fresnel(degrees):
    # Unpolarised light arriving from air at a smooth water surface.
    theta = np.radians(degrees)
    n = 1.333
    a = np.cos(theta)
    b = np.sqrt(1.-(np.sin(theta)/n)**2)
    return .5 * (((a-n*b)/(a+n*b))**2 + ((n*a-b)/(n*a+b))**2)


if __name__ == "__main__":
    data = np.genfromtxt(Path(__file__).with_name("surface-stages.csv"), delimiter=",",
                         names=True, dtype=None, encoding="utf8")
    film = data["stage"] != "III"
    mass = data["water_mass_per_paper_mass"]
    predicted = np.zeros_like(film)
    for curve in np.unique(data["curve"]):
        test = data["curve"] == curve
        threshold = fit_threshold(mass[~test], film[~test])
        predicted[test] = mass[test] >= threshold
        print(curve, "threshold", round(threshold, 4), "correct", sum(predicted[test]==film[test]), "/ 3")
    for present in [True, False]:
        selected = film == present
        print("Visible surface water", present, "correct", sum(predicted[selected]==present), "/", sum(selected))
    for angle in [0, 45, 60, 75]:
        print(angle, "degrees:", round(100*fresnel(angle), 2), "%")
