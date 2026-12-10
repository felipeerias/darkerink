# SPDX-License-Identifier: MPL-2.0
"""Retrospectively leave one paper's dilute pale edge out of each fit."""
import csv
import json
from pathlib import Path

import numpy as np


def score(rows):
    stock = np.array([float(r["stock_A_mm"]) + float(r["stock_fringe_mm"]) for r in rows])
    dilute = np.array([float(r["dilute_A_mm"]) + float(r["dilute_fringe_mm"]) for r in rows])
    folds = []
    for index, row in enumerate(rows):
        other = np.arange(len(rows)) != index
        x, y = stock[other], dilute[other]
        factor = x @ y / (x @ x)
        offset = np.mean(y - x)
        folds.append(dict(paper=row["paper"], stock_mm=stock[index], observed_dilute_mm=dilute[index],
                          fitted_multiplier=factor, scaled_mm=factor * stock[index],
                          fitted_offset_mm=offset, shifted_mm=stock[index] + offset))
    rms = {name: np.mean([(r[name] - r["observed_dilute_mm"])**2 for r in folds])**.5
           for name in ("scaled_mm", "shifted_mm")}
    return dict(folds=folds, held_out_rmse_mm=rms)


if __name__ == "__main__":
    with Path(__file__).with_name("paper-fronts.csv").open() as f:
        print(json.dumps(score(list(csv.DictReader(f))), indent=2, allow_nan=False))
