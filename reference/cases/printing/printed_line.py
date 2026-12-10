# SPDX-License-Identifier: MPL-2.0
"""Test finite-dose transverse spreading against Venditti's rate and speed sweeps."""

import argparse
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from research.studies.transport.replay import DEPOSITION_WIDTH_MM, VENDITTI_FIT_RATES, read, venditti_measurements
from reference.transport.finite_line import FiniteLine


CAPACITY_UG_MM2 = 94.
FSS_FRACTION = .00025
# Integrate in loss-time units tau=k*t. At fixed D/k, endpoints cannot identify k.
STAGES = ((.1, .0025), (1., .02), (6., .06), (24., .25), (48., .5))
SURFACES = {"pinned": 0., "mobile": 1.}
# Frozen 160-cell fits to the three Fig. 3 training conditions (D/k, K).
FITTED = {
    "pinned": {2: (1.6916456439, 4.7766122359), 4: (6.4102222485, 5.2435370331), 8: (32.2283200068, 5.4635543235)},
    "mobile": {2: (1.2131085399, 5.2103348993), 4: (4.7453960976, 5.7139488305), 8: (24.0806328545, 6.1029633439)},
}


@dataclass(frozen=True)
class Print:
    figure: int
    speed_mm_s: float
    rate_ug_s: float
    observed_wet_mm: float
    observed_dye_mm: float
    role: str

    @property
    def load(self):
        return self.rate_ug_s / self.speed_mm_s


def observations():
    rates, wet, dye = venditti_measurements()
    rows = [Print(3, .2, q, w, c, "fit" if q in VENDITTI_FIT_RATES else "reserved_rate")
            for q, w, c in zip(rates, wet, dye)]
    for obs in read("venditti-speed.csv"):
        speed = float(obs["speed_mm_s"])
        if speed == .2:
            role = "repeated_setting"
        elif speed in (.1, .5):
            role = "reserved_speed"
        elif 27. / speed < CAPACITY_UG_MM2 * DEPOSITION_WIDTH_MM:
            role = "below_penetration_estimate"
        else:
            role = "lower_load_extrapolation"
        rows.append(Print(4, speed, 27., float(obs["wet_width_mm"]), float(obs["dye_width_mm"]), role))
    return rows


def make_line(load, ratio, retention, surface_ratio, cells, *, dye_fraction=FSS_FRACTION,
              half_length_mm=8., wet_fraction=.035, dye_threshold=.3, power=2, exposure_loss_times=0.):
    return FiniteLine(load, capacity_ug_mm2=CAPACITY_UG_MM2, diffusivity_mm2_s=ratio, loss_per_s=1.,
                      retention_capacity=retention, surface_diffusivity_mm2_s=surface_ratio * ratio,
                      footprint_mm=DEPOSITION_WIDTH_MM, dye_mass_fraction=dye_fraction, power=power,
                      half_length_mm=half_length_mm, cells=cells, wet_fraction=wet_fraction,
                      dye_fraction=dye_threshold, application_duration_s=exposure_loss_times)


def simulate(load, ratio, retention, surface_ratio, cells, subdivisions=1, half_length_mm=8.,
             *, wet_fraction=.035, dye_threshold=.3, power=2, exposure_loss_times=0.):
    line = make_line(load, ratio, retention, surface_ratio, cells, half_length_mm=half_length_mm,
                     wet_fraction=wet_fraction, dye_threshold=dye_threshold, power=power,
                     exposure_loss_times=exposure_loss_times)
    surface_initial = line.surface_water_ug_mm
    peaks = []
    for time, step in STAGES:
        line.advance_to(time, max_step_s=step / subdivisions)
        peaks.append((line.max_wet_width_mm, line.max_dye_width_mm))
    return {
        "wet_mm": line.max_wet_width_mm, "dye_mm": line.max_dye_width_mm,
        "wet_peak_loss_times": line.wet_peak_time_s, "dye_peak_loss_times": line.dye_peak_time_s,
        "initial_water_ug_mm": line.initial_water_ug_mm, "initial_surface_water_ug_mm": surface_initial,
        "remaining_water_fraction": (line.pore_water_ug_mm + line.surface_water_ug_mm) / line.initial_water_ug_mm,
        "width_change_after_24_loss_times_mm": (np.array(peaks[-1]) - peaks[-2]).tolist(),
        "water_balance_error_ug_mm": line.water_balance_error_ug_mm,
        "dye_balance_error_ug_mm": line.dye_balance_error_ug_mm,
    }


