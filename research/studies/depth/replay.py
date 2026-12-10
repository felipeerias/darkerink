# SPDX-License-Identifier: MPL-2.0
"""Compare front kinematics and summarize measured swelling in one Nicasy et al. specimen."""

from pathlib import Path

import numpy as np


DATA = Path(__file__).resolve().parent
PHASE_I_END_S = .065
REPORTED_SWELLING_PLATEAU_PERCENT = 45.


def evaluate():
    front = np.genfromtxt(DATA / "front.csv", names=True, delimiter=",")
    swell = np.genfromtxt(DATA / "swelling.csv", names=True, delimiter=",")
    late = np.genfromtxt(DATA / "late-swelling.csv", names=True, delimiter=",")
    # Fit the first three threshold positions. Evaluate the remaining positions
    # ahead of the authors' reported phase boundary, before contact with the back.
    train = front[:3]
    held = front[3:][front["time_s"][3:] < PHASE_I_END_S]
    for name, power in (("Constant speed", 1.), ("Square-root law", .5)):
        scale = train["time_s"]**power
        coefficient = scale @ train["front_um"] / (scale @ scale)
        predicted = coefficient * held["time_s"]**power
        rmse = np.sqrt(np.mean((predicted-held["front_um"])**2))
        print(f"{name}, n_fit={len(train)}, n_held={len(held)}, "
              f"coefficient={coefficient:.2f} µm/s^{power:g}, front RMSE={rmse:.2f} µm")
    # Only bracket a crossing with our own retained markers. The plateau used
    # to define half amplitude is the authors' fitted value for this material.
    half = REPORTED_SWELLING_PLATEAU_PERCENT/2
    upper = np.flatnonzero(swell["swelling_percent"] >= half)[0]
    lo, hi = swell["time_s"][upper-1:upper+1]
    print(f"First sampled crossing of {half:.1f}% swelling bracketed by "
          f"{lo:.3f}–{hi:.3f} s, or {lo/PHASE_I_END_S:.1f}–{hi/PHASE_I_END_S:.1f} "
          "times the reported penetration duration.")
    print(f"Fig. 6b visible late marker envelope is {late['lower_percent']:.0f}–"
          f"{late['upper_percent']:.0f}% between {late['time_start_s']:.0f} "
          f"and {late['time_end_s']:.0f} s.")


if __name__ == "__main__":
    evaluate()
