# SPDX-License-Identifier: MPL-2.0
"""Score a drying pinned drop and three equal-water preparations on Fabriano paper."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from scipy.integrate import trapezoid
from scipy.ndimage import map_coordinates

from .paint_transport import Colourant, PaintSheet, Paper

HERE = Path(__file__).resolve().parent
OBS = json.loads((HERE.parent / "studies/reference/appearance/observations.json").read_text())
RADIUS = 2.25  # mm, approximate from a different pigment and concentration in Fig. 2
CAPACITY = 320.  # µg/mm², just above the water between fibres in Fig. 6 stage III
INITIAL_WATER = 306.  # µg/mm² from 0.0306 g/cm²
STOCK_SOLIDS = 375.  # µg of nominal pigment per 50 µL at stock strength
THRESHOLDS = (.0125, .025, .05)  # dry pigment in µg/mm²


def quadrant(span, spacing):
    """Cell centres of the positive quarter of a reflection-symmetric sheet."""
    n = round(span / spacing)
    if n < 2 or not np.isclose(n * spacing, span):
        raise ValueError("Spacing must exactly divide the quarter-sheet side")
    axis = (np.arange(n) + .5) * spacing
    return np.hypot(axis[:, None], axis[None, :])


def radial_mean(field, spacing, radii):
    angles = np.linspace(0., np.pi / 2, 256)
    coords = np.array([np.outer(radii, f(angles)) / spacing - .5 for f in (np.sin, np.cos)])
    values = map_coordinates(field, coords, order=1, mode="nearest", prefilter=False)
    return trapezoid(values, x=angles, axis=-1) / (np.pi / 2)


def peak_width(radii, signal):
    """FWHM of the main peak in excess of the median inner-half-radius signal."""
    peak = np.argmax(signal)
    interior = np.median(signal[radii <= .5])
    half = .5 * (signal[peak] + interior)
    left = np.flatnonzero(signal[:peak] < half)
    right = np.flatnonzero(signal[peak:] < half)
    if not len(left) or not len(right):
        return None
    i, j = left[-1], peak + right[0]
    low = np.interp(half, signal[i:i+2], radii[i:i+2])
    high = np.interp(half, signal[[j, j-1]], radii[[j, j-1]])
    return high - low


def run_case(task):
    name, spacing, dt, dispersion = task
    pinned = name in ("edge", "uniform")
    radius = quadrant(9. if pinned else 37.5, spacing)
    disk = radius <= RADIUS
    dose_solid = STOCK_SOLIDS * (.5 if pinned else 1.)
    dose_water = 50000. - dose_solid  # total mass from 50 µL and 1 mg/µL
    # A common mean flux over the pinning disk accounts for one 50 µL drop
    # over the nominal dry-paper clock reported in Methods.
    evaporation = dose_water / (2500 * np.pi * RADIUS**2) if pinned else .16
    paper = Paper(capacity_ug_mm2=CAPACITY, pore_diffusivity_mm2_s=.002,
                  surface_diffusivity_mm2_s=2., infiltration_per_s=.0005,
                  evaporation_ug_mm2_s=evaporation)
    pigment = Colourant(capture_per_s=.0001, release_per_s=0., passage=0.,
                        surface_dispersion_mm2_s=0. if pinned else dispersion)
    factor = np.ones_like(radius)
    if name == "edge":
        local = 1. / np.sqrt(1 - (radius[disk] / RADIUS)**2 + .15**2)
        factor[disk] = local / local.mean()
    sheet = PaintSheet(radius.shape, spacing_mm=spacing, paper=paper, colourants=[pigment],
                       surface_mask=disk if pinned else None, evaporation_factor=factor)
    if not pinned:
        film_share = {"I": 1., "II": .5, "III": 0.}[name]
        sheet.add(water=INITIAL_WATER * film_share)
        sheet.add(layer="pore", water=INITIAL_WATER * (1 - film_share))
    weight = disk / (4 * disk.sum() * spacing**2)
    sheet.add(water=dose_water * weight, pigment=dose_solid * weight)
    max_boundary_water = 0.
    while np.any(sheet.surface_water) or np.any(sheet.pore_water):
        if sheet.time_s >= 16000:
            raise ArithmeticError(f"{name} remains wet at model time {sheet.time_s}")
        sheet.step(dt)
        if pinned:
            max_boundary_water = max(max_boundary_water, sheet.pore_water[-1].max(),
                                     sheet.pore_water[:, -1].max())
    mass = sheet.deposited[0]
    area = 4 * spacing**2
    balance = sheet.balance()
    if np.any(sheet.surface_pigment) or np.any(sheet.pore_pigment):
        raise ArithmeticError("Mobile pigment remained after complete drying")
    if not np.isclose(area * mass.sum(), dose_solid, rtol=1e-10, atol=1e-10):
        raise ArithmeticError("Dry mark failed to retain the supplied dose")
    if abs(balance["water_error_ug"]) > 1e-10 * sheet.supplied_water_ug:
        raise ArithmeticError("Water budget failed")
    report = dict(stage=name, spacing_mm=spacing, dt_s=dt, dispersion_mm2_s=dispersion,
                  dry_s=sheet.time_s, input_water_ug=4*sheet.supplied_water_ug,
                  evaporated_ug=4*sheet.evaporated_water_ug, dry_pigment_ug=area*mass.sum(),
                  water_error_ug=4*balance["water_error_ug"], pigment_error_ug=4*balance["pigment_error_ug"][0],
                  outer_edge_peak_ug_mm2=max(mass[-1, :].max(), mass[:, -1].max()))
    if pinned:
        observed = OBS["profile"]
        radii = np.array([row["relative_radius"] for row in observed])
        intensities = np.array([row["radial_intensity"] for row in observed])
        # One common calibration from alternate radii only. Extrapolate the
        # first training sample to the centre and assume zero at the outer edge.
        rr = np.r_[0., radii[::2], 1.]
        ii = np.r_[intensities[0], intensities[::2], 0.]
        mean = np.sum(np.diff(rr**2) * (ii[:-1] + ii[1:]) / 2)
        gain = mean * np.pi * RADIUS**2 / dose_solid
        dense = np.linspace(0., 1.04, 209)
        profile = gain * radial_mean(mass, spacing, dense * RADIUS)
        pred = gain * radial_mean(mass, spacing, radii * RADIUS)
        peak = np.argmax(profile)
        report.update(relative_r=dense.tolist(), dry_signal=profile.tolist(),
                      relative_peak_r=dense[peak], peak_signal=profile[peak],
                      peak_width_over_radius=peak_width(dense, profile),
                      observed_peak_width_over_radius=peak_width(radii, intensities),
                      outer_tenth_pigment_fraction=mass[radius >= .9 * RADIUS].sum() / mass.sum(),
                      max_boundary_water_ug_mm2=max_boundary_water,
                      reserved_profile_rmse=np.sqrt(np.mean((pred[1::2] - intensities[1::2])**2)),
                      all_profile_rmse=np.sqrt(np.mean((pred - intensities)**2)),
                      signal_per_ug_mm2=gain)
    else:
        report["diameters_mm"] = [2 * np.sqrt(area * np.count_nonzero(mass >= cutoff) / np.pi)
                                  for cutoff in THRESHOLDS]
    return report


def comparisons(rows):
    by_stage = {s["stage"]: s for s in rows}
    study = {}
    for name in ("I", "II", "III"):
        observed = [r["diameter_over_d0"] for r in OBS["equal_loading"] if r["stage"] == name]
        study[name] = np.mean(observed)
    return {s:dict(predicted=(np.array(by_stage[s]["diameters_mm"]) /
                              by_stage["III"]["diameters_mm"]).tolist(),
                   observed=study[s] / study["III"]) for s in ("I", "II", "III")}


def suite(jobs):
    meshes = {"base": (.1125, 1.25, 5.), "half_step": (.1125, 1.25, 2.5),
              "refined": (.075, .75, 2.5)}
    tasks = []
    for mesh, (drop_h, wet_h, dt) in meshes.items():
        for stage in ("edge", "uniform", "I", "II", "III"):
            tasks.append((mesh, (stage, drop_h if stage in ("edge", "uniform") else wet_h, dt, .05)))
    for stage in ("I", "II", "III"):
        tasks.append(("no_dispersion", (stage, 1.25, 5., 0.)))
    for stage in ("edge", "uniform"):
        tasks.append(("fine_rim", (stage, .05, 2.5, .05)))
    cases = {name:[] for name in [*meshes, "no_dispersion", "fine_rim"]}
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for (name, _), row in zip(tasks, pool.map(run_case, [t for _, t in tasks])):
            cases[name].append(row)
    return {"thresholds_ug_mm2": THRESHOLDS, "cases": cases,
            "ratios_to_III": {name: comparisons(cases[name]) for name in (*meshes, "no_dispersion")}}


def figure(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (prof, wet) = plt.subplots(1, 2, figsize=(11.8, 5.4))
    fig.subplots_adjust(top=.76, bottom=.21, left=.075, right=.98, wspace=.34)
    fig.text(.065, .925, "Watercolour on dry and prewetted Fabriano paper", fontsize=19, weight="bold")
    fig.text(.066, .855, "50 µL drops   ·   dry end points   ·   simulations compared with González-Gutiérrez et al.", fontsize=10)
    palette = {"edge":"#087f72", "uniform":"#bd7834"}
    for case in results["cases"]["fine_rim"]:
        name = case["stage"]
        if name in palette:
            prof.plot(case["relative_r"], case["dry_signal"], color=palette[name], lw=2,
                      label="Edge-enhanced, 0.05 mm cells" if name == "edge" else "Uniform evaporation")
    coarse = next(s for s in results["cases"]["base"] if s["stage"] == "edge")
    prof.plot(coarse["relative_r"], coarse["dry_signal"], color=palette["edge"], lw=1.25, ls="--",
              label="Edge-enhanced, 0.1125 mm cells")
    obs = OBS["profile"]
    prof.scatter([r["relative_radius"] for r in obs], [r["radial_intensity"] for r in obs],
                 facecolor="white", edgecolor="#30363b", label="Measured dry mark", s=27, zorder=3)
    prof.set(xlabel="Relative radius", ylabel="Radial intensity (linear pigment proxy)", title="Half-stock drop on dry paper",
             xlim=(0., 1.04))
    prof.legend(fontsize=8, frameon=False)
    ratios = results["ratios_to_III"]["refined"]
    for i, stage in enumerate(("I", "II", "III")):
        sim = ratios[stage]["predicted"]
        wet.plot(i, ratios[stage]["observed"], "o", mfc="white", mec="#30363b",
                 label="Measured stage means" if i == 0 else None)
        wet.vlines(i+.09, min(sim), max(sim), color=palette["edge"], lw=2)
        wet.plot(i+.09, sim[1], "s", color=palette["edge"], ms=5, label="Simulated diameter" if i == 0 else None)
    wet.set(xticks=range(3), xticklabels=["I\nPooled", "II\nIntermediate", "III\nInternal"],
            ylabel="Dry diameter / stage III diameter", title="Equal initial water, 306 µg/mm²", xlim=(-.45, 2.45))
    wet.legend(frameon=False, fontsize=8)
    for ax in (prof, wet):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", lw=.5, alpha=.3)
    fig.text(.065,.067,"Both profiles share a gain from nine calibration radii. Diameter ranges span three visibility cutoffs. Stage II was excluded from fitting.", fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    results = suite(args.jobs)
    if args.figure:
        figure(results, args.figure)
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
