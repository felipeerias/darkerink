# SPDX-License-Identifier: MPL-2.0
"""Compare fibre storage and evaporation against timed printing-paper measurements."""

import argparse
from dataclasses import dataclass
from functools import lru_cache
import json
from math import inf, log
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from reference.transport.fibre_line import FibreLine
from reference.transport.finite_line import FiniteLine
from reference.paper.evaporation import ActivityLine, PaperEvaporation
from .print_water import CLOCK_FIT_SPEEDS, SHEET_MASS_UG_MM2, read_rows, rmse
from .printed_line import CAPACITY_UG_MM2, DEPOSITION_WIDTH_MM, FITTED


# Frozen mobile-pool result from python3 -m reference.cases.printing.print_water (160 cells).
CLOCK_LOSS = .0001983611533823541
FROZEN_D = CLOCK_LOSS * FITTED["mobile"][8][0]
# Physical seconds, with early resolution for transient pore/fibre exchange.
STEPS = ((.5, .025), (4., .125), (30., .5), (150., 1.), (inf, 2.))


@dataclass(frozen=True)
class Case:
    name: str
    fibre_fraction: float = 0.
    exchange_rate: float = inf
    evaporation: str = "linear"
    refit: bool = True


CASES = (
    Case("equilibrium"),
    Case("exchange_0.45s", .5, 1/.45, refit=False),
    Case("exchange_0.6s", .5, 1/.6),
    Case("exchange_0.75s", .5, 1/.75, refit=False),
    Case("exchange_6s", .5, 1/6.),
    Case("exchange_60s", .5, 1/60.),
    Case("exchange_600s", .5, 1/600.),
    Case("no_exchange", .5, 0.),
    Case("exchange_0.6s_geometry", 1. - (.358 * .104 * 1000.) / CAPACITY_UG_MM2, 1/.6, refit=False),
    Case("activity_isothermal", evaporation="isothermal"),
    Case("activity_cooled", evaporation="cooled"),
    Case("matched_linear_isothermal", evaporation="linear_isothermal"),
    Case("matched_linear_cooled", evaporation="linear_cooled"),
)


@lru_cache(maxsize=2)
def evaporation(cooled):
    return PaperEvaporation(CAPACITY_UG_MM2, SHEET_MASS_UG_MM2, cooled=cooled)


def slowest_filling_time_s(row, fibre_fraction):
    """Largest maintained-pore filling time compatible with an initially dry fibre store.

    Dropping evaporation and keeping pores full maximizes the in-sheet water at
    a given age. The diagnostic concerns a local slice with known first-wetting time.
    """
    saturation = row["centre_excess_kg_kg"] * SHEET_MASS_UG_MM2 / CAPACITY_UG_MM2
    if not 0. < fibre_fraction < 1. or not 1. - fibre_fraction < saturation < 1.:
        raise ValueError("Bound requires a reading above the pore capacity and below the total")
    return -row["age_s"] / log((1. - saturation) / fibre_fraction)


def build(case, load, diffusivity, cells):
    args = dict(diffusivity_mm2_s=diffusivity, surface_diffusivity_mm2_s=diffusivity,
                cells=cells, footprint_mm=DEPOSITION_WIDTH_MM, power=8)
    if case.evaporation == "linear":
        return FibreLine(load, capacity_ug_mm2=CAPACITY_UG_MM2, loss_per_s=CLOCK_LOSS,
                         fibre_fraction=case.fibre_fraction, exchange_rate_per_s=case.exchange_rate, **args)
    law = evaporation(case.evaporation.endswith("cooled"))
    if case.evaporation.startswith("linear_"):
        return FiniteLine(load, capacity_ug_mm2=CAPACITY_UG_MM2, loss_per_s=law.rates[-1],
                          dye_mass_fraction=0., **args)
    return ActivityLine(load, evaporation=law, dye_mass_fraction=0., **args)


