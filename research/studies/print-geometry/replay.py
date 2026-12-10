# SPDX-License-Identifier: MPL-2.0
"""Compare longitudinal wet ends with the support of a moving source and 2D diffusion."""

import argparse
import csv
import json
from math import exp, inf, log, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar


HERE = Path(__file__).resolve().parent
SHEET_MASS = 77.  # µg/mm² of ambient-equilibrated paper
HOLDING_CAPACITY = 94.  # µg/mm² added water
END_THRESHOLD = .1  # kg added water / kg ambient-equilibrated paper
CLOCK = .000198  # s⁻¹, width-derived mobile-pool clock
NOZZLE_FWHM = .2  # mm, assumed circular Gaussian deposition FWHM
D_BOUNDS = (.00001, 2.)  # mm²/s
FIT_TIMES = (10., 50., 100.)


def read_rows(name):
    with (HERE / name).open() as source:
        return [{key: value if key == "figure" else float(value) for key, value in row.items()}
                for row in csv.DictReader(source)]


class MovingPrint:
    """Finite continuous deposition, isotropic linear dispersion and first-order water loss."""

    def __init__(self, speed, time, rate, diffusivity, loss=CLOCK, fwhm=NOZZLE_FWHM, order=8):
        if min(speed, time, rate, diffusivity, loss) < 0 or fwhm <= 0 or order < 2:
            raise ValueError("Nonnegative physical coefficients, positive footprint and order >= 2 required")
        self.length = speed*time
        self.sigma = fwhm / sqrt(8*log(2))
        self.max_sigma = sqrt(self.sigma**2 + 2*diffusivity*time)
        # Break up the forward travel and relative change of variance before
        # evaluating the smooth Gaussian mixture by Gauss–Legendre quadrature.
        nodes, weights = np.polynomial.legendre.leggauss(order)
        edges = [0.]
        while edges[-1] < time:
            variance = self.sigma**2 + 2*diffusivity*edges[-1]
            width_time = variance/(2*diffusivity) if diffusivity else inf
            travel_time = sqrt(variance)/speed if speed else inf
            decay_time = 1/loss if loss else inf
            edges.append(min(time, edges[-1] + min(width_time, travel_time, decay_time)))
        left = np.array(edges[:-1])
        dt = np.diff(edges)
        age = (left[:, None] + .5*(nodes+1)*dt[:, None]).ravel()
        self.centres = speed*age
        self.variance = self.sigma**2 + 2*diffusivity*age
        source = .5 * rate * (weights*dt[:, None]).ravel() * np.exp(-loss*age)
        self.density_weights = source/(2*pi*self.variance)

    def density(self, x, y=0.):
        """Added water per area in µg/mm². Coordinates use the nozzle frame."""
        return float(np.dot(self.density_weights,
                            np.exp(-((x-self.centres)**2 + y*y)/(2*self.variance))))

    def transverse_fwhm(self, x):
        centre = self.density(x)
        if centre == 0.:
            return None
        return 2*brentq(lambda y: self.density(x, y)-centre/2, 0., 2*self.max_sigma)

    def wet_interval(self, excess=END_THRESHOLD):
        if excess <= 0:
            raise ValueError("A positive moisture threshold is required")
        level = excess*SHEET_MASS
        # Each Gaussian decreases outside the deposited segment. Find all
        # resolved interior maxima to bracket the outermost detected wet points.
        scan = np.linspace(0., self.length, max(2, int(np.ceil(self.length/self.sigma))+1))
        values = np.array([self.density(x) for x in scan])
        peaks = [(scan[0], values[0]), (scan[-1], values[-1])]
        for i in np.flatnonzero((values[1:-1] > values[:-2]) & (values[1:-1] >= values[2:])) + 1:
            opt = minimize_scalar(lambda x: -self.density(x), bounds=(scan[i-1], scan[i+1]),
                                  method="bounded", options={"xatol": 1e-8})
            peaks.append((opt.x, -opt.fun))
        peak = float(max(p[1] for p in peaks))
        wet = sorted(x for x, value in peaks if value >= level)
        if not wet:
            return None, None, peak/SHEET_MASS
        margin = self.max_sigma
        while self.density(-margin) >= level or self.density(self.length+margin) >= level:
            margin *= 2
        left = brentq(lambda x: self.density(x)-level, -margin, wet[0])
        right = brentq(lambda x: self.density(x)-level, wet[-1], self.length+margin)
        return left, right, peak/SHEET_MASS


