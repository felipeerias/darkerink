# SPDX-License-Identifier: MPL-2.0
"""Replay the 2018 Whatman Grade 1 sectional uptake experiment (Rath et al., Fig. S7)."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from research import STUDIES
from reference.transport.hydraulics import CurvePotential, VanGenuchtenMualem
from .sections import fit_diffusivity, predict_sections, profile_scores, weighted_suction_kpa
from reference.transport.similarity import fit_similarity
from reference.transport.water import Paper


DATA = STUDIES / "whatman-grade1"
FIT_S = (180, 300)
RESERVED_S = (420, 540, 660)
# Rath et al., Table 1. Alpha interpreted per metre of water head (Fig. S4C).
N, CONNECTIVITY = 1.30, .03
POROSITY, K_SAT_M2 = .70, 1.7e-13
PRESSURE_SCALE_KPA = 9.80665
VISCOSITY_PA_S = .001
TABLE_SCALE = K_SAT_M2 * PRESSURE_SCALE_KPA * 1e9 / (VISCOSITY_PA_S * POROSITY)
# The previous CFSP dry-start experiment fitted this multiplier on CFSP alone.
CFSP_DRY_MULTIPLIER = 3.14495


def retention_knots(pressure):
    """Pool adjacent reversed saturation readings in order of decreasing suction."""
    blocks = []
    for row in np.sort(pressure, order="suction_kpa")[::-1]:
        blocks.append((row["saturation_fraction"], row["suction_kpa"], 1))
        while len(blocks) >= 2 and blocks[-2][0] >= blocks[-1][0]:
            s1, p1, w1 = blocks[-2]
            s2, p2, w2 = blocks[-1]
            w = w1 + w2
            blocks[-2:] = [((s1*w1 + s2*w2)/w, (p1*w1 + p2*w2)/w, w)]
    s, p, _ = np.transpose(blocks)
    return np.r_[0., s, 1.], np.r_[p[0], p, 0.]


def pore_bundle(pressure_s, suction, bands):
    """SI Eqs. S6–S8: cumulative sums of fourth powers of midpoint pore radii."""
    edges = np.linspace(0., 1., bands + 1)
    p = np.interp((edges[:-1] + edges[1:]) / 2, pressure_s, suction)
    # Young–Laplace radius is proportional to 1/p. Its prefactor cancels.
    fractions = np.cumsum((min(p) / p)**4)
    return edges, np.r_[0., fractions / fractions[-1]]


def graphic_law(pressure, permeability, *, wet_shift_kpa=0., bands=10):
    s, p = retention_knots(pressure)
    p[-2] = np.clip(p[-2] + wet_shift_kpa, 0., p[-3])
    edges, bundle = pore_bundle(s, p, bands)
    # Use resolved graphical values wherever available. Below them use only
    # the shape of the reconstructed bundle, anchored at the first resolved
    # square. The points overlapping the axis give no log permeability value.
    measured = permeability[permeability["reading"] == "resolved"]
    wet_s = measured["saturation_fraction"]
    wet_k = measured["relative_permeability"]
    dry_s = edges[(edges > 0) & (edges < wet_s[0])]
    dry_k = np.interp(dry_s, edges, bundle) * wet_k[0] / np.interp(wet_s[0], edges, bundle)
    # Suction is constant from zero to the first pressure knot, hence the
    # arbitrary positive permeability at S=0 contributes zero to the integral.
    k_s = np.r_[0., dry_s, wet_s, 1.]
    k_rel = np.r_[dry_k[0], dry_k, wet_k, 1.]
    potential = CurvePotential(s, p, k_s, k_rel * K_SAT_M2)
    scale = potential.integral_kpa_m2 * 1e9 / (VISCOSITY_PA_S * POROSITY)
    start = np.interp(weighted_suction_kpa(pressure), p[::-1], s[::-1])
    return potential.tabulate(4097), scale, float(start)


def vg_saturation(suction_kpa):
    return (1 + (suction_kpa / PRESSURE_SCALE_KPA)**N)**(1/N - 1)


def section_predictions(groups, potential, scale, start, cells, steps, *, length=100., inlet=1.,
                        power=2):
    # The 0.18 mm nominal caliper sets capacity; it cancels in these fractions.
    paper = Paper(scale, 0., POROSITY, .18, mobility_power=power)
    return predict_sections(groups, paper, cells, steps, potential=potential,
                            initial_saturation=start, inlet_saturation=inlet,
                            length_mm=length, width_mm=10.)


def summarize(groups, predicted, calibrated=False):
    scores = profile_scores(groups, predicted, fit_times=FIT_S,
                            early_role="fit" if calibrated else "early_evaluation",
                            late_role="reserved")
    # Fig. S7C's 7-minute means closely repeat the 5-minute means. Show a
    # second score at 9 and 11 minutes, preserving the original split above.
    later = [scores["profiles_by_second"][t] for t in (540, 660)]
    scores["reserved_9_11_min"] = {
        "rmse": float(np.sqrt(np.mean([v["rmse"]**2 for v in later]))),
        "signed_mean": float(np.mean([v["signed_mean"] for v in later])),
    }
    return scores


def rescale_early_sections(groups, source_time):
    """Dilate measured sections by sqrt(t/t0) and average their overlaps."""
    source = groups[source_time]
    predicted = {}
    later = {t: groups[t] for t in RESERVED_S}
    for t, rows in later.items():
        dilation = np.sqrt(t / source_time)
        left = np.maximum(rows["x_left_mm"][:, None], dilation * source["x_left_mm"])
        right = np.minimum(rows["x_right_mm"][:, None], dilation * source["x_right_mm"])
        overlaps = np.maximum(0., right - left)
        widths = rows["x_right_mm"] - rows["x_left_mm"]
        if not np.allclose(overlaps.sum(axis=1), widths):
            raise ValueError("Missing an early section required for similarity rescaling")
        predicted[t] = (overlaps @ source["saturation_fraction"]) / widths
    return summarize(later, predicted)


def measured_first_moment(rows, time_s):
    """Bounds on ∫ x S dx / t from means of complete contiguous sections."""
    lo, hi, sat = rows["x_left_mm"], rows["x_right_mm"], rows["saturation_fraction"]
    if lo[0] != 0 or hi[-1] != 100. or not np.array_equal(lo[1:], hi[:-1]):
        raise ValueError("The first moment diagnostic requires the full strip")
    if not np.all((sat >= 0.) & (sat <= 1.)):
        raise ValueError("Within-bin rearrangement bounds require physical section means")
    width = hi - lo
    estimate = np.sum(.5 * (lo + hi) * width * sat) / time_s
    # Extreme within-bin profiles fill the leftmost or rightmost sat*width.
    half_range = np.sum(.5 * width**2 * sat * (1 - sat)) / time_s
    return {"uniform_within_bins_mm2_s": float(estimate),
            "within_bin_bounds_mm2_s": [float(estimate - half_range), float(estimate + half_range)]}


def evaluate(groups, pressure, permeability, cells, steps):
    train = {t: groups[t] for t in FIT_S}
    potential = VanGenuchtenMualem(n=N, connectivity=CONNECTIVITY)
    initial_suction = weighted_suction_kpa(pressure)
    start = vg_saturation(initial_suction)
    nearest_wet_pressure = pressure["suction_kpa"].min()
    predictions = {}

    def run(name, law, scale, initial, *, length=100., inlet=1., calibrated=False, power=2):
        # Preserve cell spacing for the 120 mm domain sensitivity.
        count = round(cells * length / 100.)
        result = section_predictions(groups, law, scale, initial, count, steps, length=length,
                                     inlet=inlet, power=power)
        span = (inlet**power - initial**power) if law is None else law(inlet) - law(initial)
        predictions[name] = {"scale_mm2_s": float(scale), "initial_saturation": float(initial),
                             "inlet_saturation": float(inlet), "length_mm": length,
                             "apparent_potential_span_mm2_s": float(scale * span / (1 - initial)),
                             **summarize(groups, result, calibrated)}

    run("table_finite_start", potential, TABLE_SCALE, start)
    run("table_dry_start", potential, TABLE_SCALE, 0.)
    run("transfer_cfsp_dry_rate", potential, TABLE_SCALE * CFSP_DRY_MULTIPLIER, 0.)
    run("table_wettest_reading_as_inlet", potential, TABLE_SCALE, start, inlet=vg_saturation(nearest_wet_pressure))
    fitted = fit_diffusivity(train, lambda d: section_predictions(train, potential, d, start, cells, steps))
    run("one_rate_fit", potential, fitted, start, calibrated=True)
    run("one_rate_120_mm", potential, fitted, start, length=120., calibrated=True)
    dry_rate = fit_diffusivity(train, lambda d: section_predictions(train, potential, d, 0., cells, steps))
    run("one_rate_dry_start", potential, dry_rate, 0., calibrated=True)

    for name, shift, bands in (("curve_finite_start", 0., 10), ("curve_wet_low", -6.42, 10),
                               ("curve_wet_high", 6.42, 10), ("curve_20_bands", 0., 20)):
        curve, scale, initial = graphic_law(pressure, permeability, wet_shift_kpa=shift, bands=bands)
        run(name, curve, scale, initial)
    # Repeat the same three dry-start power-law comparisons as on CFSP.
    for exponent in (2, 4, 8):
        rate = fit_diffusivity(train, lambda d: section_predictions(train, None, d, 0., cells,
                                                                    steps, power=exponent))
        run(f"power_{exponent}", None, rate, 0., calibrated=True, power=exponent)
    selected = min((2, 4, 8), key=lambda m: predictions[f"power_{m}"]["fit"]["rmse"])
    run("selected_power_120_mm", None, predictions[f"power_{selected}"]["scale_mm2_s"], 0.,
        length=120., calibrated=True, power=selected)
    inverse = fit_similarity(train)
    run("inverse_similarity", inverse.potential, inverse.integrated_diffusivity_mm2_s, 0.,
        calibrated=True)
    predictions["inverse_similarity"]["saturation_knots"] = inverse.saturation_knots.tolist()
    predictions["inverse_similarity"]["eta_mm_per_sqrt_s"] = inverse.eta_mm_sqrt_s.tolist()

    def sharp_front(which, speed):
        result = {}
        for t, row in which.items():
            width = row["x_right_mm"] - row["x_left_mm"]
            result[t] = np.clip((speed*np.sqrt(t) - row["x_left_mm"]) / width, 0., 1.)
        return result

    speed = fit_diffusivity(train, lambda a: sharp_front(train, a))
    predictions["sharp_front_fit"] = {"mm_per_sqrt_s": speed, **summarize(groups, sharp_front(groups, speed), True)}
    predictions["authors_plotted_simulation"] = summarize(groups, {t: row["authors_curve_section_mean"]
                                                                    for t, row in groups.items()})
    for t in FIT_S:
        predictions[f"rescaled_{t}s_sections"] = rescale_early_sections(groups, t)
    return {"fit_seconds": FIT_S, "reserved_seconds": RESERVED_S, "cells": cells, "steps": steps,
            "intrinsic_permeability_m2": K_SAT_M2, "porosity": POROSITY,
            "assumed_viscosity_pa_s": VISCOSITY_PA_S, "assumed_alpha_per_m": 1.,
            "pressure_scale_kpa": PRESSURE_SCALE_KPA, "weighted_initial_suction_kpa": float(initial_suction),
            "grade1_fitted_to_table_rate_ratio": fitted / TABLE_SCALE,
            "power_selected_by_early_rmse": selected,
            "selected_paper": asdict(Paper(predictions[f"power_{selected}"]["scale_mm2_s"],
                                          0., POROSITY, .18, mobility_power=selected)),
            "measured_first_moment_at_300s": measured_first_moment(groups[300], 300.),
            "transferred_cfsp_dry_rate_ratio": CFSP_DRY_MULTIPLIER, "cases": predictions}


def plot(report, groups, path):
    import matplotlib.pyplot as plt

    cases = report["cases"]
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.8), sharex=True, sharey=True)
    selected = report["power_selected_by_early_rmse"]
    series = (
        (("table_finite_start", "Table parameters", "#7855a1"),
         ("curve_finite_start", "Digitised properties", "#b65722"),
         ("authors_plotted_simulation", "Published simulation", "#495564")),
        (("one_rate_fit", "Hydraulic law, fitted rate", "#7855a1"),
         (f"power_{selected}", f"Selected power ({selected}), fitted rate", "#127780"),
         ("inverse_similarity", "Profile-derived diffusivity", "#b65722")),
    )
    for column, time_s in enumerate((300, 540, 660)):
        row = groups[time_s]
        axes[0, column].set_title(f"{time_s//60} min · {'early' if time_s in FIT_S else 'reserved'}")
        for ax, lines in zip(axes[:, column], series):
            ax.errorbar(row["x_mm"], row["saturation_fraction"], yerr=row["sd_fraction"], fmt="none",
                        ecolor=".5", capsize=2, linewidth=1)
            ax.scatter(row["x_mm"], row["saturation_fraction"], s=23, facecolor="white",
                       edgecolor=".12", label="Measured section", zorder=4)
            for name, label, colour in lines:
                values = cases[name]["profiles_by_second"][time_s]["predicted_sections"]
                ax.hlines(values, row["x_left_mm"], row["x_right_mm"], color=colour, lw=2, label=label)
            ax.set(xlim=(0, 100), ylim=(-.07, 1.16))
            ax.grid(axis="y", color=".9")
            ax.spines[["top", "right"]].set_visible(False)
        axes[1, column].set_xlabel("Distance from inlet (mm)")
    for i, row in enumerate(axes):
        row[0].set_ylabel("Apparent section saturation")
        handles, labels = row[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5, .495 if i == 0 else 0.),
                   ncol=4, frameon=False, fontsize=9)
    fig.subplots_adjust(hspace=.36, bottom=.15, top=.93, wspace=.12, left=.07, right=.99)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=200)
    parser.add_argument("--steps", type=int, default=128, help="maximum step is section sampling time / steps")
    parser.add_argument("--plot", type=Path, help="save the Grade 1 measured and predicted profiles")
    args = parser.parse_args()
    if args.cells < 2 or args.steps < 1:
        parser.error("Expected at least two cells and one time subdivision")

    def read(name):
        return np.genfromtxt(DATA / name, names=True, delimiter=",", dtype=None, encoding="utf-8")

    sections = np.genfromtxt(DATA / "sections.csv", names=True, delimiter=",")
    groups = {t: sections[sections["time_s"] == t] for t in (*FIT_S, *RESERVED_S)}
    if any(not rows.size for rows in groups.values()):
        raise ValueError("Missing an expected measurement time")
    report = evaluate(groups, read("pressure.csv"), read("permeability.csv"), args.cells, args.steps)
    if args.plot:
        plot(report, groups, args.plot)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
