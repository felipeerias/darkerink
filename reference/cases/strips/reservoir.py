# SPDX-License-Identifier: MPL-2.0
"""Finite-volume source on the edge of a strip, with depletion located inside a time step."""

import argparse
import csv
import json
from copy import deepcopy
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from research import STUDIES
from reference.transport.water import Paper, WaterStrip


class _SourceWouldEmpty(Exception):
    """Proposed water transfer reaches the remaining well volume."""


class FiniteReservoir:
    """Maintain a saturated inlet until its cumulative uptake exhausts the water supply.

    The strip retains its spatial saturation field when the inlet seals.
    WaterStrip uses 1 mg/µL, so each mg of net supply removes 1 µL from the well.
    """

    def __init__(self, water, volume_ul):
        if not isfinite(volume_ul) or volume_ul < 0:
            raise ValueError("Reservoir volume must be nonnegative and finite")
        if water.inlet_saturation != 1:
            raise ValueError("This reservoir provides a saturated inlet")
        self.water = water
        self.initial_volume_ul = volume_ul
        self._initial_supply_mg = water.supplied_mg
        self._time_s = water.time_s
        self.depleted_at_s = water.time_s if volume_ul == 0 else None

    @property
    def remaining_ul(self):
        return max(0., self.initial_volume_ul - (self.water.supplied_mg - self._initial_supply_mg))

    def advance_to(self, time_s, *, max_step_s):
        if not isfinite(time_s) or time_s < self._time_s or not isfinite(max_step_s) or max_step_s <= 0:
            raise ValueError("Expected a finite forward time and a positive finite step")
        if self.water.time_s != self._time_s:
            raise ValueError("Advance the attached strip through its finite reservoir")
        try:
            if self.depleted_at_s is None:
                def check_supply(dt, saturation, faces):
                    # The water solver calls this hook after convergence and before
                    # committing either the water field or its flux accounting.
                    if faces[0] * self.water._cell_capacity_mg >= self.remaining_ul:
                        raise _SourceWouldEmpty(dt)

                try:
                    self.water._advance_to(time_s, max_step_s=max_step_s, supplied=True, transport=check_supply)
                except _SourceWouldEmpty as event:
                    start = self.water.time_s
                    end = start + event.args[0]
                    available = self.remaining_ul

                    def excess(at_s):
                        trial = deepcopy(self.water)
                        trial.advance_to(at_s, max_step_s=max_step_s, supplied=True)
                        return (trial.supplied_mg - self.water.supplied_mg) - available

                    # At exact exhaustion the addition to the cumulative ledger can
                    # round just below the transfer used by the pre-commit check.
                    hit = end if excess(end) <= 0 else brentq(excess, start, end, xtol=1e-12)
                    self.water.advance_to(hit, max_step_s=max_step_s, supplied=True)
                    self.depleted_at_s = hit
            if self.depleted_at_s is not None:
                self.water.advance_to(time_s, max_step_s=max_step_s, supplied=False)
        finally:
            self._time_s = self.water.time_s


DATA = STUDIES / "finite-reservoir/front.csv"
DOSE_UL, MEASURED_DEPLETION_S = 60., 390.
# Calibrated against saturation at 300 and 600 s in the separate Fig. 3 experiment.
NC_POWER, NC_DIFFUSIVITY_MM2_S = 8, 3.941
LENGTH_MM, THICKNESS_MM, POROSITY = 120., .100, .75
LEVELS = (.10, .50, .80)


def make_strip(pore_area_mm2, cells):
    paper = Paper(NC_DIFFUSIVITY_MM2_S, 0., POROSITY, THICKNESS_MM, NC_POWER)
    return WaterStrip(paper, length_mm=LENGTH_MM, width_mm=pore_area_mm2 / (POROSITY * THICKNESS_MM),
                      cells=cells)


def conditioned_pore_area(cells, dt, sample_times):
    strip = make_strip(1., cells)
    # Use the same output times as the trajectory comparison so that any
    # adaptive nonlinear retries make identical pre-exhaustion water steps.
    for t in sorted({t for t in sample_times if t < MEASURED_DEPLETION_S} | {MEASURED_DEPLETION_S}):
        strip.advance_to(t, max_step_s=dt, supplied=True)
    return DOSE_UL / strip.supplied_mg


