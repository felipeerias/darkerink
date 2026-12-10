# SPDX-License-Identifier: MPL-2.0
"""Compare complete moving prints under power-law or published printing-paper hydraulics.

The tabulated hydraulic cases refine the last 16 s of each print by default.
Use --time-scale to refine the full print history, including early nozzle peaks.
"""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from math import isfinite, pi, sqrt
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from research import STUDIES
from reference.transport.planar_line import PlanarLine
from .print_mechanisms import CLOCK_LOSS, FROZEN_D, evaporation, role
from .print_water import SHEET_MASS_UG_MM2, read_rows, rmse
from .printed_line import CAPACITY_UG_MM2, DEPOSITION_WIDTH_MM


GEOMETRY = STUDIES / "print-geometry"
SAT_TO_MOISTURE = CAPACITY_UG_MM2 / SHEET_MASS_UG_MM2


def geometry_rows(name):
    with (GEOMETRY / name).open() as stream:
        return [{k: v if k in ("figure", "series") else float(v) for k, v in row.items()} for row in csv.DictReader(stream)]


def observations(*, longitudinal=False):
    records = []
    for row in read_rows("venditti-dynamics-water.csv"):
        records.append(dict(row, kind="cross_section", time_s=row["printed_length_mm"]/row["speed_mm_s"],
                            frequency_hz=1000., role=role(row)))
    for row in read_rows("venditti-dynamics-profile.csv"):
        records.append(dict(row, kind="profile", time_s=row["printed_length_mm"]/row["speed_mm_s"],
                            frequency_hz=1000.))
    for row in geometry_rows("wet-ends.csv"):
        repeated = row["figure"] == "3.6b" and row["frequency_hz"] in (300, 500)
        gaussian_fit = row["figure"] == "3.11a" and row["frequency_hz"] == 300 and row["time_s"] in (10, 50, 100)
        subset = "repeat" if repeated else "gaussian_fit" if gaussian_fit else "gaussian_reserved"
        records.append(dict(row, kind="wet_end", subset=subset))
    for row in geometry_rows("moisture-peaks.csv"):
        if row["series"] == "experiment":
            records.append(dict(row, kind="peak"))
    for row in geometry_rows("transient-peaks.csv"):
        records.append(dict(row, kind="centreline_peak"))
    if longitudinal:
        for row in geometry_rows("longitudinal-moisture.csv"):
            records.append(dict(row, kind="longitudinal"))
    for row in geometry_rows("visible-bounds.csv"):
        records.append(dict(row, kind="support", time_s=row["printed_length_mm"]/row["speed_mm_s"]))
    return records


def observe(line, row):
    kind = row["kind"]
    result = dict(row, edge_saturation=line.edge_saturation, balance_ug=line.water_balance_error_ug, supplied_ug=line.supplied_water_ug,
                  sheet_ug=line.pore_water_ug, surface_ug=line.surface_water_ug, evaporated_ug=line.evaporated_water_ug)
    if line.source_radius_mm is not None:
        result.update(source_radius_mm=line.source_radius_mm, max_source_radius_mm=line.max_source_radius_mm,
                      mean_source_radius_mm=line.mean_source_radius_mm,
                      source_expanded_mass_fraction=line.source_expanded_mass_fraction,
                      source_boundary_excess_ug=line.source_boundary_excess_ug)
    if kind == "peak":
        result["predicted_peak_excess_kg_kg"] = SAT_TO_MOISTURE * line.pore_saturation.max()
        result["predicted_at_nozzle_kg_kg"] = SAT_TO_MOISTURE * line.centre_saturation(0.)
    elif kind == "centreline_peak":
        result["predicted_centreline_peak_excess_kg_kg"] = SAT_TO_MOISTURE * line.pore_saturation[:, 0].max()
        result["predicted_at_nozzle_kg_kg"] = SAT_TO_MOISTURE * line.centre_saturation(0.)
    elif kind == "longitudinal":
        result["predicted_centre_excess_kg_kg"] = SAT_TO_MOISTURE * line.centre_saturation(row["x_downstream_mm"])
    elif kind in ("cross_section", "profile"):
        station = row["x_downstream_mm"]
        result["predicted_centre_excess_kg_kg"] = SAT_TO_MOISTURE * line.centre_saturation(station)
        result["predicted_water_fwhm_mm"] = line.pore_width_mm(station)
    else:
        threshold = row.get("min_excess_kg_kg", .1)
        left, right = line.wet_interval_mm(threshold / SAT_TO_MOISTURE)
        result.update(threshold_kg_kg=threshold, upstream_mm=left, downstream_mm=right)
        if kind == "wet_end":
            result["end_error_mm"] = (0. if right is None else right) - row["wet_end_mm"]
        else:
            for side in ("leftmost", "rightmost"):
                pos = row[side + "_visible_wet_x_mm"]
                result["predicted_at_" + side + "_kg_kg"] = SAT_TO_MOISTURE * line.centre_saturation(pos)
    return result


