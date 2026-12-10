# SPDX-License-Identifier: MPL-2.0
"""Rath et al. Figure S1A, continuous red-dye input on presaturated nitrocellulose."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import erfc, erfcx

from research import STUDIES
from reference.transport.solute import SoluteStrip
from reference.transport.water import Paper, SaturatedFlowStrip


DATA = STUDIES / "paired-dye/nc-red-crossings.csv"
D_MM2_S = 1.667e-4
D_SPREAD_MM2_S = .76e-4
FIT_TIMES_S = (600, 1200, 1800)
LEVELS = (.2, .5, .8)


def step_profile(x_mm, time_s, diffusivity_mm2_s, velocity_mm_s):
    """Ogata–Banks half-line solution for a constant inlet switched from zero to one."""
    width = 2 * np.sqrt(diffusivity_mm2_s * time_s)
    z = (np.asarray(x_mm) - velocity_mm_s*time_s) / width
    w = (np.asarray(x_mm) + velocity_mm_s*time_s) / width
    # exp(v*x/D) * erfc(w) = exp(-z**2) * erfcx(w), stable far downstream.
    return .5 * (erfc(z) + np.exp(-z*z) * erfcx(w))


def crossing(time_s, level, diffusivity_mm2_s, velocity_mm_s):
    distance = velocity_mm_s*time_s + 20*np.sqrt(diffusivity_mm2_s*time_s)
    return brentq(lambda x: step_profile(x, time_s, diffusivity_mm2_s, velocity_mm_s) - level,
                  0., distance)


def fit_velocity(observations, diffusivity_mm2_s):
    def loss(velocity):
        errors = [crossing(t, .5, diffusivity_mm2_s, velocity) - observations[t][.5]
                  for t in FIT_TIMES_S]
        return np.mean(np.square(errors))

    # The paper reports fitted magnitudes below 5e-5 m/s for all three dyes.
    result = minimize_scalar(loss, bounds=(0., .05), method="bounded", options={"xatol": 1e-12})
    if not result.success or result.x >= .05-1e-8:
        raise RuntimeError("Drift fit failed or reached the published upper bound")
    return 0. if loss(0.) <= result.fun else float(result.x)


def fit_apparent_dispersion(observations):
    """Fit a profile-specific broadening coefficient using early measured flank offsets."""
    flanks = [(t, level, x - observations[t][.5]) for t in FIT_TIMES_S
              for level, x in observations[t].items() if level != .5]
    if not flanks:
        raise ValueError("Early profile flanks are required to fit apparent dispersion")

    def loss(log_d):
        d = np.exp(log_d)
        v = fit_velocity(observations, d)
        midpoints = {t: crossing(t, .5, d, v) for t in FIT_TIMES_S}
        errors = [crossing(t, level, d, v) - midpoints[t] - offset for t, level, offset in flanks]
        return np.mean(np.square(errors))

    # Start at the reported mean and twice that value; Brent brackets the
    # optimum along log D and preserves a positive coefficient throughout.
    result = minimize_scalar(loss, bracket=np.log([D_MM2_S, 2*D_MM2_S]), method="brent")
    if not result.success:
        raise RuntimeError("Early flank fit failed")
    d = float(np.exp(result.x))
    return d, fit_velocity(observations, d)


def read_observations(path=DATA):
    rows = np.atleast_1d(np.genfromtxt(path, delimiter=",", names=True))
    data = {}
    for row in rows:
        t, level = int(row["time_s"]), float(row["concentration_ratio"])
        if level in data.setdefault(t, {}):
            raise ValueError("Duplicate time and concentration level")
        data[t][level] = float(row["x_mm"])
    return data


def comparison(observations, velocity, diffusivity=D_MM2_S):
    def rmse(errors):
        return float(np.sqrt(np.mean(np.square(errors)))) if errors else None

    profiles = []
    for t, measured in sorted(observations.items()):
        predicted = {level: crossing(t, level, diffusivity, velocity) for level in LEVELS}
        measured_width = measured[.2] - measured[.8] if .2 in measured and .8 in measured else None
        profiles.append({
            "time_s": t, "observed_crossings_mm": measured, "predicted_crossings_mm": predicted,
            "observed_width_mm": measured_width, "predicted_width_mm": predicted[.2] - predicted[.8],
        })
    summary = {}
    for split in ("early", "late"):
        group = [p for p in profiles if (p["time_s"] in FIT_TIMES_S) == (split == "early")]
        errors50 = [p["predicted_crossings_mm"][.5] - p["observed_crossings_mm"][.5] for p in group]
        widths = [p["predicted_width_mm"] - p["observed_width_mm"] for p in group
                  if p["observed_width_mm"] is not None]
        summary[split] = {"midpoint_rmse_mm": rmse(errors50), "width_rmse_mm": rmse(widths),
                          "width_count": len(widths)}
    return {"velocity_mm_s": velocity, "profiles": profiles, **summary}


def numerical_check(times, velocity, dx_mm, dt_s, length_mm=40.):
    # The downstream camera window is 40 mm. Unit saturated pore cross
    # section scales every mass equally and cancels from normalised profiles.
    water = SaturatedFlowStrip(Paper(0., 0., 1., 1.), length_mm=length_mm, width_mm=1.,
                               cells=round(length_mm/dx_mm), velocity_mm_s=velocity)
    dye = SoluteStrip(water, diffusivity_mm2_s=D_MM2_S)
    errors50, errors_width = [], []
    for t in sorted(times):
        dye.advance_to(t, max_step_s=dt_s, supplied=True)
        x = np.r_[0., water.centres_mm]
        c = np.r_[1., dye.concentration]
        if c[-1] >= min(LEVELS):
            raise ValueError("Gradient reached the end of the numerical strip")
        numerical = np.interp(LEVELS, c[::-1], x[::-1])
        analytic = [crossing(t, level, D_MM2_S, velocity) for level in LEVELS]
        error = numerical - analytic
        errors50.append(abs(error[1]))
        errors_width.append(abs(error[0] - error[2]))
    return {
        "dx_mm": water.dx_mm, "dt_s": dt_s, "length_mm": length_mm,
        "max_midpoint_error_mm": max(errors50), "max_width_error_mm": max(errors_width),
        "terminal_concentration_ratio": float(c[-1]),
        "relative_dye_balance_error": abs(dye.balance_error) / dye.supplied_mass,
        "water_balance_error_mg": water.balance_error_mg,
    }


def plot_comparison(report, path):
    import matplotlib.pyplot as plt

    fig, (position, width) = plt.subplots(1, 2, figsize=(8.6, 3.7), sharex=True)
    for case, label, colour, style in (
        ("diffusion", "Diffusion only", "#777777", ":"),
        ("drift", "Drift + reported diffusivity", "#0072b2", "-"),
        ("apparent_dispersion", "Drift + fitted dispersion", "#d55e00", "--"),
    ):
        profiles = report[case]["profiles"]
        time = [row["time_s"] / 60 for row in profiles]
        position.plot(time, [p["predicted_crossings_mm"][.5] for p in profiles], style,
                      color=colour, label=label)
        width.plot(time, [p["predicted_width_mm"] for p in profiles], style, color=colour)
    observations = report["drift"]["profiles"]
    time = [row["time_s"] / 60 for row in observations]
    position.scatter(time, [p["observed_crossings_mm"][.5] for p in observations], facecolor="white",
                     edgecolor="#202020", label="Measured", zorder=3)
    width.scatter(time, [p["observed_width_mm"] for p in observations], facecolor="white",
                  edgecolor="#202020", zorder=3)
    for ax in (position, width):
        ax.set(xlim=(8, 62), ylim=(0, None), xlabel="Time after dye introduction (min)", xticks=time)
        ax.axvspan(35., 62., color="#eff3f6", zorder=-1)
        ax.text(.56, .95, "Later profiles", transform=ax.transAxes, va="top", fontsize=9)
        ax.grid(axis="y", color=".90", linewidth=.6)
        ax.spines[["top", "right"]].set_visible(False)
    position.set_ylabel("Dye midpoint from inlet (mm)")
    width.set_ylabel("80%–20% transition width (mm)")
    handles, labels = position.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, .13, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refine", action="store_true", help="run the space/time convergence checks")
    parser.add_argument("--plot", type=Path, help="plot the measured and predicted midpoint and width")
    args = parser.parse_args()
    observations = read_observations()
    velocity = fit_velocity(observations, D_MM2_S)
    result = {"diffusivity_mm2_s": D_MM2_S, "drift_fit_times_s": FIT_TIMES_S,
              "diffusion": comparison(observations, 0.), "drift": comparison(observations, velocity)}
    d_app, v_app = fit_apparent_dispersion(observations)
    result["apparent_dispersion"] = {"dispersion_mm2_s": d_app, **comparison(observations, v_app, d_app)}
    result["diffusivity_sensitivity"] = []
    for d in (D_MM2_S - D_SPREAD_MM2_S, D_MM2_S + D_SPREAD_MM2_S):
        u = fit_velocity(observations, d)
        result["diffusivity_sensitivity"].append(
            {"diffusivity_mm2_s": d, **comparison(observations, u, d)})
    if args.refine:
        result["solver_checks"] = [numerical_check(observations, velocity, dx, dt)
                                   for dx, dt in ((.04, 1.), (.02, .5), (.01, .25), (.005, .125))]
    if args.plot:
        plot_comparison(result, args.plot)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
