# SPDX-License-Identifier: MPL-2.0
"""Run controlled dry-endpoint comparisons through the original strip scanner."""

import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "japanese-ink-strip"))
from baseline import sharp_front_scan
from measure import CONDITIONS, METHOD, STUDY, measure_strip


PITCH = METHOD["reported_pixel_pitch_mm"]
PROTOCOL = STUDY["protocol"]
METRICS = ("max_rise_at_a_mm", "max_rise_b_minus_a_mm", "front_box_dimension_at_a")
WET_RISE_MM = 25.0
SEEDS = range(8)
WIDTH = round(PROTOCOL["strip_width_mm"] / PITCH)
HEIGHT = round(PROTOCOL["strip_length_mm"] / PITCH)
ORIGIN = HEIGHT - round(PROTOCOL["immersion_depth_mm"] / PITCH)
X_MM = PITCH * (np.arange(WIDTH) + .5)
Y_MM = PITCH * (ORIGIN - np.arange(HEIGHT) - .5)


def exponent_at_dark_edge(condition):
    edge = condition[METRICS[0]]["mean"]
    return np.log1p(-condition["threshold_a"] / 255) / np.log1p(-edge / WET_RISE_MM)


def wet_height(seed, grid_mm):
    if seed is None:
        return WET_RISE_MM
    # Band-limited paper variation specified in mm. All refinements and both
    # concentrations use the same phases for a given physical specimen.
    wavelengths = np.array([.25, .5, 1., 2., 4.])
    phases = np.random.default_rng(seed).uniform(0, 2*np.pi, len(wavelengths))
    nodes = grid_mm * np.arange(int(np.ceil(X_MM[-1] / grid_mm)) + 1)
    amplitude = np.sqrt(wavelengths)
    sample = np.sin(2 * np.pi * nodes[:, None] / wavelengths + phases) @ amplitude
    sample /= np.sqrt(np.sum(amplitude**2) / 2)
    return WET_RISE_MM * (1 + .07 * np.interp(X_MM, nodes, sample))


def tapered_scan(wet_mm, retention, optical_exponent):
    depth = np.clip(1 - Y_MM[:, None] / wet_mm, 0, 1)
    pigment = depth ** retention
    gray = np.floor(255 * (1 - pigment ** optical_exponent) + .5).astype(np.uint8)
    return np.broadcast_to(gray, (HEIGHT, WIDTH))


def measure(image, condition):
    results = measure_strip(image, ORIGIN, condition)
    if results["status_a"] != "ok" or results["status_b"] != "ok":
        raise ValueError("Front outside scan")
    return np.array([results[name] for name in METRICS], dtype=float)


def score(samples, condition):
    observed = CONDITIONS[condition]
    values = np.array(samples)
    mean = values.mean(axis=0)
    sd = values.std(axis=0, ddof=1) if len(values) > 1 else np.zeros(len(mean))
    return {metric: {"prediction": float(m), "prediction_minus_observation": float(m - observed[metric]["mean"]),
                     "synthetic_between_sheet_sd": float(s)}
            for metric, m, s in zip(METRICS, mean, sd)}


def replay():
    report = {}
    p_stock = exponent_at_dark_edge(CONDITIONS["stock"])
    for name, observed in CONDITIONS.items():
        this_rise = observed[METRICS[0]]["mean"]
        stock_rise = CONDITIONS["stock"][METRICS[0]]["mean"]
        sharp_shared, _ = sharp_front_scan(stock_rise, PROTOCOL, PITCH)
        sharp_mobile, _ = sharp_front_scan(this_rise, PROTOCOL, PITCH)
        p = exponent_at_dark_edge(observed)
        retained = tapered_scan(WET_RISE_MM, p, 1.)
        optical = tapered_scan(WET_RISE_MM, p_stock, p / p_stock)
        np.testing.assert_array_equal(retained, optical)
        planar = {
            "shared_sharp": sharp_shared,
            "mobility_only_sharp": sharp_mobile,
            "common_taper": tapered_scan(WET_RISE_MM, p_stock, 1.),
            "retention_only_taper": retained,
            "optics_only_taper": optical,
        }
        results = {case: score([measure(scan, name)], name) for case, scan in planar.items()}
        by_grid = []
        for step in (4 * PITCH, 2 * PITCH, PITCH, .5 * PITCH):
            measurements = [measure(tapered_scan(wet_height(seed, step), p, 1.), name)
                            for seed in SEEDS]
            by_grid.append((step, np.array(measurements)))
        # Compare each specimen to itself. Averages can hide opposite shifts.
        fine = by_grid[-1][1]
        refinement = {str(step): np.max(np.abs(values - fine), axis=0).tolist()
                      for step, values in by_grid}
        results["heterogeneous_taper"] = score(fine, name)
        report[name] = {
            "sharp_front_K_mm2_s": this_rise**2 / PROTOCOL["immersion_time_s"],
            "effective_taper_exponent": float(p),
            "report_metric_order": METRICS,
            "models": results,
            "max_paired_difference_from_finest_by_grid_mm": refinement,
        }
    return report


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
