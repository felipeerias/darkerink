# SPDX-License-Identifier: MPL-2.0
"""Discriminate hydraulic, kinetic and optical explanations of dilute ink rise."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import multiprocessing
import sys

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import brentq

from reference.cases.strips import ink_strip as ink
from reference.cases.painting.paint_transfer import simulate_strip

# Each dilute coefficient fits one height on seed 0 at 0.25 mm. The last
# repeats the dark-height inversion using a quarter of the original time steps.
STOCK_D = .0548920
PALE_D = 1.0801818830166592
DARK_D = 12.894435962181667
DARK_SHORT_STEP_D = 6.301320255270045
CAPTURE = np.log(2.) / ink.IMMERSION
TRIALS = {
    "stock_mobility": (STOCK_D, CAPTURE, ("stock", "diluted")),
    "no_dilute_capture": (STOCK_D, 0., ("diluted",)),
    "fit_dilute_pale": (PALE_D, CAPTURE, ("diluted",)),
    "fit_dilute_dark": (DARK_D, CAPTURE, ("diluted",)),
    "refit_dark_short_steps": (DARK_SHORT_STEP_D, CAPTURE, ("diluted",)),
}


def fit_dilute(threshold, *, step_scale=1.):
    """Fit to a single reported group mean, preserving scan clipping and pixel steps."""
    targets = ink.CONDITIONS["diluted"]
    target = targets["max_rise_at_a_mm"]["mean"]
    if threshold == "b" and step_scale == 1.:
        target += targets["max_rise_b_minus_a_mm"]["mean"]
        bracket, tolerance = (.25, 1.5), .0003
    elif threshold == "a" and step_scale == 1.:
        bracket, tolerance = (12., 24.), .001
    elif threshold == "a" and step_scale == .25:
        bracket, tolerance = (3., 16.), .015
    else:
        raise ValueError("No calibrated bracket for that threshold and time step")

    def residual(diffusivity):
        sheet, _ = simulate_strip(diffusivity, conditions=("diluted",), step_scale=step_scale)
        scan = ink.measurements(sheet.deposited[0], sheet.spacing_mm, "diluted")
        height = scan[f"max_rise_at_{threshold}_mm"]
        if height is None:
            height = scan[f"rise_at_{threshold}_lower_bound_mm"]
        return height - target

    return brentq(residual, *bracket, xtol=tolerance)


def water_front(profile, fraction, spacing, first_row):
    """Upper edge of the furthest mesh row meeting the stated pore saturation."""
    hits = np.flatnonzero(profile[first_row:] >= fraction * ink.CAPACITY)
    return (int(hits[-1]) + 1) * spacing if hits.size else 0.


def positive_deposit_extent(deposit, spacing, condition):
    """Largest connected mark under any local response leaving clean paper white."""
    positions, baseline = ink.scan_coordinates(spacing)
    load = map_coordinates(deposit, positions, order=1, mode="nearest", prefilter=False)
    # Unlike multiplying by a large extinction, this includes any positive
    # representable loading, even if it comes from an unresolved numerical tail.
    scan = np.where(load > 0., 0, 255).astype(np.uint8)
    score = ink.measure_strip(scan, baseline, condition)
    return score["max_rise_at_b_mm"], score["rise_at_b_lower_bound_mm"]


def run_trial(task):
    name, seed, h, step_scale = task
    diffusivity, capture, conditions = TRIALS[name]
    max_profile = np.zeros(round(ink.HEIGHT / h))
    at_withdrawal = None

    def observe(sheet):
        nonlocal at_withdrawal
        profile = sheet.pore_water.max(axis=1)
        np.maximum(max_profile, profile, out=max_profile)
        if sheet.time_s == ink.IMMERSION:
            at_withdrawal = profile

    sheet, bath = simulate_strip(diffusivity, conditions=conditions, seed=seed, h=h,
                                 step_scale=step_scale, capture_per_s=capture, observe=observe)
    if at_withdrawal is None:
        raise ArithmeticError("Missed the withdrawal observation")
    common = dict(trial=name, seed=seed, spacing_mm=h, step_scale=step_scale,
                  diffusivity_mm2_s=diffusivity, wet_capture_per_s=capture)
    for instant, profile in (("withdrawal", at_withdrawal), ("ever", max_profile)):
        for percent in (1, 10):
            common[f"water_{instant}_{percent}pct_mm"] = water_front(profile, percent/100., h, bath.stop)
    balance = sheet.balance()
    rows = []
    for index, condition in enumerate(conditions):
        deposit = sheet.deposited[index]
        score = ink.measurements(deposit, h, condition)
        support, support_bound = positive_deposit_extent(deposit, h, condition)
        rows.append(dict(**common, condition=condition, dark_mm=score["max_rise_at_a_mm"],
                         dark_lower_bound_mm=score["rise_at_a_lower_bound_mm"], pale_mm=score["max_rise_at_b_mm"],
                         pale_lower_bound_mm=score["rise_at_b_lower_bound_mm"], fringe_mm=score["max_rise_b_minus_a_mm"],
                         edge_dimension=score["front_box_dimension_at_a"], positive_deposit_mm=support,
                         positive_deposit_lower_bound_mm=support_bound, dry_s=sheet.time_s,
                         dry_solids_above_dip_ug=h*h*deposit[bath.stop:].sum(), supplied_water_ug=sheet.supplied_water_ug,
                         supplied_solids_ug=sheet.supplied_pigment_ug[index], water_error_ug=balance["water_error_ug"],
                         solids_error_ug=balance["pigment_error_ug"][index]))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--refine", action="store_true", help="also refine spacing and time independently on seed 0")
    parser.add_argument("--refit", action="store_true", help="only repeat the single-threshold dilute fits")
    args = parser.parse_args()
    if args.refit:
        print("pale_mm2_s", fit_dilute("b"))
        print("dark_mm2_s", fit_dilute("a"))
        print("dark_short_steps_mm2_s", fit_dilute("a", step_scale=.25))
        return
    base_steps = {name: .25 if name == "refit_dark_short_steps" else 1. for name in TRIALS}
    tasks = [(name, seed, .25, step) for seed in ink.SEEDS for name, step in base_steps.items()]
    if args.refine:
        tasks.extend((name, 0, .125, step/2.) for name, step in base_steps.items())
        tasks.extend(("fit_dilute_dark", 0, .25, step) for step in (.5, .25, .125))
        tasks.append(("fit_dilute_pale", 0, .25, .25))
        tasks.append(("refit_dark_short_steps", 0, .25, .125))
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        writer = None
        for rows in pool.map(run_trial, tasks):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
