# SPDX-License-Identifier: MPL-2.0
"""Predict the additional darkening of a previous mark in consecutive paper images."""

import json
from math import log
from pathlib import Path


def replay(data):
    paper = data["paper_dark_area_fraction"]
    print("Dark area as % of canvas, unchanged-paper prediction minus observed fine paper")
    for t, practice in paper["practice"].items():
        fine = paper["fine"][t]
        print(f"  threshold {t}: practice {100*practice:.3f}, fine {100*fine:.3f},"
              f" signed error {100*(practice-fine):+.3f} percentage points")
    for radius in (15, 25, 35):
        rows = [r for r in data["junction_windows"] if r["half_side_native_px"] == radius]
        def transmittance(row):
            before, after = row["new"]
            return after / before

        pre, post = rows[0]["junction"]
        gamma = log(post/pre) / log(transmittance(rows[0]))
        print(f"Junctions, {2*radius} px squares, first transition fitted exponent {gamma:.3f}")
        for row in rows:
            before, after = row["junction"]
            ratio = transmittance(row)
            control_pre, control_post = row["control"]
            print(f"  {row['transition']}: observed brightness change {after-before:+.4f},"
                  f" unchanged error {before-after:+.4f}, two-layer error {before*ratio-after:+.4f},"
                  f" fitted error {before*ratio**gamma-after:+.4f},"
                  f" control change {control_post-control_pre:+.4f}")


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("observations.json").read_text())
    replay(data)