def fit(rows, surface_ratio, cells, subdivisions, power=2):
    """The three original training rates set the two parameters in sequence."""
    train = [row for row in rows if row.role == "fit"]
    if len(train) != len(VENDITTI_FIT_RATES):
        raise ValueError("Expected the original three rate-sweep training conditions")

    def loss(value, field, fixed_ratio=None):
        ratio = value if fixed_ratio is None else fixed_ratio
        retention = 0. if fixed_ratio is None else value
        err = [simulate(row.load, ratio, retention, surface_ratio, cells, subdivisions, power=power)[field] -
               (row.observed_wet_mm if fixed_ratio is None else row.observed_dye_mm) for row in train]
        return np.mean(np.square(err))

    def positive_fit(objective, low, high, *, allow_zero=False):
        limits = np.log([low, high])
        result = minimize_scalar(lambda x: objective(np.exp(x)), bounds=limits, method="bounded",
                                 options={"xatol": .008})
        if not result.success:
            raise RuntimeError("Calibration failed")
        if allow_zero and objective(0.) <= result.fun:
            return 0.
        if min(result.x - limits[0], limits[1] - result.x) < .01:
            raise RuntimeError("Calibration failed or reached its search limit")
        return float(np.exp(result.x))

    ratio = positive_fit(lambda v: loss(v, "wet_mm"), .03, 50.)

    def objective(k):
        return loss(k, "dye_mm", ratio)

    retention = positive_fit(objective, .003, 100., allow_zero=True)
    return ratio, retention


def score(rows):
    result = {}
    for role in dict.fromkeys(row["role"] for row in rows):
        group = [row for row in rows if row["role"] == role]
        result[role] = {"count": len(group)}
        for field in ("wet", "dye"):
            residual = np.array([r[field + "_mm"] - r["observed_" + field + "_mm"] for r in group])
            result[role][field + "_rmse_mm"] = float(np.sqrt(np.mean(residual**2)))
            result[role][field + "_bias_mm"] = float(residual.mean())
    return result


def evaluate(rows, ratio, retention, surface_ratio, cells, subdivisions, power=2):
    @lru_cache(None)
    def one(load):
        return simulate(load, ratio, retention, surface_ratio, cells, subdivisions, power=power)

    predictions = [dict(vars(row), load_ug_mm=row.load, **one(row.load)) for row in rows]
    return {"power": power, "d_over_k_mm2": ratio, "retention": retention, "surface_over_pore_diffusivity": surface_ratio,
            "scores": score(predictions), "conditions": predictions}


def resolution(case, cells, subdivisions):
    base = {r["load_ug_mm"]: r for r in case["conditions"]}
    settings = (("double_cells", cells*2, subdivisions, 8.),
                ("half_steps", cells, subdivisions*2, 8.),
                ("double_domain", cells*2, subdivisions, 16.))
    result = {}
    for name, n, split, extent in settings:
        differences = []
        for load, original in base.items():
            fine = simulate(load, case["d_over_k_mm2"], case["retention"], case["surface_over_pore_diffusivity"],
                            n, split, extent, power=case["power"])
            differences.append([abs(fine[key] - original[key]) for key in ("wet_mm", "dye_mm")])
        wet, dye = np.max(differences, axis=0)
        result[name] = {"wet_mm": wet, "dye_mm": dye}
    return result