def sample(case, rows, diffusivity, cells, subdivisions):
    predictions = {}
    for load in sorted({r["load_ug_mm"] for r in rows}):
        line = build(case, load, diffusivity, cells)
        ages = sorted({r["age_s"] for r in rows if r["load_ug_mm"] == load})
        for age in ages:
            for end, step in STEPS:
                if line.time_s < min(end, age):
                    line.advance_to(min(end, age), max_step_s=step/subdivisions)
                if age <= end:
                    break
            centre = line.pore_saturation[0]
            values = dict(predicted_centre_excess_kg_kg=centre*CAPACITY_UG_MM2/SHEET_MASS_UG_MM2,
                          predicted_water_fwhm_mm=line.pore_width_mm(.5),
                          balance_ug_mm=line.water_balance_error_ug_mm,
                          remaining_fraction=line.total_water_ug_mm/load,
                          surface_fraction=line.surface_water_ug_mm/load)
            if isinstance(line, FibreLine):
                values["fibre_fraction_of_dose"] = line.fibre_water_ug_mm/load
            if isinstance(line, ActivityLine):
                values["predicted_cooling_k"] = line.evaporation.cooling_k(centre)
            predictions[load, age] = values
    return [dict(r, **predictions[r["load_ug_mm"], r["age_s"]]) for r in rows]


def role(row):
    if row["speed_mm_s"] in CLOCK_FIT_SPEEDS:
        return "width_fit"
    if row["load_ug_mm"] < CAPACITY_UG_MM2 * DEPOSITION_WIDTH_MM:
        return "below_penetration"
    return "reserved"


