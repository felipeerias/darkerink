# SPDX-License-Identifier: MPL-2.0
"""Compare through-sheet penetration and thickness response on Nicasy's cellulose sheet."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import dawsn


DATA = Path(__file__).resolve().parents[1] / "studies/reference/depth"
TRANSIT_S = .065  # Observed arrival at the far face in phase I, reported in §3.2.1.
FIT_UNTIL_S = .4


def thickness_response(time_s, *, transit_s, rate_per_s=None):
    """Fraction of equilibrium thickness growth under a maintained wetting step.

    The square-root wet front arrives at normalized initial depth z at T*z².
    Each reached layer jumps to its wet strain when rate_per_s is None, or
    relaxes exponentially after its own arrival. The sheet thickness sums
    layer strains uniformly through the initial depth. T=0 wets all layers
    at once. This expression only describes loading with liquid.
    """
    t = np.asarray(time_s, dtype=float)
    if np.any(~np.isfinite(t) | (t < 0)) or not np.isfinite(transit_s) or transit_s < 0:
        raise ValueError("Times must be finite and nonnegative")
    reached = np.minimum(1., np.sqrt(t/transit_s)) if transit_s else (t > 0).astype(float)
    if rate_per_s is None:
        return reached
    if not np.isfinite(rate_per_s) or rate_per_s <= 0:
        raise ValueError("Expected a positive finite relaxation rate")
    if transit_s == 0.:
        return -np.expm1(-rate_per_s*t)
    # Integrate 1 - exp[-k(t-Tz²)] from z=0 to the reached depth. Dawson's
    # integral avoids the exponentially large factors in the erfi form.
    arg = np.sqrt(rate_per_s*transit_s) * reached
    ratio = np.divide(dawsn(arg), arg, out=np.ones_like(arg), where=arg > 0.)
    # Stable 1-Dawson(x)/x as t approaches zero.
    x2 = np.minimum(arg, .1)**2
    series = x2*(2/3 - x2*(4/15 - x2*(8/105 - x2*(16/945 - 32*x2/10395))))
    growth = np.where(arg < .1, series, 1.-ratio)
    age = rate_per_s * np.maximum(t-transit_s, 0.)
    return reached * (-np.expm1(-age) + np.exp(-age)*growth)


def fit_swelling(t, observed, *, transit_s, delayed, equilibrium_percent=None):
    """Fit a single equilibrium strain and optionally a local rate, on caller-selected times."""
    t, observed = np.asarray(t, dtype=float), np.asarray(observed, dtype=float)
    if t.shape != observed.shape or t.ndim != 1 or len(t) < (2 if delayed else 1):
        raise ValueError("The thickness fit requires paired observations")
    if np.any(~np.isfinite(observed)) or np.all(t == 0):
        raise ValueError("The thickness series needs finite values and a post-contact observation")

    def fit_at(rate):
        shape = thickness_response(t, transit_s=transit_s, rate_per_s=rate)
        amplitude = equilibrium_percent
        if amplitude is None:
            amplitude = max(0., float((shape @ observed) / (shape @ shape)))
        return amplitude, np.mean((amplitude*shape-observed)**2)

    rate = None
    if delayed:
        result = minimize_scalar(lambda log_k: fit_at(np.exp(log_k))[1], bounds=np.log([.001, 1000.]),
                                 method="bounded", options={"xatol": 1e-8})
        rate = float(np.exp(result.x))
        if not result.success or rate < .00101 or rate > 999.:
            raise RuntimeError("Early data do not resolve a finite relaxation rate")
    return {"equilibrium_growth_percent": fit_at(rate)[0], "rate_per_s": rate, "transit_s": transit_s}


def prediction(model, times):
    return model["equilibrium_growth_percent"] * thickness_response(
        times, transit_s=model["transit_s"], rate_per_s=model["rate_per_s"])


def evaluate(front, swelling, *, fit_until_s=FIT_UNTIL_S, transit_s=TRANSIT_S):
    tf, x = front["time_s"], front["front_um"]
    # Three earliest front positions set the depth scale. The reported arrival
    # time independently fixes where this idealized front stops.
    front_fit = tf <= .04
    before_exit = (~front_fit) & (tf <= transit_s)
    after_exit = tf > transit_s
    scale = np.sqrt(tf[front_fit]) @ x[front_fit] / tf[front_fit].sum()
    apparent_depth = scale * np.sqrt(transit_s)
    predicted_front = apparent_depth * thickness_response(tf, transit_s=transit_s)
    t, growth = swelling["time_s"], swelling["swelling_percent"]
    fit = t <= fit_until_s
    if not np.any(~fit):
        raise ValueError("Expected thickness observations after the calibration interval")

    def rmse(delta):
        return float(np.sqrt(np.mean(delta**2)))

    cases = {}
    for name, transit, delayed in (("instant_at_front", transit_s, False),
                                  ("relax_from_contact", 0., True),
                                  ("relax_after_local_arrival", transit_s, True)):
        cases[name] = fit_swelling(t[fit], growth[fit], transit_s=transit, delayed=delayed)
    for name, transit in (("contact_given_45_percent", 0.), ("local_given_45_percent", transit_s)):
        cases[name] = fit_swelling(t[fit], growth[fit], transit_s=transit, delayed=True, equilibrium_percent=45.)
    # Paper's published fit uses this experiment; its scores measure reproduction.
    cases["published_eq3"] = {"equilibrium_growth_percent": 45., "rate_per_s": 2.06, "transit_s": 0.}
    for case in cases.values():
        pred = prediction(case, t)
        case.update(fit_rmse_pp=rmse(pred[fit]-growth[fit]), later_rmse_pp=rmse(pred[~fit]-growth[~fit]),
                    later_bias_pp=float(np.mean(pred[~fit]-growth[~fit])), predicted_percent=pred.tolist(),
                    growth_at_transit_percent=float(prediction(case, transit_s)),
                    growth_at_30s_percent=float(prediction(case, 30.)))
    return {"through_front": {"transit_s": transit_s, "coefficient_um_per_sqrt_s": float(scale),
                              "apparent_end_depth_um": float(apparent_depth),
                              "fit_count": int(front_fit.sum()), "later_count": int((~front_fit).sum()),
                              "fit_rmse_um": rmse(predicted_front[front_fit]-x[front_fit]),
                              "before_exit_count": int(before_exit.sum()), "after_exit_count": int(after_exit.sum()),
                              "before_exit_rmse_um": rmse(predicted_front[before_exit]-x[before_exit]),
                              "after_exit_rmse_um": rmse(predicted_front[after_exit]-x[after_exit]),
                              "time_s": tf.tolist(), "observed_um": x.tolist(),
                              "predicted_um": predicted_front.tolist()},
            "fit_until_s": fit_until_s, "fit_count": int(fit.sum()), "later_count": int((~fit).sum()),
            "time_s": t.tolist(), "observed_growth_percent": growth.tolist(), "cases": cases}


def plot(report, path):
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.5), constrained_layout=True)
    front = report["through_front"]
    tf, z = np.array(front["time_s"]), np.array(front["observed_um"])
    time = np.linspace(0., max(tf), 300)
    left.plot(1000*time, front["apparent_end_depth_um"]*thickness_response(time, transit_s=front["transit_s"]),
              color="#336a98", label="Capped square-root front")
    left.axvline(1000*front["transit_s"], lw=.8, ls=":", color="0.45")
    left.set(xlabel="Time after contact (ms)", ylabel="NMR liquid-front position (µm)", ylim=(0, 115))
    t, y = np.array(report["time_s"]), np.array(report["observed_growth_percent"])
    time = np.linspace(0., .8, 300)
    for key, label, color, style in (("instant_at_front", "Instantaneous local strain", "#b36b1f", "--"),
                                     ("relax_from_contact", "Relaxation from contact", "#70969c", ":"),
                                     ("relax_after_local_arrival", "Relaxation after front arrival", "#335a82", "-")):
        right.plot(time, prediction(report["cases"][key], time), color=color, ls=style, label=label)
    right.set(xlabel="Time after contact (s)", ylabel="NMR thickness increase (%)")
    for ax, x_axis, vals, cutoff in ((left, tf*1000, z, 40), (right, t, y, report["fit_until_s"])):
        early = x_axis <= cutoff
        ax.scatter(x_axis[early], vals[early], s=20, c="#252525", label="Fit")
        ax.scatter(x_axis[~early], vals[~early], s=26, facecolors="white", edgecolors="#252525",
                   zorder=4, label="Held out")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8, loc="lower right")
    fig.savefig(path, dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path)
    args = parser.parse_args()
    front, swelling = (np.genfromtxt(DATA / name, delimiter=",", names=True) for name in ("front.csv", "swelling.csv"))
    report = evaluate(front, swelling)
    early = swelling[swelling["time_s"] <= FIT_UNTIL_S]
    report["leave_one_early_reading_out"] = {}
    for name in ("relax_from_contact", "relax_after_local_arrival"):
        amplitudes = []
        for i in range(len(early)):
            subset = np.delete(early, i)
            model = fit_swelling(subset["time_s"], subset["swelling_percent"], delayed=True,
                                 transit_s=report["cases"][name]["transit_s"])
            amplitudes.append(model["equilibrium_growth_percent"])
        report["leave_one_early_reading_out"][name] = {"min_equilibrium_percent": min(amplitudes),
                                                       "max_equilibrium_percent": max(amplitudes)}
    late = np.genfromtxt(DATA / "late-swelling.csv", delimiter=",", names=True)
    report["late_graphical_envelope"] = {k: float(late[k]) for k in late.dtype.names}
    for case in report["cases"].values():
        case["late_window_predictions_percent"] = prediction(
            case, [late["time_start_s"], late["time_end_s"]]).tolist()
    if args.plot:
        plot(report, args.plot)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