def detector_sensitivity(rows, ratio, retention, surface, power, cells, subdivisions):
    results = []
    for wet_level, dye_level in ((.0175, .30), (.07, .30), (.035, .20), (.035, .40)):
        predictions = {}
        for load in {r.load for r in rows}:
            predictions[load] = simulate(load, ratio, retention, surface, cells, subdivisions, power=power,
                                         wet_fraction=wet_level, dye_threshold=dye_level)
        results.append({"wet_threshold": wet_level, "dye_threshold": dye_level,
                        "scores": score([dict(vars(r), **predictions[r.load]) for r in rows])})
    return results


def plot(cases, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.9))
    rows = next(iter(cases.values()))["conditions"]
    for ax, quantity in zip(axes, ("wet", "dye")):
        for source, marker, label in ((3, "o", "Measured rate sweep"), (4, "^", "Measured speed sweep")):
            group = [r for r in rows if r["figure"] == source and r["role"] != "repeated_setting"]
            ax.scatter([r["load_ug_mm"] for r in group], [r["observed_" + quantity + "_mm"] for r in group],
                       marker=marker, facecolor="white", edgecolor=".15", s=30, zorder=4, label=label)
        for name, case in cases.items():
            by_load = {r["load_ug_mm"]: r for r in case["conditions"]}
            loads = sorted(by_load)
            ax.plot(loads, [by_load[l][quantity + "_mm"] for l in loads],
                    color="#0c688e" if name == "pinned" else "#ba5317", label=name.capitalize() + " pool")
        ax.set(xscale="log", xlabel="Printed solution per line length (µg/mm)",
               ylabel="Maximum " + ("wet" if quantity == "wet" else "dye") + " width (mm)", ylim=(0, None))
        ax.set_xticks([15, 30, 60, 135, 270, 540], labels=["15", "30", "60", "135", "270", "540"])
        ax.grid(axis="y", color=".9")
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, .09, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=160, help="number of cells on one side of the printed line")
    parser.add_argument("--subdivisions", type=int, default=1, help="divide every maximum timestep by this factor")
    parser.add_argument("--surface", choices=(*SURFACES, "both"), default="both")
    parser.add_argument("--power", type=int, choices=(2, 4, 8), default=8)
    parser.add_argument("--refit", action="store_true", help="repeat the original three-condition calibration")
    parser.add_argument("--plot", type=Path, help="save the measured and predicted maximum widths")
    parser.add_argument("--check-resolution", action="store_true",
                        help="vary space, time and strip length separately with the coefficients frozen")
    parser.add_argument("--detectors", action="store_true",
                        help="vary the two optical width thresholds with material parameters fixed")
    args = parser.parse_args()
    if args.cells < 2 or args.subdivisions < 1:
        parser.error("Expected at least two cells and one time subdivision")
    rows = observations()
    cases = {}
    for name, surface in SURFACES.items():
        if args.surface == "both" or args.surface == name:
            ratio, k = (fit(rows, surface, args.cells, args.subdivisions, args.power) if args.refit
                        else FITTED[name][args.power])
            cases[name] = evaluate(rows, ratio, k, surface, args.cells, args.subdivisions, args.power)
            passive = evaluate(rows, ratio, 0., surface, args.cells, args.subdivisions, args.power)
            cases[name]["zero_retention_scores"] = passive["scores"]
            if args.check_resolution:
                cases[name]["max_width_change_mm"] = resolution(cases[name], args.cells, args.subdivisions)
            if args.detectors:
                cases[name]["detector_sensitivity"] = detector_sensitivity(rows, ratio, k, surface, args.power,
                                                                          args.cells, args.subdivisions)
    if args.plot:
        plot(cases, args.plot)
    print(json.dumps({"cells": args.cells, "subdivisions": args.subdivisions, "cases": cases},
                     allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
