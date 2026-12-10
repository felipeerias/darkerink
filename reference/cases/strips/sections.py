# SPDX-License-Identifier: MPL-2.0
"""Predict and score gravimetric section means in a supplied strip."""

import numpy as np
from scipy.optimize import minimize_scalar

from reference.transport.water import WaterStrip


def section_means(saturation, length_mm, left_mm, right_mm):
    """Integrate cell averages over arbitrarily placed physical section boundaries."""
    left = np.asarray(left_mm)
    right = np.asarray(right_mm)
    if not np.all((0 <= left) & (left < right) & (right <= length_mm)):
        raise ValueError("Each section must lie inside the strip and have positive length")
    edges = np.linspace(0, length_mm, len(saturation) + 1)
    integral = np.r_[0., np.cumsum(saturation) * length_mm / len(saturation)]
    return (np.interp(right, edges, integral) - np.interp(left, edges, integral)) / (right - left)


def predict_sections(groups, paper, cells, steps, *, potential=None, initial_saturation=0.,
                     inlet_saturation=1., length_mm=100., width_mm=8.):
    # Only fractional saturation is scored. Short uptake from a maintained
    # reservoir is approximated with zero surface loss.
    if not 0 <= initial_saturation < 1:
        raise ValueError("Initial saturation must be in [0, 1) for the apparent-saturation comparison")
    strip = WaterStrip(paper, length_mm=length_mm, width_mm=width_mm, cells=cells, potential=potential,
                       initial_saturation=initial_saturation, inlet_saturation=inlet_saturation)
    predictions = {}
    for time_s, group in sorted(groups.items()):
        strip.advance_to(time_s, supplied=True, max_step_s=time_s / steps)
        apparent_saturation = (strip.saturation - initial_saturation) / (1 - initial_saturation)
        predictions[time_s] = section_means(apparent_saturation, length_mm, group["x_left_mm"],
                                            group["x_right_mm"])
    return predictions


def fit_diffusivity(train, predict_at_scale):
    def loss(log_d):
        predicted = predict_at_scale(np.exp(log_d))
        return np.mean([np.mean((predicted[t] - rows["saturation_fraction"])**2)
                        for t, rows in train.items()])

    limits = np.log([.1, 500.])
    fit = minimize_scalar(loss, bounds=limits, method="bounded", options={"xatol": .0005})
    if not fit.success or min(fit.x - limits[0], limits[1] - fit.x) < .001:
        raise RuntimeError("Diffusivity optimum failed or reached a search bound")
    return float(np.exp(fit.x))


def profile_scores(groups, predicted, *, fit_times, early_role, late_role):
    by_time = {}
    for t, rows in groups.items():
        residual = predicted[t] - rows["saturation_fraction"]
        by_time[t] = {
            "use": early_role if t in fit_times else late_role,
            "sections": len(rows),
            "signed_mean": float(residual.mean()),
            "rmse": float(np.sqrt(np.mean(residual**2))),
            "section_centres_mm": rows["x_mm"].tolist(),
            "section_left_mm": rows["x_left_mm"].tolist(),
            "section_right_mm": rows["x_right_mm"].tolist(),
            "observed_sections": rows["saturation_fraction"].tolist(),
            "predicted_sections": predicted[t].tolist(),
        }
    result = {"profiles_by_second": by_time}
    for role in (early_role, late_role):
        profiles = [value for value in by_time.values() if value["use"] == role]
        if not profiles:
            continue
        result[role] = {
            "rmse": float(np.sqrt(np.mean([value["rmse"]**2 for value in profiles]))),
            "signed_mean": float(np.mean([value["signed_mean"] for value in profiles])),
        }
    return result


def weighted_suction_kpa(retention):
    return np.average(retention["suction_kpa"], weights=retention["saturation_fraction"])
