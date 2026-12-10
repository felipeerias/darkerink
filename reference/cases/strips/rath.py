# SPDX-License-Identifier: MPL-2.0
"""Fit and score capillary diffusion against sectional moisture measurements on CFSP."""

import argparse
import json
from pathlib import Path

import numpy as np

from research import STUDIES
from reference.transport.hydraulics import VanGenuchtenMualem
from .sections import (fit_diffusivity, predict_sections, profile_scores as score_sections,
                       section_means, weighted_suction_kpa)
from reference.transport.water import Paper


DATA = STUDIES / "moisture-profile/profile_points.csv"
FIT_S = (30, 60)
TEST_S = 90
STRIP_MM = 100.
POROSITY = .90


def profile_scores(groups, predicted, *, early_role, late_role):
    return score_sections(groups, predicted, fit_times=FIT_S, early_role=early_role, late_role=late_role)


def simulate(groups, power, diffusivity, cells, steps):
    paper = Paper(diffusivity, 0., POROSITY, .83, mobility_power=power)
    return predict_sections(groups, paper, cells, steps)


def evaluate(groups, power, cells, steps):
    train = {t: groups[t] for t in FIT_S}
    diffusivity = fit_diffusivity(train, lambda d: simulate(train, power, d, cells, steps))
    predicted = simulate(groups, power, diffusivity, cells, steps)
    return {"diffusivity_mm2_s": diffusivity,
            **profile_scores(groups, predicted, early_role="fit", late_role="evaluation")}


def evaluate_hydraulics(groups, cells, steps, *, nodes=4097, initial_saturation=0.):
    # SI Table S1 gives the magnitude of alpha; its unit is omitted. Here we
    # interpret it using the Richards interface's inverse-length convention.
    alpha_per_m = 1.4
    density_kg_m3 = 1000.
    gravity_m_s2 = 9.80665
    viscosity_pa_s = .001
    permeability_m2 = 4.3e-12
    pressure_scale_pa = density_kg_m3 * gravity_m_s2 / alpha_per_m
    diffusivity = 1e6 * permeability_m2 * pressure_scale_pa / (viscosity_pa_s * POROSITY)
    n, connectivity = 1.6, .5
    potential = VanGenuchtenMualem(n=n, connectivity=connectivity, nodes=nodes)
    paper = Paper(diffusivity, 0., POROSITY, .83)
    predicted = predict_sections(groups, paper, cells, steps, potential=potential,
                                 initial_saturation=initial_saturation)
    return {
        "assumption": "Table S1 alpha interpreted per metre of water pressure head",
        "permeability_m2": permeability_m2, "porosity": POROSITY, "n": n,
        "connectivity": connectivity, "assumed_alpha_per_m": alpha_per_m,
        "assumed_viscosity_pa_s": viscosity_pa_s, "assumed_density_kg_m3": density_kg_m3,
        "gravity_m_s2": gravity_m_s2, "pressure_scale_pa": pressure_scale_pa,
        "diffusivity_scale_mm2_s": diffusivity, "potential_nodes": nodes,
        "integrated_diffusivity_mm2_s": diffusivity * (potential(1.) - potential(0.)),
        "initial_saturation": initial_saturation,
        **profile_scores(groups, predicted, early_role="evaluation_30_60_s", late_role="evaluation_90_s"),
    }


def finite_start_sensitivity(groups, reported, cells, steps):
    retention = np.genfromtxt(DATA.with_name("cfsp-pressure.csv"), names=True, delimiter=",",
                              dtype=None, encoding="utf-8")
    n = reported["n"]
    pressure_scale_kpa = reported["pressure_scale_pa"] / 1000.

    def replay(observations):
        initial_suction = weighted_suction_kpa(observations)
        initial_saturation = (1 + (initial_suction / pressure_scale_kpa)**n)**(1/n - 1)
        result = evaluate_hydraulics(groups, cells, steps, initial_saturation=initial_saturation)
        return {"weighted_initial_suction_kpa": initial_suction, **result}

    approximate = replay(retention)
    # The last graphical cluster can hide multiple measurements. Count it
    # twice as a sensitivity to unknown multiplicity at the wet end.
    wet = retention[retention["reading"] == "wet_cluster"]
    duplicated = replay(np.concatenate([retention, wet]))
    approximate["retention_readings"] = len(retention)
    approximate["change_in_90s_rmse_from_dry"] = (approximate["evaluation_90_s"]["rmse"]
                                                  - reported["evaluation_90_s"]["rmse"])
    approximate["wet_cluster_counted_twice"] = {
        "weighted_initial_suction_kpa": duplicated["weighted_initial_suction_kpa"],
        "initial_saturation": duplicated["initial_saturation"],
        "evaluation_90_s": duplicated["evaluation_90_s"],
    }
    return approximate


