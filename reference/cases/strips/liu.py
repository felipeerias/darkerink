# SPDX-License-Identifier: MPL-2.0
"""Run the water solver against Liu et al.'s digitised height and balance readings."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from research import STUDIES
from reference.transport.water import Paper, WaterStrip


DATA = STUDIES / "transport/liu.csv"
LENGTH_MM = 50.0
FIT_WIDTH_MM = 5
FRONT_THRESHOLD = 0.10
# Frozen values from --refit. Model constants belong to this strip and observable.
LIU_PAPER = Paper(diffusivity_mm2_s=.56435734, loss_per_s=.001710033, pore_fraction=1., thickness_mm=.15)
UNCONSTRAINED_PORE_FRACTION = 1.310334
# Dry thickness (mm) and catalogue basis weight (mg/mm²). The paired extremes
# bound water storage per area under the same solid-cellulose assumption.
CATALOGUE_GEOMETRIES = {"low": (.143, .084), "nominal": (.150, .080), "high": (.157, .076)}

# Fit to balance readings first, then to the camera heights on the 5 mm strip.
# Frozen coefficients keep ordinary evaluation independent of the optimizer.
CATALOGUE_FITS = {
    2: (1.82808300711, .000772827273806, .665461169975),
    4: (1.71175874392, .00112584661469, .708628174376),
    8: (1.63105463761, .00125109937630, .751185812879),
}


def simulate(paper, width, times, cells, step_s, profiles=False, *, threshold=FRONT_THRESHOLD):
    strip = WaterStrip(paper, length_mm=LENGTH_MM, width_mm=width, cells=cells)
    samples = []
    for t in times:
        strip.advance_to(float(t), max_step_s=step_s, supplied=True)
        sample = {
            "time_s": strip.time_s,
            "front_mm": strip.front_mm(threshold),
            "front_at_5pct_mm": strip.front_mm(.05),
            "front_at_20pct_mm": strip.front_mm(.20),
            "stored_mg": strip.stored_mg,
            "supplied_mg": strip.supplied_mg,
            "evaporated_mg": strip.evaporated_mg,
            "balance_error_mg": strip.balance_error_mg,
        }
        if profiles:
            sample["cell_saturation"] = strip.saturation.tolist()
        samples.append(sample)
    return samples


def calibrate(rows, power=2, threshold=FRONT_THRESHOLD):
    # Fit height first on one geometry, then use the linear scaling of mass
    # with porosity. An impossible pore capacity remains visible in the report.
    train = rows[rows["width_mm"] == FIT_WIDTH_MM]
    times = train["time_s"]

    def simulation(log_rates):
        d, k = np.exp(log_rates)
        paper = Paper(d, k, 1.0, LIU_PAPER.thickness_mm, power)
        return simulate(paper, FIT_WIDTH_MM, times, cells=200, step_s=.25, threshold=threshold)

    def residual(log_rates):
        return np.array([s["front_mm"] for s in simulation(log_rates)]) - train["height_mm"]

    opt = least_squares(residual, np.log([.6, .001]), bounds=(np.log([.02, 1e-7]), np.log([8., .03])))
    if not opt.success or opt.active_mask.any():
        raise RuntimeError(f"Height fit failed or reached a search bound: {opt.message}")
    full = np.array([s["stored_mg"] for s in simulation(opt.x)])
    capacity = float(full @ train["mass_mg"] / (full @ full))
    d, k = np.exp(opt.x)
    return Paper(d, k, min(capacity, 1.), LIU_PAPER.thickness_mm, power), capacity


def calibrate_with_capacity(rows, power, pore_fraction, thickness_mm):
    """Fit rates on balance data; identify a single camera contour on the same width."""
    train = rows[rows["width_mm"] == FIT_WIDTH_MM]
    times = train["time_s"]

    def paper_at(log_rates):
        return Paper(*np.exp(log_rates), pore_fraction, thickness_mm, power)

    def mass_error(log_rates):
        samples = simulate(paper_at(log_rates), FIT_WIDTH_MM, times, 200, .25)
        return np.array([s["stored_mg"] for s in samples]) - train["mass_mg"]

    fit = least_squares(mass_error, np.log([1.2, .001]), bounds=(np.log([.02, 1e-7]), np.log([8., .03])))
    if not fit.success or fit.active_mask.any():
        raise RuntimeError(f"Mass fit failed or reached a search bound: {fit.message}")
    paper = paper_at(fit.x)
    strip = WaterStrip(paper, length_mm=LENGTH_MM, width_mm=FIT_WIDTH_MM, cells=200)
    profiles = []
    for t in times:
        strip.advance_to(float(t), max_step_s=.25, supplied=True)
        profiles.append(strip.saturation)

    return paper, fit_front_threshold(strip, profiles, train["height_mm"])


def fit_front_threshold(strip, profiles, heights):
    """Least-squares contour shared by all the supplied-strip snapshots."""
    # Between consecutive cell saturations each interpolated height is affine
    # in the threshold. At the far tip it can jump when the last cell qualifies.
    lo, hi = 1e-6, 1 - 1e-6
    values = np.unique(profiles)
    breaks = np.r_[lo, values[(values > lo) & (values < hi)], hi]

    def residual(threshold):
        return np.array([strip.front_in_profile(s, threshold, supplied=True) for s in profiles]) - heights

    first = residual(lo)
    best_loss, best_threshold = first @ first, lo
    for left, right in zip(breaks[:-1], breaks[1:]):
        # Equality belongs to the wetter side of the crossing.
        left = np.nextafter(left, right)
        start = residual(left)
        change = residual(right) - start
        norm = change @ change
        fraction = np.clip(-(start @ change) / norm, 0., 1.) if norm else 0.
        error = start + fraction * change
        loss = error @ error
        if loss < best_loss:
            best_loss, best_threshold = loss, left + fraction * (right - left)
    return float(best_threshold)


def benchmark(rows, paper, cells, step_s, profiles, *, threshold=FRONT_THRESHOLD):
    report = {}
    for width in (FIT_WIDTH_MM, 2, 10):
        group = rows[rows["width_mm"] == width]
        samples = simulate(paper, width, group["time_s"], cells, step_s, profiles, threshold=threshold)
        for row, sample in zip(group, samples):
            for simulated, measured in (("front_mm", "height_mm"), ("stored_mg", "mass_mg")):
                sample["observed_" + measured] = float(row[measured])
                sample[simulated + "_error"] = sample[simulated] - row[measured]
        metrics = {}
        for key in ("front_mm", "stored_mg"):
            errors = np.array([sample[key + "_error"] for sample in samples])
            metrics[key] = {"signed_mean": float(errors.mean()), "rmse": float(np.sqrt(np.mean(errors**2)))}
        # Differencing the balance readings cancels a constant contact force.
        # Keep absolute mass and this conditional check separately in the report.
        mass_errors = [sample["stored_mg_error"] for sample in samples]
        metrics["last_minus_first_mass_error_mg"] = float(mass_errors[-1] - mass_errors[0])
        report[str(width)] = {"use": "calibration" if width == FIT_WIDTH_MM else "evaluation",
                              "errors": metrics, "samples": samples}
    return report


def plot_comparison(groups, path):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), constrained_layout=True)
    for width, colour in (("2", "#007088"), ("5", "#735897"), ("10", "#ab5625")):
        samples = groups[width]["samples"]
        t = [s["time_s"] for s in samples]
        for ax, key, obs in ((axes[0], "front_mm", "observed_height_mm"),
                             (axes[1], "stored_mg", "observed_mass_mg")):
            ax.plot(t, [s[key] for s in samples], color=colour, lw=1.4, alpha=.85)
            ax.scatter(t, [s[obs] for s in samples], s=18, facecolors="white",
                       edgecolors=colour, label=f"{width} mm" + (" (fit)" if width == "5" else ""))
    for ax, title, unit in zip(axes, ("Wet-front height", "Water retained"), ("mm", "mg")):
        ax.set(xlabel="Time (s)", ylabel=unit, title=title)
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].legend(frameon=False)
    fig.suptitle("Grade 102 filter paper   ·   circles measured, lines simulated")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refit", action="store_true", help="repeat calibration on the 5 mm strip")
    parser.add_argument("--power", type=int, choices=(2, 4, 8), default=2,
                        help="exponent of saturation in the transport potential")
    parser.add_argument("--threshold", type=float,
                        help="height-first saturation assigned to the camera front (default 0.1)")
    parser.add_argument("--catalogue-capacity", choices=CATALOGUE_GEOMETRIES, nargs="?", const="nominal",
                        help="estimate dry porosity from paper dimensions, then fit transport to mass and the camera contour to height")
    parser.add_argument("--cells", type=int, default=400)
    parser.add_argument("--step-s", type=float, default=.125)
    parser.add_argument("--profiles", action="store_true", help="include cell-averaged saturations at each time")
    parser.add_argument("--plot", type=Path, help="save a measured versus simulated figure (requires Matplotlib)")
    args = parser.parse_args()
    if args.cells < 2 or not np.isfinite(args.step_s) or args.step_s <= 0:
        parser.error("Expected at least two cells and a finite positive time step")
    if args.catalogue_capacity and args.threshold is not None:
        parser.error("--catalogue-capacity infers the threshold; omit --threshold")
    threshold = FRONT_THRESHOLD if args.threshold is None else args.threshold
    if not 0 < threshold < 1:
        parser.error("--threshold must be strictly between 0 and 1")
    rows = np.genfromtxt(DATA, names=True, delimiter=",")
    paper = LIU_PAPER
    report = {"unconstrained_pore_fraction": UNCONSTRAINED_PORE_FRACTION}
    if args.catalogue_capacity:
        thickness, basis_weight = CATALOGUE_GEOMETRIES[args.catalogue_capacity]
        pore_fraction = 1 - basis_weight / (thickness * 1.5)
        if args.refit or args.catalogue_capacity != "nominal":
            paper, threshold = calibrate_with_capacity(rows, args.power, pore_fraction, thickness)
        else:
            d, k, threshold = CATALOGUE_FITS[args.power]
            paper = Paper(d, k, pore_fraction, thickness, args.power)
        report = {"calibration": "catalogue dry capacity, transport fitted to mass, camera threshold fitted to height",
                  "capacity_case": args.catalogue_capacity, "dry_basis_weight_mg_per_mm2": basis_weight}
    elif args.refit or (args.power, threshold) != (2, FRONT_THRESHOLD):
        paper, report["unconstrained_pore_fraction"] = calibrate(rows, args.power, threshold)
    try:
        report.update(material=asdict(paper), length_mm=LENGTH_MM, cells=args.cells,
                      max_step_s=args.step_s, threshold=threshold,
                      observations_by_width_mm=benchmark(rows, paper, args.cells, args.step_s,
                                                         args.profiles, threshold=threshold))
    except ValueError as err:
        parser.error(str(err))
    if args.plot:
        plot_comparison(report["observations_by_width_mm"], args.plot)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