def score(case, rows, profile, diffusivity, cells, subdivisions):
    predicted = sample(case, rows + profile, diffusivity, cells, subdivisions)
    conditions = [dict(row, role=role(row)) for row in predicted[:len(rows)]]
    within = predicted[len(rows):]
    groups = {}
    for group in ("width_fit", "reserved", "below_penetration"):
        selected = [r for r in conditions if r["role"] == group]
        groups[group] = dict(n=len(selected),
                             width_rmse_mm=rmse(selected, "water_fwhm_mm", "predicted_water_fwhm_mm"),
                             centre_rmse_kg_kg=rmse(selected, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg"))
    other = [r for r in within if r["x_downstream_mm"] != 20.]
    thermal = {}
    if case.evaporation in ("isothermal", "cooled"):
        measured = {(r["speed_mm_s"], r["x_downstream_mm"]): r["cooling_k"]
                    for r in read_rows("venditti-dynamics-cooling.csv")}
        law = evaporation(case.evaporation == "cooled")
        for r in conditions + within:
            r["measured_cooling_k"] = measured[r["speed_mm_s"], r["x_downstream_mm"]]
            measured_sat = r["centre_excess_kg_kg"] * SHEET_MASS_UG_MM2 / CAPACITY_UG_MM2
            r["cooling_at_measured_moisture_k"] = law.cooling_k(measured_sat)
        # One record per physical point, omitting the repeated 20 mm profile point.
        for key in ("predicted_cooling_k", "cooling_at_measured_moisture_k"):
            thermal[key + "_rmse"] = rmse(conditions + other, "measured_cooling_k", key)
    return dict(thermal=thermal, diffusivity_mm2_s=diffusivity, scores=groups,
                within_line_rmse_kg_kg=rmse(other, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg"),
                endpoint_kg_kg=within[-1]["predicted_centre_excess_kg_kg"],
                max_balance_ug_mm=max(abs(r["balance_ug_mm"]) for r in predicted),
                conditions=conditions, within_line=within)


def refit_diffusivity(case, rows, cells, subdivisions):
    train = [r for r in rows if role(r) == "width_fit"]
    if sorted(r["speed_mm_s"] for r in train) != sorted(CLOCK_FIT_SPEEDS):
        raise ValueError("The two published transverse training widths are required")

    def error(log_multiplier):
        results = sample(case, train, FROZEN_D * np.exp(log_multiplier), cells, subdivisions)
        return rmse(results, "water_fwhm_mm", "predicted_water_fwhm_mm")

    grid = np.arange(-4., 4.1) * np.log(2.)
    values = [error(x) for x in grid]
    i = np.argmin(values)
    x = grid[i]
    bracket = (grid[max(0, i-1)], grid[min(len(grid)-1, i+1)])
    fitted = minimize_scalar(error, bounds=bracket, method="bounded", options={"xatol": .002})
    if not fitted.success:
        raise ArithmeticError("Width fit failed")
    if fitted.fun < values[i]:
        x = fitted.x
    return FROZEN_D * np.exp(x), bool(x == grid[0] or x == grid[-1])


def run(case, rows, profile, cells, subdivisions, refine):
    result = {"frozen": score(case, rows, profile, FROZEN_D, cells, subdivisions)}
    if case.refit:
        d, bound = refit_diffusivity(case, rows, cells, subdivisions)
        result["width_refit"] = dict(score(case, rows, profile, d, cells, subdivisions), at_bound=bound)
        if refine:
            coarse = result["width_refit"]
            fine = score(case, rows, profile, d, 2*cells, 2*subdivisions)
            pairs = list(zip(coarse["conditions"] + coarse["within_line"], fine["conditions"] + fine["within_line"]))
            result["refinement"] = dict(
                width_max_change_mm=max(abs(a["predicted_water_fwhm_mm"] - b["predicted_water_fwhm_mm"])
                                        for a, b in pairs),
                centre_max_change_kg_kg=max(abs(a["predicted_centre_excess_kg_kg"] -
                                                b["predicted_centre_excess_kg_kg"]) for a, b in pairs),
                scores=fine["scores"], endpoint_kg_kg=fine["endpoint_kg_kg"],
                within_line_rmse_kg_kg=fine["within_line_rmse_kg_kg"], max_balance_ug_mm=fine["max_balance_ug_mm"])
    return result


def plot(results, path):
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.9))
    observations = results["equilibrium"]["frozen"]
    within = observations["within_line"]
    rows = observations["conditions"]
    left.scatter([r["age_s"] for r in within], [r["centre_excess_kg_kg"] for r in within],
                 facecolor="white", edgecolor="black", zorder=5, label="Measured")
    right.scatter([r["speed_mm_s"] for r in rows], [r["water_fwhm_mm"] for r in rows],
                  facecolor="white", edgecolor="black", zorder=5)
    selected = [r for r in rows if r["role"] == "width_fit"]
    right.scatter([r["speed_mm_s"] for r in selected], [r["water_fwhm_mm"] for r in selected],
                  color="black", zorder=6)
    for name, label, colour, style in (
            ("equilibrium", "Single store", "#34415e", "-"), ("exchange_0.6s", "0.6 s fibre response", "#af508c", "--"),
            ("exchange_60s", "60 s fibre response", "#d27516", "-."),
            ("activity_isothermal", "Isothermal drying", "#16815d", ":"), ("activity_cooled", "Cooled drying", "#167dad", "-")):
        outcome = results[name]["width_refit"]
        profile, conditions = outcome["within_line"], outcome["conditions"]
        left.plot([r["age_s"] for r in profile], [r["predicted_centre_excess_kg_kg"] for r in profile],
                  linestyle=style, color=colour, label=label)
        right.plot([r["speed_mm_s"] for r in conditions], [r["predicted_water_fwhm_mm"] for r in conditions],
                   linestyle=style, color=colour)
    left.set(xlabel="Nominal age at 130 µg/mm (s)", ylabel="Centre excess water (kg/kg)")
    right.set(xlabel="Paper speed (mm/s)", ylabel="Water FWHM at 20 mm (mm)", xscale="log")
    right.set_xticks([.05,.1,.2,.5,1,2,5], labels=[".05",".1",".2",".5","1","2","5"])
    for ax in (left, right):
        ax.set_ylim(bottom=0)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=".9")
    fig.legend(*left.get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0., .14, 1., 1.))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=[c.name for c in CASES])
    parser.add_argument("--cells", type=int, default=160)
    parser.add_argument("--subdivisions", type=int, default=1)
    parser.add_argument("--refine", action="store_true", help="double grid and time resolution with fitted D fixed")
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    if args.cells < 2 or args.subdivisions < 1:
        parser.error("Expected at least two cells and one time subdivision")
    if args.case and args.plot:
        parser.error("The plot uses the full comparison")
    rows = read_rows("venditti-dynamics-water.csv")
    profile = read_rows("venditti-dynamics-profile.csv")
    cases = {c.name: run(c, rows, profile, args.cells, args.subdivisions, args.refine)
             for c in CASES if not args.case or c.name in args.case}
    if args.plot:
        plot(cases, args.plot)
    bound = slowest_filling_time_s(min(profile, key=lambda r: r["age_s"]), .5)
    print(json.dumps(dict(cells=args.cells, subdivisions=args.subdivisions,
                          first_centre_filling_time_bound_s_at_half_capacity=bound,
                          frozen_diffusivity_mm2_s=FROZEN_D, linear_loss_per_s=CLOCK_LOSS, cases=cases),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