def fit_hydraulic_scale(groups, reported, cells, steps):
    potential = VanGenuchtenMualem(n=reported["n"], connectivity=reported["connectivity"],
                                   nodes=reported["potential_nodes"])

    def predict(which_groups, scale):
        paper = Paper(scale, 0., POROSITY, .83)
        return predict_sections(which_groups, paper, cells, steps, potential=potential)

    train = {t: groups[t] for t in FIT_S}
    scale = fit_diffusivity(train, lambda d: predict(train, d))
    predictions = predict(groups, scale)
    return {"fitted_diffusivity_scale_mm2_s": scale,
            "integrated_diffusivity_mm2_s": scale * (potential(1.) - potential(0.)),
            "ratio_to_hydraulic_input_scale": scale / reported["diffusivity_scale_mm2_s"],
            **profile_scores(groups, predictions, early_role="fit", late_role="evaluation")}


def plot_profiles(groups, results, selected, hydraulic, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharex=True, sharey=True)
    colours = {2: "#0072b2", 4: "#d55e00", 8: "#009e73"}
    for ax, (time_s, rows) in zip(axes, groups.items()):
        for power, result in results.items():
            predicted = result["profiles_by_second"][time_s]["predicted_sections"]
            label = f"m = {power}" + (" (selected on fit)" if power == selected else "")
            ax.hlines(predicted, rows["x_left_mm"], rows["x_right_mm"], label=label,
                      colors=colours[power], linewidth=1.7)
        hydraulic_sections = hydraulic["profiles_by_second"][time_s]["predicted_sections"]
        ax.hlines(hydraulic_sections, rows["x_left_mm"], rows["x_right_mm"], colors="#8b3788",
                  linestyles="dashed", linewidth=2, label="Hydraulic parameters")
        ax.scatter(rows["x_mm"], rows["saturation_fraction"], marker="o", zorder=3, s=27,
                   facecolor="white", edgecolor="#202020", label="Measured section mean")
        ax.set_title(f"{time_s} s · {'power-law fit' if time_s in FIT_S else 'held out'}")
        ax.set_xlim(0, STRIP_MM)
        ax.set_ylim(-.12, 1.18)
        ax.set_xlabel("Distance from reservoir (mm)")
        ax.grid(axis="y", color=".9", linewidth=.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Effective saturation")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .88))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=200)
    parser.add_argument("--steps", type=int, default=128,
                        help="maximum time step equals the current sacrifice time divided by this value")
    parser.add_argument("--plot", type=Path, help="save a comparison of the measured and predicted section means")
    parser.add_argument("--fit-hydraulic-scale", action="store_true",
                        help="also fit the hydraulic transport rate to the 30 and 60 s profiles")
    args = parser.parse_args()
    if args.cells < 2 or args.steps < 1:
        parser.error("Expected at least two cells and one step")
    rows = np.genfromtxt(DATA, names=True, delimiter=",")
    groups = {t: rows[rows["time_s"] == t] for t in (*FIT_S, TEST_S)}
    if any(len(group) == 0 for group in groups.values()):
        raise ValueError("Missing a sacrifice time in the profile fixture")
    results = {p: evaluate(groups, p, args.cells, args.steps) for p in (2, 4, 8)}
    selected = min(results, key=lambda p: results[p]["fit"]["rmse"])
    hydraulic = evaluate_hydraulics(groups, args.cells, args.steps)
    if args.plot:
        plot_profiles(groups, results, selected, hydraulic, args.plot)
    report = {
        "material": "CFSP", "domain_mm": STRIP_MM, "cells": args.cells, "steps": args.steps,
        "fit_seconds": FIT_S, "evaluation_seconds": TEST_S,
        "selection_by_fit_rmse": selected,
        "results_by_power": results, "unfitted_van_genuchten_mualem": hydraulic,
        "finite_start_van_genuchten_mualem": finite_start_sensitivity(groups, hydraulic, args.cells, args.steps),
    }
    if args.fit_hydraulic_scale:
        report["fitted_scale_van_genuchten_mualem"] = fit_hydraulic_scale(groups, hydraulic, args.cells, args.steps)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
