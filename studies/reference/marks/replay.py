# SPDX-License-Identifier: MPL-2.0
"""Recompute four comparisons from the transcribed and figure-derived observations."""
import csv
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def records(name):
    with (HERE / name).open() as source:
        return list(csv.DictReader(source))


def surface_footprint(angle, volume):
    """Contact area of a spherical cap of volume in cm³, angle in radians."""
    tangent = math.tan(angle / 2)
    radius = (6 * volume / (math.pi * tangent * (3 + tangent**2))) ** (1 / 3)
    return math.pi * radius**2


def drops():
    # Left to right, Fig. 1 and text §§3.1–3.2. Angles use a separate 4 µL water test.
    papers = (("Qianlong", 36.8, 24.5), ("Bamboo", 50.1, 22.7), ("Jingpi", 60.6, 19.6))
    volume = 0.050
    _, fit_angle, fit_area = papers[0]
    theta0 = math.radians(fit_angle)
    edges = {r["paper"]: float(r["radial_residual_fraction"])
             for r in records("edge.csv") if r["threshold"] == "155"}
    # Authors' bulk densities in kg/m³. Inverse density is a rough proxy for
    # reduced connectivity in a less dense sheet. No pore topology is observed.
    density = {"Qianlong": 463, "Bamboo": 356, "Jingpi": 429}
    print("6. Drops. signed errors (prediction minus observation), including fit row")
    print("paper     area(cm²)  uniform    wick    pool+wick    radial RMS   smooth err  density err")
    for paper, angle, area in papers:
        theta = math.radians(angle)
        ratio = math.cos(theta) / math.cos(theta0)
        pool = surface_footprint(theta, volume)
        wick = fit_area * ratio
        both = (fit_area - surface_footprint(theta0, volume)) * ratio + pool
        roughness = edges[paper]
        density_estimate = edges["Qianlong"] * density["Qianlong"] / density[paper]
        print(f"{paper:<8}  {area:>5.1f}     {fit_area-area:+6.3f}  {wick-area:+6.3f}"
              f"   {both-area:+6.3f}      {roughness:6.4f}      {-roughness:+.4f}"
              f"     {density_estimate-roughness:+.4f}")


def brush():
    # Each distinct depth has equal weight. Visible ordinates aren't replicate counts.
    points = records("brush-points.csv")
    print("\n7. Brush. Per reserved depth, prediction minus mean visible ordinate")
    for observable, zero, pixels_per_unit, unit in (
        ("width", 358., 166.5, "cm"),
        ("offset", 353., (353-66)/.60, "cm"),
        ("drag_ticks", 363., 54., "ticks"),
        ("chen_drag", 410., 140., "cm"),
    ):
        subset = [r for r in points if r["measure"] == observable]
        z = np.array([float(r["depth_cm"]) for r in subset])
        y = np.array([(zero-np.mean([float(k) for k in r["marker_y_px"].split()]))
                      / pixels_per_unit for r in subset])
        withheld = (.4, .8, 1.2) if observable == "chen_drag" else (.3, .6, .9, 1.2)
        test = np.isin(z, withheld)
        train = ~test
        baseline = (np.zeros_like(z) if observable == "offset" else
                    z * np.dot(z[train], y[train]) / np.dot(z[train], z[train]))
        degree = 2 if observable == "offset" else 1
        candidate = np.polyval(np.polyfit(z[train], y[train], degree), z).clip(min=0)
        print(f"{observable} ({unit})")
        for index in np.flatnonzero(test):
            print(f"  z={z[index]:.1f}  observed={y[index]:.3f} "
                  f" proportional/centred={baseline[index]-y[index]:+.3f} "
                  f" deformable={candidate[index]-y[index]:+.3f}")
        for model in (baseline, candidate):
            e = (model - y)[test]
            print(f"  mean error {e.mean():+.3f}, RMSE {np.sqrt(np.mean(e**2)):.3f} {unit}")


def rewet():
    # Liu Fig. 6C before rewetting and 6D after. True = visible pigment outside stroke.
    evidence = (("CM", True, True), ("CG", False, False))
    print("\n8. Rewetting. Classification of the post-drop dark extension")
    for ink, initially_mobile, observed in evidence:
        permanent = False
        print(f"{ink}: observed {int(observed)}, permanent {int(permanent)}, "
              f"mobility transferred from initial halo {int(initially_mobile)}")


def drawings():
    data = records("drawings.csv")
    print("\n12. Public Figure 5. Five reserved drawings; signed errors per row")
    for model in ("hard", "soft", "depleted"):
        pairs = []
        for row in range(2, 7):
            rows = {r["model"]: r for r in data if int(r["row"]) == row and r["threshold"] == "0.15"}
            prediction, measured = rows[model], rows["observed"]
            errors = [float(prediction[k]) - float(measured[k])
                      for k in ("width_px", "gap_percent", "junction_darkness")]
            rmse = float(prediction["image_rmse"])
            print(f"{model} row {row}: width {errors[0]:+.2f} px, gaps {errors[1]:+.2f} pp,"
                  f" junction darkness {errors[2]:+.3f}, image RMSE {rmse:.4f}")
            pairs.append([*errors, rmse])
        mean = np.mean(pairs, axis=0)
        print("  mean across drawings:", *(f"{v:+.4f}" for v in mean))
    print("  Same path across brush sizes in the 53 s movie frame")
    for threshold in ("0.1", "0.15", "0.2"):
        area = {r["brush"]: int(r["dark_area_px"]) for r in records("brush-sizes.csv")
                if r["threshold"] == threshold}
        medium = area["medium"] / area["small"]
        large = area["large"] / area["small"]
        print(f"  threshold {threshold}: medium/small {medium:.3f}, large/small {large:.3f},"
              f" fixed-size error {1-medium:+.3f}, rank-midpoint error {(1+large)/2-medium:+.3f}")


if __name__ == "__main__":
    drops()
    brush()
    rewet()
    drawings()
