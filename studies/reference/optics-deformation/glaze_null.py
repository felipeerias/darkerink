# SPDX-License-Identifier: MPL-2.0
"""Predict reversed-chart RGB differences using only independent single-coat patches."""
import argparse
import json
from pathlib import Path

import numpy as np


def decode(rgb, linear):
    channels = np.asarray(rgb, dtype=float) / 255.
    if linear:
        return np.where(channels <= .04045, channels / 12.92, ((channels + .055) / 1.055)**2.4)
    return channels


def encode(channels, linear):
    if linear:
        channels = np.where(channels <= .0031308, 12.92 * channels, 1.055 * channels**(1/2.4) - .055)
    return 255. * channels


def crossing(first, second, paper, linear):
    # Each single pass attenuates the shared blank in each channel. Saturate
    # above-paper readings at unit transmission for this absorbing-only null.
    first_factor = np.minimum(decode(first, linear) / paper, 1.)
    second_factor = np.minimum(decode(second, linear) / paper, 1.)
    return encode(paper * (first_factor * second_factor), linear)


def rms(values, axis=None):
    return np.sqrt(np.mean(np.square(values), axis=axis))


def evaluate(chart, blank, *, linear=True, details=False):
    controls = {row["paint"]: row for row in chart["same_paint_single_passes"]}
    paper = decode(blank, linear)
    observed = []
    predicted = []
    for pair in chart["reversed_pairs"]:
        a, b = (controls[pair[key]] for key in ("first", "second"))
        observed.append([pair["first_under_second_rgb"], pair["second_under_first_rgb"]])
        predicted.append([crossing(a["first_rgb"], b["second_rgb"], paper, linear),
                          crossing(b["first_rgb"], a["second_rgb"], paper, linear)])
    observed, predicted = np.asarray(observed), np.asarray(predicted)
    difference = observed[:, 0] - observed[:, 1]
    estimate = predicted[:, 0] - predicted[:, 1]
    errors = rms(estimate - difference, axis=1)
    sizes = rms(difference, axis=1)
    summary = {"pairs": len(sizes), "zero_difference_rmse": float(rms(difference)),
               "predicted_difference_rmse": float(rms(estimate - difference)),
               "pairs_closer_than_zero": int(np.count_nonzero(errors < sizes)),
               "positive_direction_dot_products": int(np.count_nonzero((estimate * difference).sum(axis=1) > 0)),
               "observed_median_pair_rms": float(np.median(sizes)),
               "predicted_median_pair_rms": float(np.median(rms(estimate, axis=1))),
               "individual_crossing_rmse": float(rms(predicted - observed))}
    if details:
        summary["pair_differences"] = [
            {"paints": [p["first"], p["second"]], "observed_rgb": d.tolist(),
             "predicted_rgb": est.round(3).tolist(), "error_rms": round(float(error), 3)}
            for p, d, est, error in zip(chart["reversed_pairs"], difference, estimate, errors, strict=True)]
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="include the 15 signed RGB difference vectors")
    args = parser.parse_args()
    chart = json.loads(Path(__file__).with_name("observations.json").read_text())["glazes"]
    blank = chart["bare_paper"]
    results = {"linear_median_paper": evaluate(chart, blank["median_rgb"], details=args.details),
               "encoded_median_paper": evaluate(chart, blank["median_rgb"], linear=False)}
    for field in ("darkest_mean_rgb", "brightest_mean_rgb"):
        results["linear_" + field] = evaluate(chart, blank[field])
    print(json.dumps(results, indent=2, allow_nan=False))