def moving_print(row, diffusivity, loss, fwhm, order):
    # The source weighed 26 µg/s at 1000 Hz. Frequency scaling assumes
    # constant delivered mass per drop at the other drive frequencies.
    speed = row["speed_mm_s"]
    time = row["time_s"] if "time_s" in row else row["printed_length_mm"]/speed
    return MovingPrint(speed, time, .026*row["frequency_hz"], diffusivity, loss, fwhm, order)


def role(row):
    if row["figure"] == "3.6b" and row["frequency_hz"] in (300., 500.):
        return "repeated_condition"
    if row["figure"] == "3.11a" and row["frequency_hz"] == 300. and row["time_s"] in FIT_TIMES:
        return "fit"
    return "reserved"


def compare_author_simulation(observed, simulated):
    keys = ("figure", "speed_mm_s", "frequency_hz", "time_s")
    observed_ends = {tuple(r[k] for k in keys): r["wet_end_mm"] for r in observed}
    matches = []
    for row in simulated:
        measured = observed_ends.get(tuple(row[k] for k in keys))
        if measured is not None:
            error = row["author_simulated_wet_end_mm"] - measured
            matches.append(dict(row, measured_wet_end_mm=measured, error_mm=error))
    return {"matched_settings": matches,
            "rmse_mm": sqrt(np.mean([r["error_mm"]**2 for r in matches])),
            "mae_mm": float(np.mean([abs(r["error_mm"]) for r in matches]))}


def calibrate(rows, loss, fwhm, order):
    train = [r for r in rows if role(r) == "fit"]
    if len(train) != len(FIT_TIMES):
        raise ValueError("Missing 300 Hz time-series fit markers")

    def mse(log_d):
        total = 0.
        for r in train:
            _, end, _ = moving_print(r, exp(log_d), loss, fwhm, order).wet_interval()
            total += ((end or 0.) - r["wet_end_mm"])**2
        return total/len(train)

    # Increasing D extends the footprint and dilutes the threshold signal.
    # Search both behaviours, including the limits and interior minima.
    logs = np.linspace(*np.log(D_BOUNDS), 65)
    vals = np.array([mse(v) for v in logs])
    candidates = [(vals[0], logs[0]), (vals[-1], logs[-1])]
    for i in np.flatnonzero((vals[1:-1] < vals[:-2]) & (vals[1:-1] <= vals[2:])) + 1:
        opt = minimize_scalar(mse, bounds=(logs[i-1], logs[i+1]), method="bounded")
        candidates.append((opt.fun, opt.x))
    return exp(min(candidates)[1])


