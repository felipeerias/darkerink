# SPDX-License-Identifier: MPL-2.0
"""Test finite-line hydraulics at known ages in Murali et al.'s pure-water experiment."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from studies.reference.transport.replay import read

from .printed_line import CAPACITY_UG_MM2, FITTED, STAGES, SURFACES, make_line, simulate


SHEET_MASS_UG_MM2 = 77.
CLOCK_FIT_SPEEDS = (.1, .5)
# The two FWHM observations set k. Report a search bound if the widths favour it.
CLOCK_BOUNDS = (1e-5, .1)


def read_rows(name):
    return [{key: float(value) for key, value in row.items()} for row in read(name)]


def sample(row, loss_per_s, ratio, surface, power, cells, subdivisions=1):
    line = make_line(row["load_ug_mm"], ratio, 0., surface, cells, dye_fraction=0., power=power)
    age = row["age_s"] * loss_per_s
    for end, step in STAGES:
        line.advance_to(min(end, age), max_step_s=step / subdivisions)
        if end >= age:
            break
    else:
        # The CLI's clock search reaches at most 40 loss times.
        line.advance_to(age, max_step_s=STAGES[-1][1] / subdivisions)
    return {"predicted_water_fwhm_mm": line.pore_width_mm(.5),
            "predicted_centre_excess_kg_kg": line.pore_saturation[0] * CAPACITY_UG_MM2 / SHEET_MASS_UG_MM2,
            "surface_water_fraction_of_load": line.surface_water_ug_mm / row["load_ug_mm"],
            "remaining_water_fraction": line.total_water_ug_mm / row["load_ug_mm"]}


def fit_clock(rows, ratio, surface, power, cells, subdivisions, observable="water_fwhm_mm"):
    train = [row for row in rows if row["speed_mm_s"] in CLOCK_FIT_SPEEDS]
    if len(train) != 2:
        raise ValueError("Two prespecified speeds are required for the time calibration")

    def loss(log_k):
        k = np.exp(log_k)
        errors = [sample(row, k, ratio, surface, power, cells, subdivisions)["predicted_" + observable] -
                  row[observable] for row in train]
        return np.mean(np.square(errors))

    # Late drying can make a relative-width objective flat; bracket its best
    # sampled interval, including the endpoints in the final comparison.
    grid = np.linspace(*np.log(CLOCK_BOUNDS), 19)
    values = [loss(x) for x in grid]
    i = int(np.argmin(values))
    result = minimize_scalar(loss, bounds=(grid[max(i-1, 0)], grid[min(i+1, len(grid)-1)]),
                             method="bounded", options={"xatol": .001})
    if not result.success:
        raise RuntimeError("Pure-water time calibration failed")
    x = result.x if result.fun < values[i] else grid[i]
    return float(np.exp(x)), bool(x == grid[0] or x == grid[-1])


def rmse(rows, observed, predicted):
    return float(np.sqrt(np.mean([(row[predicted] - row[observed])**2 for row in rows])))


def evaluate(rows, profile, ratio, surface, power, cells, subdivisions=1, observable="water_fwhm_mm"):
    k, bound = fit_clock(rows, ratio, surface, power, cells, subdivisions, observable)
    samples = []
    for row in rows:
        if row["speed_mm_s"] in CLOCK_FIT_SPEEDS:
            role = "clock_fit_speeds"
        elif row["load_ug_mm"] < .2*CAPACITY_UG_MM2:
            role = "below_penetration_estimate"
        else:
            role = "reserved"
        samples.append(dict(row, role=role, **sample(row, k, ratio, surface, power, cells, subdivisions)))
    profiles = [dict(row, **sample(row, k, ratio, surface, power, cells, subdivisions)) for row in profile]
    metrics = {}
    for role in ("clock_fit_speeds", "reserved", "below_penetration_estimate"):
        group = [row for row in samples if row["role"] == role]
        metrics[role] = {"count": len(group), "fwhm_rmse_mm": rmse(group, "water_fwhm_mm", "predicted_water_fwhm_mm"),
                         "centre_rmse_kg_kg": rmse(group, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg")}
    additional = [row for row in profiles if row["x_downstream_mm"] != 20.]
    return {"clock_observable": observable, "loss_per_s": k, "at_clock_bound": bound, "d_over_k_mm2": ratio,
            "diffusivity_scale_mm2_s": k*ratio, "power": power, "scores": metrics,
            "conditions": samples, "within_line": profiles,
            "new_within_line_centre_rmse_kg_kg": rmse(additional, "centre_excess_kg_kg",
                                                       "predicted_centre_excess_kg_kg")}


def compare_delivery(k, ratio, retention, surface, power, cells, subdivisions):
    # The observed footprint is transverse. Test half, equal and twice that
    # length along the print direction. q/v=270 µg/mm in both experiments.
    result = {}
    for length in (.1, .2, .4):
        widths = {}
        for speed in (.1, .2):
            response = simulate(270., ratio, retention, surface, cells, subdivisions, power=power,
                                exposure_loss_times=k * length / speed)
            widths[speed] = [response["wet_mm"], response["dye_mm"]]
        result[length] = {"widths_mm_by_speed": widths,
                          "slow_minus_fast_mm": (np.array(widths[.1]) - widths[.2]).tolist()}
    return result


def plot(cases, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.9))
    for label, case in cases.items():
        col = "#12688c" if label == "pinned" else "#c45719"
        rows, profile = case["conditions"], case["within_line"]
        for ax, measured, predicted in ((axes[0], "water_fwhm_mm", "predicted_water_fwhm_mm"),
                                        (axes[1], "centre_excess_kg_kg", "predicted_centre_excess_kg_kg")):
            xs = [r["speed_mm_s"] for r in rows]
            ax.plot(xs, [r[predicted] for r in rows], color=col, label=label.capitalize() + " pool")
            if label == next(iter(cases)):
                ax.scatter(xs, [r[measured] for r in rows], edgecolor=".15", facecolor="white", s=24,
                           zorder=4, label="Measured")
                if ax == axes[0]:
                    fitted = [r for r in rows if r["role"] == "clock_fit_speeds"]
                    ax.scatter([r["speed_mm_s"] for r in fitted], [r[measured] for r in fitted],
                               color=".15", s=24, zorder=5, label="Widths used for timing")
        ages = [r["age_s"] for r in profile]
        axes[2].plot(ages, [r["predicted_centre_excess_kg_kg"] for r in profile], color=col)
        if label == next(iter(cases)):
            axes[2].scatter(ages, [r["centre_excess_kg_kg"] for r in profile], edgecolor=".15",
                            facecolor="white", s=24, zorder=4)
    for ax in axes[:2]:
        ax.set(xscale="log", xlabel="Paper speed (mm/s)")
        ax.set_xticks([.05, .1, .2, .5, 1., 2., 5.], labels=[".05", ".1", ".2", ".5", "1", "2", "5"])
    axes[0].set(ylabel="Water FWHM (mm)", title="Width 20 mm behind nozzle")
    axes[1].set(ylabel="Excess water (kg/kg paper)", title="Centre moisture at 20 mm")
    axes[2].set(xlabel="Time since deposition (s)", ylabel="Excess water (kg/kg paper)",
                title="Centre at fixed 130 µg/mm")
    for ax in axes:
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", color=".9")
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.tight_layout(rect=(0, .08, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=160)
    parser.add_argument("--subdivisions", type=int, default=1)
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--diagnostics", action="store_true",
                        help="calibrate the clock on centre water instead and test finite delivery duration")
    args = parser.parse_args()
    if args.cells < 2 or args.subdivisions < 1:
        parser.error("Expected at least two cells and one time subdivision")
    rows = read_rows("venditti-dynamics-water.csv")
    profile = read_rows("venditti-dynamics-profile.csv")
    cases = {name: evaluate(rows, profile, FITTED[name][8][0], surface, 8, args.cells, args.subdivisions)
             for name, surface in SURFACES.items()}
    if args.diagnostics:
        for name, case in cases.items():
            ratio, retention = FITTED[name][8]
            case["centre_calibrated"] = evaluate(rows, profile, ratio, SURFACES[name], 8, args.cells,
                                                 args.subdivisions, observable="centre_excess_kg_kg")
            case["delivery_length_mm"] = compare_delivery(case["loss_per_s"], ratio, retention, SURFACES[name],
                                                          8, args.cells, args.subdivisions)
    if args.plot:
        plot(cases, args.plot)
    print(json.dumps({"cells": args.cells, "subdivisions": args.subdivisions, "cases": cases},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
