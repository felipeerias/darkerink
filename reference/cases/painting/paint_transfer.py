# SPDX-License-Identifier: MPL-2.0
"""Retrospective transfer of the strip and Xuan protocols to the v1 layered solver."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from math import cos, radians

import numpy as np
from scipy.optimize import brentq

from reference.cases.painting import ink_drops
from reference.cases.strips import ink_strip
from reference.transport.sheet import Colourant, PaintSheet, Paper


def simulate_strip(diffusivity, *, h=.25, step_scale=1., seed=0, conditions=("stock", "diluted"),
                   capture_per_s=np.log(2.)/ink_strip.IMMERSION, observe=None):
    """Dry the Japanese strip, optionally sampling it after each accepted step.

    Neither pigment changes water or the other tracer here. This permits the
    two conditions to share one water solve and retain separate solids budgets.
    """
    if not np.isfinite(h) or h <= 0 or any(abs(q/h-round(q/h)) > 1.e-8 for q in
                                            (ink_strip.DEPTH, ink_strip.HEIGHT, ink_strip.WIDTH)):
        raise ValueError("Grid must resolve the immersed band and full strip")
    if not np.isfinite(step_scale) or step_scale <= 0:
        raise ValueError("Invalid time-step multiplier")
    field = ink_strip.paper_field(h, seed)
    paper = Paper(capacity_ug_mm2=ink_strip.CAPACITY, pore_diffusivity_mm2_s=diffusivity,
                  surface_diffusivity_mm2_s=diffusivity, evaporation_ug_mm2_s=ink_strip.EVAPORATION)
    tracer = Colourant(capture_per_s=capture_per_s, release_per_s=0., passage=1.)
    sheet = PaintSheet(field.shape, spacing_mm=h, paper=paper, colourants=[tracer]*len(conditions), mobility=field)
    bath = slice(0, round(ink_strip.DEPTH/h))
    ratios = [ink_strip.RATIO[name] for name in conditions]
    for end in ink_strip.sample_times():
        while sheet.time_s < end:
            step = .5 if sheet.time_s < 90. else (2. if sheet.time_s < 300. else 5.)
            dt = min(step*step_scale, end-sheet.time_s)
            immersed = sheet.time_s < ink_strip.IMMERSION
            if immersed:
                sheet.immerse(bath, ratios)
            sheet.step(dt, exposed_rows=slice(bath.stop, None) if immersed else slice(None))
            if sheet.time_s <= ink_strip.IMMERSION:
                sheet.immerse(bath, ratios)
            if observe is not None:
                observe(sheet)
            if sheet.time_s >= ink_strip.IMMERSION and not np.any(sheet.pore_water) and not np.any(sheet.surface_water):
                break
        if sheet.time_s >= ink_strip.IMMERSION and not np.any(sheet.pore_water) and not np.any(sheet.surface_water):
            break
    if any(np.any(a) for a in (sheet.surface_water, sheet.pore_water, sheet.surface_pigment, sheet.pore_pigment)):
        raise ArithmeticError("Strip still carries wet ink at the study deadline")
    return sheet, bath


def strip(diffusivity, *, h=.25, step_scale=1., seed=0, conditions=("stock", "diluted")):
    """Score dry scans and mass ledgers for tracers on one water solve."""
    sheet, bath = simulate_strip(diffusivity, h=h, step_scale=step_scale, seed=seed, conditions=conditions)
    rows = {}
    balance = sheet.balance()
    for index, name in enumerate(conditions):
        measurement = ink_strip.measurements(sheet.deposited[index], h, name)
        rows[name] = {key:measurement[key] for key in (*ink_strip.METRICS, "status_a", "status_b")}
        rows[name]["dry_solids_above_dip_ug"] = h*h*sheet.deposited[index, bath.stop:].sum()
        rows[name]["supplied_solids_ug"] = sheet.supplied_pigment_ug[index]
        rows[name]["solids_error_ug"] = balance["pigment_error_ug"][index]
    return dict(diffusivity_mm2_s=diffusivity, seed=seed, spacing_mm=h, step_scale=step_scale,
                dry_s=sheet.time_s, water_error_ug=balance["water_error_ug"],
                supplied_water_ug=sheet.supplied_water_ug, conditions=rows)


def refit_stock():
    """Only the stock dark rise on seed 0 enters the new diffusivity fit."""
    observed = ink_strip.CONDITIONS["stock"][ink_strip.METRICS[0]]["mean"]
    def residual(d):
        values = strip(d, conditions=("stock",))["conditions"]["stock"]
        if values["status_a"] == "clipped":
            return ink_strip.HEIGHT-ink_strip.DEPTH-observed
        return values[ink_strip.METRICS[0]]-observed
    return brentq(residual, .02, .1, xtol=.00012)


def drop(material, *, spacing=.6, dt=5., infiltration=.08):
    """Replay Wu 50 µL on v1 with prior fitted mobility and incident loading."""
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError("Drop integration step must be finite and positive")
    x, y = ink_drops.coordinates(80., spacing)
    water = ink_drops.drop_load(x, y, material, "spreading_pool", spacing)
    ratio = cos(radians(material.water_angle_deg))/cos(radians(ink_drops.PAPERS[0].water_angle_deg))
    paper = Paper(capacity_ug_mm2=ink_drops.CAPACITY,
                  pore_diffusivity_mm2_s=ink_drops.FIT_DIFFUSIVITY*ratio,
                  surface_diffusivity_mm2_s=2., infiltration_per_s=infiltration,
                  evaporation_ug_mm2_s=.04)
    grain = ink_drops.conductivity_field(x, y, material, ink_drops.FIT_SIGMA, ink_drops.SEED)
    sheet = PaintSheet(x.shape, spacing_mm=spacing, paper=paper,
                       colourants=(Colourant(capture_per_s=.00025),), mobility=grain)
    sheet.add(layer="surface", water=water, pigment=water*(ink_drops.SOOT_UG/ink_drops.WATER_UG))
    peak_boundary = 0.
    while np.any(sheet.pore_water) or np.any(sheet.surface_water):
        if sheet.time_s >= 6000.:
            raise ArithmeticError("Drop still wet at 6000 s")
        sheet.step(min(dt, 6000.-sheet.time_s))
        total = sheet.pore_water + sheet.surface_water
        peak_boundary = max(peak_boundary, total[[0, -1]].max(), total[:, [0, -1]].max())
    area, edge = ink_drops.stain_shape(sheet.deposited[0], spacing)
    balance = sheet.balance()
    return dict(paper=material.name, area_cm2=area, area_error_cm2=area-material.area_cm2,
                edge_percent=edge, edge_error_pp=edge-material.edge_percent, dry_s=sheet.time_s,
                spacing_mm=spacing, dt_s=dt, infiltration_per_s=infiltration,
                peak_boundary_water_ug_mm2=peak_boundary, water_error_ug=balance["water_error_ug"],
                pigment_error_ug=balance["pigment_error_ug"][0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("strip", "drops"))
    parser.add_argument("--refit-stock", action="store_true", help="repeat the stock-only diffusivity fit")
    parser.add_argument("--seed", type=int, help="run a single strip paper realisation")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--refine", action="store_true", help="halve strip spacing/steps or use .45 mm and 2.5 s for drops")
    parser.add_argument("--infiltration", type=float, default=.08, help="drop film-to-pore exchange (1/s)")
    args = parser.parse_args()
    if (args.refit_stock or args.seed is not None) and args.case != "strip":
        parser.error("--refit-stock and --seed apply to the strip case")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    with ProcessPoolExecutor(args.jobs) as pool:
        if args.case == "strip":
            coefficient = refit_stock() if args.refit_stock else ink_strip.FROZEN_D["common"]
            run = partial(strip, coefficient, h=.125 if args.refine else .25, step_scale=.5 if args.refine else 1.)
            seeds = ink_strip.SEEDS if args.seed is None else (args.seed,)
            futures = [pool.submit(run, seed=seed) for seed in seeds]
            results = [future.result() for future in futures]
        else:
            run = partial(drop, spacing=.45 if args.refine else .6, dt=2.5 if args.refine else 5.,
                          infiltration=args.infiltration)
            results = list(pool.map(run, ink_drops.PAPERS))
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