def evaluate(rows, bounds, diffusivity, loss, fwhm, order):
    ends = []
    for row in rows:
        run = moving_print(row, diffusivity, loss, fwhm, order)
        _, end, peak = run.wet_interval()
        # A dry line has zero observable length. Keep the detection flag so
        # that this convention is visible in reported errors.
        ends.append(dict(row, role=role(row), predicted_end_mm=end, peak_kg_kg=peak,
                         error_mm=(end or 0.)-row["wet_end_mm"],
                         measured_excess_past_print_mm=row["wet_end_mm"]-run.length))
    supports = []
    for row in bounds:
        run = moving_print(row, diffusivity, loss, fwhm, order)
        left, right, peak = run.wet_interval(row["min_excess_kg_kg"])
        supports.append(dict(row, predicted_left_mm=left, predicted_right_mm=right,
                             predicted_at_left_kg_kg=run.density(row["leftmost_visible_wet_x_mm"])/SHEET_MASS,
                             predicted_at_right_kg_kg=run.density(row["rightmost_visible_wet_x_mm"])/SHEET_MASS,
                             peak_kg_kg=peak))
    scores = {}
    for group in ("fit", "reserved", "repeated_condition"):
        subset = [r for r in ends if r["role"] == group]
        lower = [max(0., r["measured_excess_past_print_mm"]-.1) for r in subset]
        scores[group] = {"count": len(subset), "rmse_mm": sqrt(np.mean([r["error_mm"]**2 for r in subset])),
                         "no_detectable_end": sum(r["predicted_end_mm"] is None for r in subset),
                         "peak_above_capacity": sum(r["peak_kg_kg"]*SHEET_MASS > HOLDING_CAPACITY for r in subset),
                         "independent_slice_min_rmse_mm_at_radius_0p1": sqrt(np.mean(np.square(lower))),
                         "beyond_radius_0p1_count": sum(v > 0. for v in lower)}
    # Check the resulting 2D field against the earlier transverse measurements.
    # Each observation was imaged after printing 30 mm, including at x = 20 mm.
    sections = []
    for row in read_rows("../transport/venditti-dynamics-water.csv"):
        run = moving_print(dict(row, frequency_hz=1000.), diffusivity, loss, fwhm, order)
        x = row["x_downstream_mm"]
        sections.append(dict(row, predicted_centre_kg_kg=run.density(x)/SHEET_MASS,
                             predicted_fwhm_mm=run.transverse_fwhm(x)))
    return {"diffusivity_mm2_s": diffusivity, "loss_per_s": loss, "footprint_fwhm_mm": fwhm,
            "quadrature_order": order, "scores": scores, "wet_ends": ends,
            "wet_support": supports, "transverse_sections": sections}


def plot(result, path):
    import matplotlib.pyplot as plt

    fig, (time_ax, frequency_ax) = plt.subplots(1, 2, figsize=(9.1, 4))
    rows = result["wet_ends"]
    for frequency, colour in ((300., "#245e8a"), (500., "#b74d23")):
        subset = [r for r in rows if r["figure"] == "3.11a" and r["frequency_hz"] == frequency]
        times = [r["time_s"] for r in subset]
        time_ax.plot(times, [r["predicted_end_mm"] for r in subset], color=colour)
        time_ax.scatter(times, [r["wet_end_mm"] for r in subset], facecolor="white", edgecolor=colour,
                        zorder=3, label=f"{frequency:g} Hz measured")
        fitted = [r for r in subset if r["role"] == "fit"]
        time_ax.scatter([r["time_s"] for r in fitted], [r["wet_end_mm"] for r in fitted],
                        facecolor=colour, edgecolor=colour, zorder=4)
    time_ax.plot(times, [.05*t for t in times], color=".4", linestyle="--", label="Printed length")
    time_ax.set(xlabel="Print time (s)", ylabel="Downstream wet end (mm)", title="Fixed paper speed of 0.05 mm/s")
    subset = [r for r in rows if r["figure"] == "3.6b"]
    frequencies = [r["frequency_hz"] for r in subset]
    frequency_ax.plot(frequencies, [r["predicted_end_mm"] for r in subset], color="#245e8a",
                      label="Moving-source diffusion")
    frequency_ax.scatter(frequencies, [r["wet_end_mm"] for r in subset], facecolor="white",
                         edgecolor=".2", zorder=3, label="Measured")
    frequency_ax.axhline(30., color=".4", linestyle="--")
    frequency_ax.set(xlabel="Drop frequency (Hz)", title="600 s after printing starts")
    for ax in (time_ax, frequency_ax):
        ax.set(xscale="log", yscale="log", ylim=(.045, 58))
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=".9")
    frequency_ax.set_xticks(frequencies, labels=[f"{f:g}" for f in frequencies])
    time_ax.set_xticks([1., 10., 100., 600.], labels=["1", "10", "100", "600"])
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loss", type=float, default=CLOCK)
    parser.add_argument("--fwhm", type=float, default=NOZZLE_FWHM)
    parser.add_argument("--order", type=int, default=8)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    rows = read_rows("wet-ends.csv")
    bounds = read_rows("visible-bounds.csv")
    diffusivity = calibrate(rows, args.loss, args.fwhm, args.order)
    result = evaluate(rows, bounds, diffusivity, args.loss, args.fwhm, args.order)
    result["published_model_comparison"] = compare_author_simulation(rows, read_rows("author-simulation.csv"))
    if args.plot:
        plot(result, args.plot)
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
