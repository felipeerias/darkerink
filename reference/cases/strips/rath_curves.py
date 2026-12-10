# SPDX-License-Identifier: MPL-2.0
"""Predict Rath and Toley's CFSP section saturations directly from Figure S2."""

import argparse
import json
from pathlib import Path

import numpy as np

from reference.transport.hydraulics import CurvePotential
from .rath import DATA, FIT_S, POROSITY, TEST_S, predict_sections, profile_scores, weighted_suction_kpa
from reference.transport.water import Paper


SATURATED_PERMEABILITY_M2 = 4.3e-12  # CFSP, SI Table S1
VISCOSITY_PA_S = .001
WET_READING_KPA = 4.7  # Three native vertical pixels in the wet cluster.
SCENARIOS = ("linear", "wet_cluster_lower", "wet_cluster_upper",
             "earlier_gap_drop", "later_gap_drop")


def pressure_for_scenario(pressure, scenario):
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown pressure scenario {scenario}")
    if pressure["reading"][-1] != "wet_cluster":
        raise ValueError("Expected the final pressure marker to be the unresolved wet cluster")
    s = pressure["saturation_fraction"].copy()
    p = pressure["suction_kpa"].copy()
    if scenario == "wet_cluster_lower":
        p[-1] = max(0., p[-1] - WET_READING_KPA)
    elif scenario == "wet_cluster_upper":
        p[-1] = min(p[-2], p[-1] + WET_READING_KPA)
    elif scenario in ("earlier_gap_drop", "later_gap_drop"):
        # Move 75% or 25% of the observed pressure drop into the first half
        # of the last gap between distinct observations. Preserve its endpoints.
        drop_fraction = .75 if scenario == "earlier_gap_drop" else .25
        mid_s = .5 * (s[-2] + s[-1])
        mid_p = p[-2] + drop_fraction * (p[-1] - p[-2])
        s = np.insert(s, -1, mid_s)
        p = np.insert(p, -1, mid_p)

    return np.r_[0., s, 1.], np.r_[p[0], p, 0.]


def curve_for_scenario(pressure, permeability, scenario):
    return CurvePotential(
        *pressure_for_scenario(pressure, scenario),
        np.r_[0., permeability["saturation_fraction"], 1.],
        np.r_[permeability["permeability_m2"][0], permeability["permeability_m2"],
              SATURATED_PERMEABILITY_M2])


def evaluate(groups, potential, cells, steps, *, nodes=4097, initial_saturation=0.):
    # kPa to Pa and m²/s to mm²/s.
    diffusivity = potential.integral_kpa_m2 * 1e9 / (VISCOSITY_PA_S * POROSITY)
    paper = Paper(diffusivity, 0., POROSITY, .83)
    predicted = predict_sections(groups, paper, cells, steps, potential=potential.tabulate(nodes),
                                 initial_saturation=initial_saturation)
    return {"diffusivity_scale_mm2_s": diffusivity, "initial_saturation": initial_saturation,
            **profile_scores(groups, predicted, early_role="evaluation_30_60_s",
                             late_role="evaluation_90_s")}