def run_case(area, rows, cells, dt, *, maintained=False):
    strip = make_strip(area, cells)
    well = None if maintained else FiniteReservoir(strip, DOSE_UL)
    predictions = {}
    for t in sorted({float(r["time_s"]) for r in rows} | {0., MEASURED_DEPLETION_S}):
        if maintained:
            strip.advance_to(t, max_step_s=dt, supplied=True)
        else:
            well.advance_to(t, max_step_s=dt)
        predictions[t] = {
            "front_mm": {level: strip.front_mm(level) for level in LEVELS},
            "supplied_ul": strip.supplied_mg, "stored_ul": strip.stored_mg,
            "reservoir_ul": None if maintained else well.remaining_ul,
            "water_balance_error_ul": strip.balance_error_mg,
            "end_saturation": float(strip.saturation[-1]),
        }
    scores = {}
    for level in LEVELS:
        errors = [(r["time_s"], predictions[r["time_s"]]["front_mm"][level] - r["front_mm"]) for r in rows]
        scores[level] = {}
        for name, group in (("before_390_s", [e for t, e in errors if t <= MEASURED_DEPLETION_S]),
                            ("after_390_s", [e for t, e in errors if t > MEASURED_DEPLETION_S])):
            scores[level][name] = {"n": len(group), "bias_mm": float(np.mean(group)),
                                   "rmse_mm": float(np.sqrt(np.mean(np.square(group))))}
        scores[level]["advance_390_to_final_mm"] = (
            predictions[max(predictions)]["front_mm"][level] - predictions[MEASURED_DEPLETION_S]["front_mm"][level])
    return {"pore_area_mm2": area, "depleted_at_s": None if maintained else well.depleted_at_s,
            "predictions": predictions, "front_scores": scores}


def evaluate(rows, cells, dt):
    inferred_area = conditioned_pore_area(cells, dt, [r["time_s"] for r in rows])
    return {
        "dose_ul": DOSE_UL, "measured_depletion_s": MEASURED_DEPLETION_S,
        "water_power": NC_POWER, "water_diffusivity_mm2_s": NC_DIFFUSIVITY_MM2_S,
        "thickness_mm": THICKNESS_MM, "porosity": POROSITY,
        "domain_mm": LENGTH_MM, "cells": cells, "max_step_s": dt, "observations": rows,
        "nominal_other_experiment_width_8mm": run_case(8. * THICKNESS_MM * POROSITY, rows, cells, dt),
        "depletion_conditioned": run_case(inferred_area, rows, cells, dt),
        "maintained_with_conditioned_area": run_case(inferred_area, rows, cells, dt, maintained=True),
    }


def plot(result, path):
    from matplotlib import pyplot as plt

    fig, (front, volume) = plt.subplots(1, 2, figsize=(9, 4.8))
    cond = result["depletion_conditioned"]
    for case, label, style in ((cond, "60 µL source, depletion-conditioned", "-"),
                               (result["maintained_with_conditioned_area"], "Maintained source", "--")):
        at = case["predictions"]
        front.plot(list(at), [row["front_mm"][.50] for row in at.values()], style, label=label)
    at = cond["predictions"]
    front.fill_between(list(at), [row["front_mm"][.8] for row in at.values()],
                       [row["front_mm"][.1] for row in at.values()], alpha=.15, color="C0",
                       label="10–80% saturation cutoffs")
    front.scatter([r["time_s"] for r in result["observations"]], [r["front_mm"] for r in result["observations"]],
                  s=17, c="k", label="Observed visible front", zorder=4)
    front.set_ylabel("Front from inlet (mm)")
    for case, label in (("depletion_conditioned", "Depletion-conditioned"),
                        ("nominal_other_experiment_width_8mm", "8 mm width assumption")):
        at = result[case]["predictions"]
        volume.plot(list(at), [row["stored_ul"] for row in at.values()], label=label)
    volume.scatter([MEASURED_DEPLETION_S], [DOSE_UL], color="k", s=26, zorder=3, label="Reported well exhaustion")
    volume.set_ylabel("Water in strip (µL)")
    for ax in (front, volume):
        ax.axvline(MEASURED_DEPLETION_S, color=".55", lw=.8)
        ax.set_xlabel("Time (s)")
        ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(0., -.17), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cells", type=int, default=480)
    parser.add_argument("--step-s", type=float, default=.5)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    with DATA.open(newline="") as f:
        rows = [{"time_s": int(r["time_s"]), "front_mm": float(r["front_mm"])} for r in csv.DictReader(f)]
    result = evaluate(rows, args.cells, args.step_s)
    if args.plot:
        plot(result, args.plot)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