def make_line(speed, frequency, factor, dx_mm, dy_mm, drying, source="square", disk_radius_mm=None, target=.99,
              *, hydraulics=None, ambient_fraction=0., half_width_mm=8., x_margin_mm=14.):
    width = DEPOSITION_WIDTH_MM if disk_radius_mm is None else sqrt(pi) * disk_radius_mm
    options = {} if drying == "linear" else {"evaporation": evaporation(drying == "cooled")}
    line_type = PlanarLine
    if hydraulics is not None:
        from .contact_hydraulics import ContactPotential
        from reference.transport.hydraulic_line import HydraulicLine
        line_type = HydraulicLine
        options["hydraulic"] = ContactPotential(hydraulics, ambient=ambient_fraction, full_saturation=True)
    return line_type(
        .026 * frequency, speed, capacity_ug_mm2=CAPACITY_UG_MM2,
        diffusivity_mm2_s=FROZEN_D, surface_diffusivity_mm2_s=FROZEN_D, power=8,
        loss_per_s=CLOCK_LOSS if drying == "linear" else 0., longitudinal_factor=factor,
        source=source, source_target=target, footprint_mm=width,
        x_bounds_mm=(-x_margin_mm, 30.+x_margin_mm), half_width_mm=half_width_mm,
        dx_mm=dx_mm, dy_mm=dy_mm, **options,
    )


def advance_print(line, time, end, step, terminal_step_s, terminal_window_s):
    """Optionally resolve the last source doses more finely on the same evolving sheet."""
    if terminal_step_s is not None:
        cutoff = end - terminal_window_s
        if line.time_s < cutoff < time:
            line.advance_to(cutoff, max_step_s=step)
        if time > cutoff:
            step = min(step, terminal_step_s)
    line.advance_to(time, max_step_s=step)


def fit_radius_to_peak(rows, dx_mm, dy_mm, time_scale, drying, *, terminal_step_s=None,
                       terminal_window_s=16., **line_options):
    """Set one fixed disk radius from the unsaturated 100 Hz peak; all lengths stay reserved."""
    train, = (r for r in rows if r["kind"] == "peak" and r["series"] == "experiment"
              and (r["figure"], r["frequency_hz"], r["speed_mm_s"], r["time_s"]) == ("3.6a", 100., .05, 600.))
    speed = train["speed_mm_s"]
    step = min(.5, .25*DEPOSITION_WIDTH_MM/speed) * time_scale
    trials = []

    def residual(radius):
        line = make_line(speed, 100., 1., dx_mm, dy_mm, drying, "fixed_disk", radius, **line_options)
        advance_print(line, train["time_s"], train["time_s"], step, terminal_step_s, terminal_window_s)
        value = SAT_TO_MOISTURE * line.pore_saturation.max()
        trials.append(dict(radius_mm=radius, predicted_peak_kg_kg=value))
        return value - train["peak_excess_kg_kg"]

    # The measured peak is below saturation. The endpoints bracket the
    # resulting positive-to-negative peak residual on this material.
    radius = brentq(residual, DEPOSITION_WIDTH_MM/sqrt(pi), 2., xtol=.0005)
    return dict(radius_mm=radius, frequency_hz=100., speed_mm_s=speed, time_s=train["time_s"],
                measured_peak_kg_kg=train["peak_excess_kg_kg"], trials=trials)