def plot_sensitivity(pressure, scenarios, finite, path):
    import matplotlib.pyplot as plt

    fig, (ax, profile) = plt.subplots(1, 2, figsize=(11.8, 4.9), layout="constrained")
    nominal, band, finite_colour = "#005782", "#91c9de", "#a44822"
    wet_s, lower = pressure_for_scenario(pressure, "wet_cluster_lower")
    _, upper = pressure_for_scenario(pressure, "wet_cluster_upper")
    ax.fill_between(wet_s, lower, upper, color=band, alpha=.6,
                    label="Wet-cluster reading sensitivity")
    for name in ("earlier_gap_drop", "later_gap_drop"):
        s, p = pressure_for_scenario(pressure, name)
        ax.plot(s, p, color="#727272", linestyle=":", linewidth=1.5,
                label="Alternative drop positions" if name == "earlier_gap_drop" else None)
    s, p = pressure_for_scenario(pressure, "linear")
    ax.plot(s, p, color=nominal, linewidth=2, label="Linear pressure interpolation")
    ax.scatter(pressure["saturation_fraction"], pressure["suction_kpa"], s=32, marker="D",
               facecolor="white", edgecolor="#212121", zorder=4, label="Figure S2A markers")
    ax.set(xlim=(.68, 1.016), ylim=(-.5, 10.4), xlabel="Effective saturation",
           ylabel="Capillary suction (kPa)", title="Pressure near saturation")

    def sections(result):
        return np.asarray(result["profiles_by_second"][TEST_S]["predicted_sections"])

    observed = scenarios["linear"]["profiles_by_second"][TEST_S]
    edges = np.r_[observed["section_left_mm"], observed["section_right_mm"][-1]]
    lo, hi = sections(scenarios["wet_cluster_lower"]), sections(scenarios["wet_cluster_upper"])
    profile.fill_between(edges, np.r_[np.minimum(lo, hi), min(lo[-1], hi[-1])],
                         np.r_[np.maximum(lo, hi), max(lo[-1], hi[-1])], step="post",
                         color=band, alpha=.6, label="Wet-cluster digitizing sensitivity")
    profile.stairs(sections(scenarios["linear"]), edges, baseline=None, color=nominal,
                   linewidth=2, label="Nominal, initially dry")
    profile.stairs(sections(finite), edges, baseline=None, color=finite_colour, linewidth=2,
                   linestyle="--", label="Nominal, finite initial saturation")
    profile.scatter(observed["section_centres_mm"], observed["observed_sections"], s=35,
                    facecolor="white", edgecolor="#212121", zorder=4, label="Measured section means")
    profile.set(xlim=(0, 100), ylim=(-.12, 1.13), xlabel="Distance from inlet (mm)",
                ylabel="Apparent section saturation", title=f"CFSP strip at {TEST_S} seconds")
    for axis in (ax, profile):
        axis.legend(loc="upper left", bbox_to_anchor=(0, -.18), ncol=2, borderaxespad=0,
                    handlelength=1.7, columnspacing=1., fontsize=8, frameon=False)
        axis.set_axisbelow(True)
        axis.grid(axis="y", color=".90", linewidth=.65)
        axis.spines[["top", "right"]].set_visible(False)
        axis.title.set_fontweight("semibold")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=200)
    parser.add_argument("--steps", type=int, default=128,
                        help="time subdivisions used for the base run; refinement doubles both counts")
    parser.add_argument("--plot", type=Path, help="save a comparison of wet-end pressure and 90 s profiles")
    args = parser.parse_args()
    if args.cells < 2 or args.steps < 1:
        parser.error("Expected at least two cells and one time subdivision")
    pressure = np.genfromtxt(DATA.with_name("cfsp-pressure.csv"), names=True,
                             delimiter=",", dtype=None, encoding="utf-8")
    permeability = np.genfromtxt(DATA.with_name("cfsp-permeability.csv"), names=True, delimiter=",")
    observations = np.genfromtxt(DATA, names=True, delimiter=",")
    groups = {t: observations[observations["time_s"] == t] for t in (*FIT_S, TEST_S)}

    potentials = {name: curve_for_scenario(pressure, permeability, name) for name in SCENARIOS}
    scenarios = {name: evaluate(groups, curve, args.cells, args.steps)
                 for name, curve in potentials.items()}
    # The earlier methods paper specifies a finite initial head (eq. 8).
    # Approximate the unavailable original marker multiplicities using each
    # retained pressure point once, and invert the measured retention curve.
    initial_suction = weighted_suction_kpa(pressure)
    initial_s = np.interp(initial_suction, pressure["suction_kpa"][::-1],
                          pressure["saturation_fraction"][::-1])
    finite = evaluate(groups, potentials["linear"], args.cells, args.steps, initial_saturation=initial_s)
    fine = evaluate(groups, potentials["linear"], 2 * args.cells, 2 * args.steps, nodes=8193)
    coarse_profiles = scenarios["linear"]["profiles_by_second"]
    fine_profiles = fine["profiles_by_second"]
    changes = {t: float(np.max(np.abs(np.array(coarse_profiles[t]["predicted_sections"])
                                      - fine_profiles[t]["predicted_sections"]))) for t in groups}
    audit_s = np.linspace(0., 1., 65537)
    lookup_errors = {name: float(np.max(abs(curve.tabulate(4097)(audit_s) - curve(audit_s))))
                     for name, curve in potentials.items()}
    if args.plot:
        plot_sensitivity(pressure, scenarios, finite, args.plot)
    print(json.dumps({
        "material": "CFSP", "cells": args.cells, "steps": args.steps, "potential_nodes_plus_knots": 4097,
        "viscosity_pa_s": VISCOSITY_PA_S, "porosity": POROSITY,
        "saturated_permeability_m2": SATURATED_PERMEABILITY_M2,
        "assumptions": {
            "dry": "Main runs start at S=0. Suction and permeability are each held constant below their respective driest markers; this range below the first suction marker adds zero potential.",
            "wet": "Suction reaches zero at S=1. Permeability joins the last S2D marker log-linearly to Table S1 k_sat.",
            "curves": "Linear pressure segments; log-linear reconstructed permeability. Wet cluster variation is ±4.7 kPa, bounded by monotonicity and zero.",
            "gap": "Earlier/later gap drops put 75%/25% of the pressure drop in the first half of the last gap before the wet cluster.",
            "strip": "100 by 8 mm, 0.83 mm thick; wet inlet, sealed far end, zero loss.",
            "scoring": "All spreads unfitted. RMSE weights each time equally within its reporting group.",
        },
        "pressure_observed_range_s": pressure["saturation_fraction"][[0, -1]].tolist(),
        "permeability_reconstructed_range_s": permeability["saturation_fraction"][[0, -1]].tolist(),
        "max_absolute_normalized_lookup_error_on_65537_samples": lookup_errors,
        "scenarios": scenarios,
        "linear_finite_start": {"weighted_suction_kpa": initial_suction,
                                "assumption": "Count each retained pressure marker once. Evaluate changes via (S - S_initial)/(1 - S_initial); physical evolution uses raw S.",
                                **finite},
        "linear_refinement": {"cells": 2 * args.cells, "steps": 2 * args.steps,
                              "potential_nodes_plus_knots": 8193,
                              "max_section_change_by_second": changes,
                              "evaluation_30_60_s": fine["evaluation_30_60_s"],
                              "evaluation_90_s": fine["evaluation_90_s"]},
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
