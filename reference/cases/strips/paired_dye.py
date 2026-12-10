# SPDX-License-Identifier: MPL-2.0
"""Replay Rath and Toley's paired assays of water and dissolved red dye in 10 mm sections."""

import argparse
import json
from pathlib import Path

import numpy as np

from research import STUDIES
from .saturated_dye import D_MM2_S as NC_RED_DIFFUSIVITY
from .sections import fit_diffusivity, predict_sections, section_means
from reference.transport.solute import SoluteStrip
from reference.transport.water import Paper, WaterStrip


DATA = STUDIES / "paired-dye/fig3.csv"
SACRIFICE_TIMES = {"nc_ff120": (300, 600, 900), "gf_dva": (60, 90, 120)}
LABELS = {"nc_ff120": "Nitrocellulose FF120", "gf_dva": "Glass fibre GF/DVA"}
LENGTH_MM, WIDTH_MM = 100., 8.
# Section-mean water needed to count a simulated section as wet. Report sensitivity
# because an assay recovery limit is unavailable. This never filters a measurement.
WET_LEVELS = (.005, .01, .02)


def load_sections():
    rows = np.genfromtxt(DATA, delimiter=",", names=True, dtype=None, encoding="utf-8")
    return {material: {t: rows[(rows["material"] == material) & (rows["time_s"] == t)]
                       for t in times} for material, times in SACRIFICE_TIMES.items()}


def rmse(predicted, observed):
    errors = np.asarray(predicted) - np.asarray(observed)
    return float(np.sqrt(np.mean(errors**2))) if errors.size else None


def calibrate_water(early, cells, steps):
    # Only visible saturation markers from the first two sacrifices enter calibration.
    visible = {t: rows[np.isfinite(rows["saturation_fraction"])] for t, rows in early.items()}
    fits = {}
    for power in (2, 4, 8):
        def predict(rate):
            paper = Paper(rate, 0., 1., 1., power)
            return predict_sections(visible, paper, cells, steps, length_mm=LENGTH_MM, width_mm=WIDTH_MM)

        rate = fit_diffusivity(visible, predict)
        predictions = predict(rate)
        fits[power] = {"diffusivity_mm2_s": rate, "early_water_rmse": float(np.sqrt(np.mean([
            np.mean((predictions[t] - group["saturation_fraction"])**2) for t, group in visible.items()
        ])))}
    selected = min(fits, key=lambda power: fits[power]["early_water_rmse"])
    return selected, fits


def score_sections(rows, saturation, concentration, mobile):
    measured_s = rows["saturation_fraction"]
    measured_c = rows["concentration_ratio"]
    wet = rows["concentration_status"] == "wet_measurement"
    dry = rows["concentration_status"] == "dry_plot_zero"
    if not np.array_equal(wet, np.isfinite(measured_c)):
        raise ValueError("Only recovered-liquid sections may have a measured concentration")
    visible = np.isfinite(measured_s)
    coverage = {}
    for level in WET_LEVELS:
        available = saturation >= level
        supported = wet & available
        if not np.all(np.isfinite(concentration[supported])):
            raise ArithmeticError("Simulated wet section lacks a dissolved concentration")
        coverage[str(level)] = {
            "wet_assays_supported": int(supported.sum()),
            "wet_assays_missed": int((wet & ~available).sum()),
            "dry_symbols_predicted_wet": int((dry & available).sum()),
            "supported_concentration_rmse": rmse(concentration[supported], measured_c[supported]),
        }
    # Multiplying two reported means provides an approximate mobile inventory.
    # Include every paired wet reading, even where the simulated section is dry.
    # A dry plotting symbol by itself does not provide a quantitative concentration.
    paired = visible & wet
    inventory_proxy = measured_s[paired] * measured_c[paired]
    return {
        "water_readings": int(visible.sum()), "water_rmse": rmse(saturation[visible], measured_s[visible]),
        "wet_assays": int(wet.sum()), "dry_plot_symbols": int(dry.sum()),
        "stock_concentration_rmse_all_wet_assays": rmse(1., measured_c[wet]),
        "paired_wet_readings": int(paired.sum()), "mobile_inventory_proxy_rmse": rmse(mobile[paired], inventory_proxy),
        "coverage_by_water_level": coverage,
    }


def numbers(values):
    return [float(v) if np.isfinite(v) else None for v in values]


def run_case(groups, power, rate, retention, diffusion, cells, steps):
    # Unit thickness and pore fraction normalize all absolute storage. They
    # cancel from the scored fractions and the ratio of dye inventory to water.
    paper = Paper(rate, 0., 1., 1., power)
    water = WaterStrip(paper, length_mm=LENGTH_MM, width_mm=WIDTH_MM, cells=cells)
    tracer = SoluteStrip(water, retention_capacity=retention, diffusivity_mm2_s=diffusion)
    capacity = WIDTH_MM * LENGTH_MM * paper.thickness_mm * paper.pore_fraction
    profiles = {}
    for time_s, rows in sorted(groups.items()):
        tracer.advance_to(time_s, max_step_s=time_s / steps, supplied=True, inlet_concentration=1.)
        left, right = rows["x_left_mm"], rows["x_right_mm"]
        saturation = section_means(water.saturation, LENGTH_MM, left, right)
        concentration = tracer.section_concentrations(left, right)
        mobile = section_means(tracer.mobile_mass_by_cell * cells / capacity, LENGTH_MM, left, right)
        profiles[time_s] = {
            "section_left_mm": left.tolist(), "section_right_mm": right.tolist(),
            "observed_saturation": numbers(rows["saturation_fraction"]),
            "observed_concentration": numbers(rows["concentration_ratio"]),
            "concentration_status": rows["concentration_status"].tolist(),
            "predicted_saturation": numbers(saturation), "predicted_concentration": numbers(concentration),
            "predicted_mobile_inventory": numbers(mobile),
            "scores": score_sections(rows, saturation, concentration, mobile),
            "whole_strip_budget_per_pore_volume": {
                "water_supplied": water.supplied_mg / capacity, "water_stored": water.stored_mg / capacity,
                "water_balance_error": water.balance_error_mg / capacity,
                "dye_supplied": tracer.supplied_mass / capacity, "dye_mobile": tracer.mobile_mass / capacity,
                "dye_retained": tracer.retained_mass / capacity, "dye_balance_error": tracer.balance_error / capacity,
            },
        }
    return {"retention_capacity": retention, "diffusivity_mm2_s": diffusion, "profiles_by_second": profiles}