def simulate_group(task, *, dx_mm, dy_mm, time_scale, drying, source="square", disk_radius_mm=None,
                   target=.99, terminal_step_s=None, terminal_window_s=16., **line_options):
    factor, speed, frequency, rows = task
    line = make_line(speed, frequency, factor, dx_mm, dy_mm, drying, source, disk_radius_mm, target, **line_options)
    readings = []
    # Resolve early water supply even for a fast pass.
    step = min(.5, .25*DEPOSITION_WIDTH_MM/speed) * time_scale
    times = sorted({r["time_s"] for r in rows})
    for time in times:
        advance_print(line, time, times[-1], step, terminal_step_s, terminal_window_s)
        readings.extend(observe(line, r) for r in rows if r["time_s"] == time)
    return factor, readings


def summarize(rows):
    scores = {}
    for role_name in ("width_fit", "reserved", "below_penetration"):
        cases = [r for r in rows if r["kind"] == "cross_section" and r["role"] == role_name]
        if cases:
            scores[role_name] = dict(n=len(cases), width_rmse_mm=rmse(cases, "water_fwhm_mm", "predicted_water_fwhm_mm"),
                                     centre_rmse_kg_kg=rmse(cases, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg"))
    profiles = [r for r in rows if r["kind"] == "profile" and r["x_downstream_mm"] != 20.]
    if profiles:
        scores["within_line_rmse_kg_kg"] = rmse(profiles, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg")
    longitudinal = [r for r in rows if r["kind"] == "longitudinal"]
    if longitudinal:
        scores["longitudinal_by_hz"] = {}
        for hz in sorted({r["frequency_hz"] for r in longitudinal}):
            group = [r for r in longitudinal if r["frequency_hz"] == hz]
            scores["longitudinal_by_hz"][hz] = dict(
                n=len(group), rmse_kg_kg=rmse(group, "centre_excess_kg_kg", "predicted_centre_excess_kg_kg"))
    peaks = [r for r in rows if r["kind"] == "peak"]
    if peaks:
        scores["frequency_peaks"] = dict(n=len(peaks),
            peak_rmse_kg_kg=rmse(peaks, "peak_excess_kg_kg", "predicted_peak_excess_kg_kg"))
    transfer_peaks = [r for r in peaks if r["frequency_hz"] != 100.]
    if transfer_peaks:
        scores["peaks_excluding_100_hz"] = dict(n=len(transfer_peaks), peak_rmse_kg_kg=rmse(
            transfer_peaks, "peak_excess_kg_kg", "predicted_peak_excess_kg_kg"))
    peak_series = [r for r in rows if r["kind"] == "centreline_peak"]
    if peak_series:
        scores["centreline_peak_series"] = dict(n=len(peak_series),
            nozzle_rmse_kg_kg=rmse(peak_series, "nozzle_excess_kg_kg", "predicted_at_nozzle_kg_kg"),
            peak_rmse_kg_kg=rmse(peak_series, "centreline_peak_excess_kg_kg", "predicted_centreline_peak_excess_kg_kg"))
    end_groups = {key: [r for r in rows if r.get("subset") == key] for key in ("gaussian_fit", "gaussian_reserved", "repeat")}
    end_groups["frequency_wet_ends"] = [r for r in rows if r["kind"] == "wet_end" and r["figure"] == "3.6b"]
    for group, group_rows in end_groups.items():
        if group_rows:
            scores[group] = dict(n=len(group_rows), wet_end_rmse_mm=np.sqrt(np.mean([r["end_error_mm"]**2 for r in group_rows])),
                                 no_detection=sum(r["downstream_mm"] is None for r in group_rows))
    return dict(scores=scores, max_balance_ug=max(abs(r["balance_ug"]) for r in rows),
                max_edge_saturation=max(r["edge_saturation"] for r in rows), observations=rows)


def plot_fields(path, dx_mm, dy_mm, time_scale, drying="linear", source="square", disk_radius_mm=None,
                target=.99, terminal_step_s=None, terminal_window_s=16., **line_options):
    import matplotlib.pyplot as plt

    ends = geometry_rows("wet-ends.csv")
    fig, axes = plt.subplots(2, 1, figsize=(9, 4.7), sharex=True, sharey=True, layout="constrained")
    for ax, hz, figure in zip(axes, (300, 1000), ("3.11a", "3.6b")):
        line = make_line(.05, hz, 1., dx_mm, dy_mm, drying, source, disk_radius_mm, target, **line_options)
        advance_print(line, 600., 600., .5*time_scale, terminal_step_s, terminal_window_s)
        saturation = line.pore_saturation.T
        moisture = SAT_TO_MOISTURE * np.vstack((saturation[::-1], saturation))
        y_edges = np.r_[-line.y_edges_mm[:0:-1], line.y_edges_mm]
        im = ax.pcolormesh(30. - line.x_edges_mm, y_edges, moisture, vmin=0., vmax=SAT_TO_MOISTURE,
                           rasterized=True, cmap="Blues")
        x = 30. - line.x_centres_mm
        y = (y_edges[1:] + y_edges[:-1])/2
        if moisture.min() < .1 < moisture.max():
            ax.contour(x, y, moisture, levels=[.1], colors=["#164f72"], linewidths=.9)
        observed = next(r["wet_end_mm"] for r in ends if r["figure"] == figure and
                        r["frequency_hz"] == hz and r["time_s"] == 600)
        predicted = line.wet_interval_mm(.1/SAT_TO_MOISTURE)[1]
        ax.scatter([observed], [0.], s=46, marker="D", color="#b24e14", edgecolors="white",
                   zorder=4, label="Measured downstream wet end")
        ax.axvline(30., color=".35", linewidth=.95, linestyle="--", label="Print start")
        end_label = "no simulated crossing" if predicted is None else f"simulated {predicted:.1f} mm"
        ax.set(title=f"{hz} Hz    •    measured end {observed:.1f} mm, {end_label}",
               ylabel="Across (mm)", ylim=(-3.6, 3.6), xlim=(-2.5, 41.), aspect="equal")
    axes[-1].set_xlabel("Distance behind the nozzle after a 30 mm pass (mm)")
    fig.colorbar(im, ax=axes, label="Simulated excess water in sheet (kg/kg)", shrink=.9)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dx", type=float, help="longitudinal cell length in mm (0.12 with --hydraulics, otherwise 0.2)")
    parser.add_argument("--dy", type=float, help="transverse cell length in mm (0.06 with --hydraulics, otherwise 0.1)")
    parser.add_argument("--time-scale", type=float, help="maximum step multiplier (0.5 with --hydraulics, otherwise 1)")
    parser.add_argument("--terminal-step", type=float,
                        help="cap time step near the end of each print (1/128 s with --hydraulics)")
    parser.add_argument("--terminal-window", type=float, help="duration of terminal refinement in seconds (default 16)")
    parser.add_argument("--factor", type=float, choices=(0., 1.), action="append",
                        help="longitudinal mobility relative to transverse (default: both)")
    parser.add_argument("--speed", type=float, action="append", help="run selected observed speeds only")
    parser.add_argument("--frequency", type=float, action="append", help="run selected observed frequencies only")
    parser.add_argument("--time", type=float, action="append", help="evaluate only observations at this print time in seconds")
    parser.add_argument("--drying", choices=("linear", "isothermal", "cooled"), default="linear")
    parser.add_argument("--source", choices=("square", "fixed_disk", "adaptive_disk"), default="square")
    parser.add_argument("--hydraulics", choices=("power", "matched", "text", "table"),
                        help="use local face conductances for the frozen power law or a published hydraulic law")
    parser.add_argument("--ambient-fraction", type=float, default=0.,
                        help="ambient share of absolute capacity in the published hydraulic law")
    parser.add_argument("--half-width", type=float, help="outer transverse wall distance (14 mm for table, otherwise 8)")
    parser.add_argument("--x-margin", type=float, help="extra sheet at both ends (20 mm for table, otherwise 14)")
    parser.add_argument("--longitudinal-profiles", action="store_true",
                        help="also score the measured centreline profiles in Fig. 3.5a")
    radii = parser.add_mutually_exclusive_group()
    radii.add_argument("--disk-radius", type=float, help="fixed or minimum radius in mm (default: disk of equal area)")
    radii.add_argument("--match-100hz-peak", action="store_true",
                       help="use the radius fitted to the 100 Hz peak at 600 s with a fixed disk and isotropic transport")
    parser.add_argument("--source-target", type=float, default=.99, help="adaptive-disk target fraction of internal capacity")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--plot", type=Path, help="draw 300 and 1000 Hz isotropic water distributions at 600 s")
    args = parser.parse_args()
    hydraulic_defaults = dict(dx=.12, dy=.06, time_scale=.5, terminal_step=1./128.)
    defaults = hydraulic_defaults if args.hydraulics else dict(dx=.2, dy=.1, time_scale=1.)
    defaults.update(half_width=14. if args.hydraulics == "table" else 8.,
                    x_margin=20. if args.hydraulics == "table" else 14.)
    for key, value in defaults.items():
        if getattr(args, key) is None:
            setattr(args, key, value)
    if args.disk_radius is not None and (args.source == "square" or not isfinite(args.disk_radius) or args.disk_radius <= 0):
        parser.error("--disk-radius requires a disk source and a positive finite radius")
    if not 0 < args.source_target <= 1 or (args.source != "adaptive_disk" and args.source_target != .99):
        parser.error("--source-target must be in (0, 1] and applies to an adaptive disk")
    if not all(isfinite(v) and v > 0 for v in (args.dx, args.dy, args.time_scale)) or args.jobs < 1:
        parser.error("Cell sizes, time scale and number of jobs must be positive")
    if not 0 <= args.ambient_fraction < 1 or (args.ambient_fraction and args.hydraulics in (None, "power")):
        parser.error("--ambient-fraction requires published hydraulics and a fraction in [0,1)")
    if not all(isfinite(v) and v > 0 for v in (args.half_width, args.x_margin)):
        parser.error("Domain lengths must be finite and positive")
    if any(v is not None and (not isfinite(v) or v <= 0.) for v in (args.terminal_step, args.terminal_window)):
        parser.error("Terminal time step and window must be positive and finite")
    if args.terminal_window is not None and args.terminal_step is None:
        parser.error("--terminal-window requires --terminal-step")
    line_options = dict(hydraulics=args.hydraulics, ambient_fraction=args.ambient_fraction,
                        half_width_mm=args.half_width, x_margin_mm=args.x_margin)
    run_options = dict(line_options, terminal_step_s=args.terminal_step, terminal_window_s=args.terminal_window or 16.)
    all_rows = observations(longitudinal=args.longitudinal_profiles)
    rows = [r for r in all_rows if not args.time or r["time_s"] in args.time]
    groups = {(r["speed_mm_s"], r["frequency_hz"]) for r in rows
              if (not args.speed or r["speed_mm_s"] in args.speed) and
                 (not args.frequency or r["frequency_hz"] in args.frequency)}
    if args.match_100hz_peak and args.source == "square":
        parser.error("--match-100hz-peak requires a disk source")
    if not groups:
        parser.error("No observations match the selected speeds, frequencies and times")
    fit = None
    if args.match_100hz_peak:
        fit = fit_radius_to_peak(all_rows, args.dx, args.dy, args.time_scale, args.drying, **run_options)
        args.disk_radius = fit["radius_mm"]
    factors = sorted(set(args.factor or [0., 1.]))
    tasks = [(f, v, hz, [r for r in rows if r["speed_mm_s"] == v and r["frequency_hz"] == hz])
             for f in factors for v, hz in sorted(groups)]
    simulate = partial(simulate_group, dx_mm=args.dx, dy_mm=args.dy, time_scale=args.time_scale, drying=args.drying,
                       source=args.source, disk_radius_mm=args.disk_radius, target=args.source_target, **run_options)
    if args.jobs == 1:
        responses = [simulate(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            responses = list(pool.map(simulate, tasks))
    cases = {f: summarize([row for factor, readings in responses if factor == f for row in readings]) for f in factors}
    if args.plot:
        plot_fields(args.plot, args.dx, args.dy, args.time_scale, args.drying, args.source, args.disk_radius,
                    args.source_target, **run_options)
    source_info = {"source": args.source}
    if args.hydraulics is not None or (args.half_width, args.x_margin) != (8., 14.):
        source_info.update(line_options)
    if args.terminal_step is not None:
        source_info.update(terminal_step_s=args.terminal_step, terminal_window_s=run_options["terminal_window_s"])
    if args.source != "square":
        source_info["minimum_disk_radius_mm"] = args.disk_radius or DEPOSITION_WIDTH_MM/sqrt(pi)
    if fit is not None:
        source_info["radius_calibration"] = fit
    if args.source == "adaptive_disk":
        source_info["source_target"] = args.source_target
    print(json.dumps(dict(**source_info, drying=args.drying, dx_mm=args.dx, dy_mm=args.dy, time_scale=args.time_scale, cases=cases), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