def evaluate(material, groups, cells, steps):
    *early_times, final = SACRIFICE_TIMES[material]
    power, fits = calibrate_water({t: groups[t] for t in early_times}, cells, steps)
    rates = {"passive": (0., 0.), "retention_sensitivity": (.25, 0.)}
    if material == "nc_ff120":
        rates["passive_measured_diffusion"] = (0., NC_RED_DIFFUSIVITY)
    rate = fits[power]["diffusivity_mm2_s"]
    cases = {name: run_case(groups, power, rate, k, d, cells, steps) for name, (k, d) in rates.items()}
    return {"water_fit_seconds": early_times, "reserved_second": final, "water_power": power,
            "water_calibrations": fits, "dye_cases": cases}


def check_resolution(result, groups, cells, steps):
    """Change one discretisation at a time with the calibrated water inputs frozen."""
    power = result["water_power"]
    rate = result["water_calibrations"][power]["diffusivity_mm2_s"]
    # This case includes both the capillary front and a nonuniform dye field.
    case = result["dye_cases"]["retention_sensitivity"]
    base = case["profiles_by_second"]
    changes = {}
    for name, n, subdivisions in (("double_cells", 2*cells, steps), ("double_steps", cells, 2*steps)):
        fine = run_case(groups, power, rate, case["retention_capacity"], case["diffusivity_mm2_s"],
                        n, subdivisions)["profiles_by_second"]
        maxima = {}
        for field in ("predicted_saturation", "predicted_concentration", "predicted_mobile_inventory"):
            differences = []
            for t, rows in groups.items():
                compare = np.ones(len(rows), dtype=bool)
                if field == "predicted_concentration":
                    compare = ((np.array(base[t]["predicted_saturation"]) >= .01) &
                               (np.array(fine[t]["predicted_saturation"]) >= .01))
                a = np.asarray(base[t][field], dtype=float)[compare]
                b = np.asarray(fine[t][field], dtype=float)[compare]
                differences.extend(abs(a - b))
            maxima[field] = max(differences)
        changes[name] = maxima
    return changes


def plot(report, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(8.5, 5.2), sharex=True, sharey=True)
    for col, (material, result) in enumerate(report.items()):
        time_s = result["reserved_second"]
        cases = result["dye_cases"]
        profile = cases["passive"]["profiles_by_second"][time_s]
        retarded = cases["retention_sensitivity"]["profiles_by_second"][time_s]
        left, right = np.array(profile["section_left_mm"]), np.array(profile["section_right_mm"])
        centre = (left + right) / 2
        water, dye = axes[:, col]
        water.hlines(profile["predicted_saturation"], left, right, colors="#0072b2", label="Water prediction")
        water.scatter(centre, profile["observed_saturation"], marker="^", c="#202020", label="Gravimetry")
        water.set_title(f"{LABELS[material]} · {time_s} s")
        wet = np.array(profile["predicted_saturation"]) >= .01
        for p, colour, label in ((profile, "#0072b2", "Passive dye"), (retarded, "#d55e00", "Retention K = 0.25")):
            dye.hlines(np.array(p["predicted_concentration"], dtype=float)[wet], left[wet], right[wet],
                       colors=colour, linewidth=2, label=label)
        dye.scatter(centre, profile["observed_concentration"], marker="s", s=24, facecolor="white",
                    edgecolor="#202020", label="Recovered liquid", zorder=4)
        dry = np.array(profile["concentration_status"]) == "dry_plot_zero"
        dye.plot(centre[dry], np.full(dry.sum(), -.085), "x", color=".45", label="Dry symbol in source")
        dye.set_xlabel("Distance from reservoir (mm)")
    axes[0, 0].set_ylabel("Pore water fraction")
    axes[1, 0].set_ylabel("Dye concentration / stock")
    for ax in axes.flat:
        ax.set(xlim=(0, LENGTH_MM), ylim=(-.12, 1.16))
        ax.grid(axis="y", color=".9", linewidth=.6)
        ax.spines[["top", "right"]].set_visible(False)
    handles, labels = [], []
    for ax in axes[:, 1]:
        h, l = ax.get_legend_handles_labels()
        handles.extend(h)
        labels.extend(l)
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, .105, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=200)
    parser.add_argument("--steps", type=int, default=128, help="subdivisions of each target time")
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--check-resolution", action="store_true",
                        help="double cells and time subdivisions separately with fitted inputs fixed")
    args = parser.parse_args()
    if args.cells < 2 or args.steps < 1:
        parser.error("Expected at least two cells and one time subdivision")
    report = {}
    for material, groups in load_sections().items():
        report[material] = evaluate(material, groups, args.cells, args.steps)
        if args.check_resolution:
            report[material]["resolution_max_changes"] = check_resolution(report[material], groups,
                                                                          args.cells, args.steps)
    if args.plot:
        plot(report, args.plot)
    print(json.dumps({"cells": args.cells, "steps": args.steps, "materials": report}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
