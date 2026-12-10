# SPDX-License-Identifier: MPL-2.0
"""Transport and drying of a finite uniform wash on three depths of the same paper relief."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from reference.optics.reflectance import render_srgb
from reference.transport.sheet import Colourant, PaintSheet, Paper
from reference.paper.relief import generated_elevation

WIDTH_MM, HEIGHT_MM = 8., 6.
WATER_UG_MM2, PIGMENT_UG_MM2 = 20., .12
WAVELENGTH_MM, SEED = 1.5, 31
DEPTHS_UM = (0., 6.5, 26.)
OBSERVATIONS_S = (0., 1., 2., 5., 10., 20.)
FILM_TIME_S = 5.
BASE_SPACING_MM = .125
PAPER = Paper(capacity_ug_mm2=80., surface_diffusivity_mm2_s=.46, pore_diffusivity_mm2_s=.07,
              infiltration_per_s=.12, evaporation_ug_mm2_s=.13)
SLOW = Colourant(capture_per_s=.005, release_per_s=0., passage=.5)
FAST = replace(SLOW, capture_per_s=1.)
SPECIES = (SLOW, FAST)


def valley_fraction(field, low):
    """Share of a nonnegative loading in the chosen cells. Empty inventory has no share."""
    total = field.sum()
    return float(field[low].sum()/total) if total > 0. else None


def sample_paper(spacing):
    sizes = np.array([WIDTH_MM, HEIGHT_MM])/spacing
    nx, ny = np.rint(sizes).astype(int)
    if not np.allclose(sizes, [nx, ny]) or min(nx, ny) < 2:
        raise ValueError("Choose a spacing that resolves the physical patch.")
    x, y = np.meshgrid((np.arange(nx)+.5)*spacing, (np.arange(ny)+.5)*spacing)
    pattern = generated_elevation(x, y, 1., WAVELENGTH_MM, SEED)
    # Compute the region on the common underlying pattern, even for zero relief.
    low = pattern <= np.quantile(pattern, .25)
    return pattern, low


def run_wash(task):
    amplitude, spacing, step_scale, keep_maps = task
    pattern, low = sample_paper(spacing)
    bed = amplitude*pattern
    sheet = PaintSheet(bed.shape, spacing_mm=spacing, paper=PAPER, colourants=SPECIES, elevation_um=bed)
    sheet.add(water=WATER_UG_MM2, pigment=np.full(len(SPECIES), PIGMENT_UG_MM2))
    area = spacing**2
    water_history = []
    maps = {}
    for end in OBSERVATIONS_S:
        while sheet.time_s < end:
            sheet.step(min(.25*step_scale, end-sheet.time_s))
        water_history.append(dict(time_s=end, film_ug=float(area*sheet.surface_water.sum()),
                                  pore_ug=float(area*sheet.pore_water.sum()),
                                  film_valley_fraction=valley_fraction(sheet.surface_water, low),
                                  pore_valley_fraction=valley_fraction(sheet.pore_water, low)))
        if end == FILM_TIME_S and keep_maps:
            maps["film"] = sheet.surface_water.copy()

    dry_limit = 2500.
    while (sheet.surface_water.any() or sheet.pore_water.any()) and sheet.time_s < dry_limit:
        dt = (1. if sheet.time_s < 60. else 2.)*step_scale
        sheet.step(dt)
    if (sheet.surface_water.any() or sheet.pore_water.any() or sheet.surface_pigment.any() or
            sheet.pore_pigment.any()):
        raise ArithmeticError("The wash still contains water or mobile pigment at the drying deadline.")
    balance = sheet.balance()
    pigment_error = max(abs(balance["pigment_error_ug"]))
    if abs(balance["water_error_ug"]) > 1.e-8 or pigment_error > 1.e-9:
        raise ArithmeticError("Wash budget did not close.")
    pigments = []
    for deposit, pore in zip(sheet.deposited, sheet.pore_deposit):
        pigments.append(dict(retained_ug=float(deposit.sum()*area),
                             pore_retained_ug=float(pore.sum()*area),
                             total_valley_fraction=valley_fraction(deposit, low),
                             surface_valley_fraction=valley_fraction(deposit-pore, low),
                             pore_valley_fraction=valley_fraction(pore, low)))
    if keep_maps:
        maps.update(bed=bed, deposit=sheet.deposited[0].copy())
    report = dict(target_rms_um=amplitude, sampled_rms_um=float(bed.std()),
                  peak_to_valley_um=float(np.ptp(bed)), spacing_mm=spacing, step_scale=step_scale,
                  valley_area_fraction=float(low.mean()), sampled_dry_time_s=sheet.time_s,
                  water_history=water_history, pigments=pigments,
                  water_error_ug=float(balance["water_error_ug"]), max_pigment_error_ug=float(pigment_error))
    return report, maps


def trough_control():
    """No sinks, no sources, a single trough and an independent volume-based free surface."""
    dx = .05
    x = (np.arange(24)+.5)*dx-.6
    bed = np.broadcast_to(30.*(x/.6)**2, (4,len(x)))
    dose = 9.
    water_line = brentq(lambda level: np.maximum(0., level-bed).mean()-dose,
                        bed.min(), bed.max()+dose)
    target = np.maximum(0., water_line-bed)
    control = replace(PAPER, infiltration_per_s=0., evaporation_ug_mm2_s=0., pore_diffusivity_mm2_s=0.,
                      surface_diffusivity_mm2_s=2.)
    sheet = PaintSheet(bed.shape, spacing_mm=dx, paper=control,
                       colourants=(Colourant(capture_per_s=0.),), elevation_um=bed)
    sheet.add(water=dose, pigment=.01*dose)
    # Long enough for the mass still draining off the last partially dry cells to be small.
    for _ in range(600):
        sheet.step(.2)
    return dict(water_line_um=float(water_line), expected_dry_cells=int(np.sum(target==0.)),
                maximum_depth_error_um=float(np.max(abs(sheet.surface_water-target))),
                mean_depth_error_um=float(np.mean(abs(sheet.surface_water-target))),
                tracer_error_ug_mm2=float(np.max(abs(sheet.surface_pigment[0]-.01*sheet.surface_water))),
                water_error_ug=float(sheet.balance()["water_error_ug"]))


def comparison(jobs):
    tasks = [(depth, spacing, scale, spacing == BASE_SPACING_MM and scale == 1.)
             for spacing, scale in [(BASE_SPACING_MM,1.),(BASE_SPACING_MM,.5),(BASE_SPACING_MM/2,.5)]
             for depth in DEPTHS_UM]
    tasks.extend((DEPTHS_UM[-1], spacing, .25, False)
                 for spacing in (BASE_SPACING_MM/2, BASE_SPACING_MM/4))
    with ProcessPoolExecutor(max_workers=jobs) as executor:
        results = list(executor.map(run_wash, tasks))
    study = dict(size_mm=[WIDTH_MM, HEIGHT_MM], film_time_s=FILM_TIME_S, wavelength_mm=WAVELENGTH_MM, seed=SEED,
                 initial_water_ug_mm2=WATER_UG_MM2, initial_pigment_ug_mm2_per_species=PIGMENT_UG_MM2,
                 paper=asdict(PAPER), colourants=[asdict(c) for c in SPECIES], trough_control=trough_control(),
                 cases=[report for report,_ in results])
    return study, [maps for _,maps in results if maps]


def figure(study, maps, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import TwoSlopeNorm

    base = study["cases"][:len(DEPTHS_UM)]
    extent = (0,WIDTH_MM,HEIGHT_MM,0)
    fig = plt.figure(figsize=(11.6,7.9))
    grid = fig.add_gridspec(2,3,left=.065,right=.976,top=.830,bottom=.11,hspace=.47,wspace=.16,
                            height_ratios=(1.13,1.))
    fig.text(.064,.95,"Where water and pigment collect on paper",weight="bold",color="#27363e",size=21)
    fig.text(.065,.903,"Uniform wash   ·   8 × 6 mm   ·   same dose, pigment kinetics and paper pattern",size=11,
             color="#495b61")

    fields = maps[-1]
    topo, film, deposit = (fields[k] for k in ("bed","film","deposit"))
    data = [(topo, "Surface elevation", "Elevation (µm)", "BrBG_r"),
            (film, "Water at 5 s", "Surface water (µg/mm²)", "Blues"),
            (deposit, "Pigment after drying", "Retained, slow capture (µg/mm²)", "magma_r")]
    for j,(values,title,label,cmap) in enumerate(data):
        inner = grid[0,j].subgridspec(2,1,height_ratios=(1,.06),hspace=.29)
        ax = fig.add_subplot(inner[0])
        norm = TwoSlopeNorm(vcenter=0.,vmin=topo.min(),vmax=topo.max()) if j == 0 else None
        im = ax.imshow(values,cmap=cmap,norm=norm,vmin=None if norm else 0.,extent=extent,
                       origin="upper",interpolation="nearest")
        ax.set_title(title,loc="left",size=12)
        if j == 0:
            ax.set_ylabel("Position (mm)")
        ax.set_xticks([0,2,4,6,8])
        ax.set_yticks([0,2,4,6])
        bar = fig.colorbar(im,cax=fig.add_subplot(inner[1]),orientation="horizontal")
        bar.set_label(label,fontsize=9,labelpad=1)
        bar.ax.tick_params(labelsize=8)
    for j,(row,entry) in enumerate(zip(base,maps)):
        ax=fig.add_subplot(grid[1,j])
        rgb = render_srgb({"ultramarine":entry["deposit"]})
        ax.imshow(rgb,origin="upper",extent=extent,interpolation="nearest")
        ax.set_title(f"{['Flat','Shallow','Deep'][j]}   ·   {row['target_rms_um']:g} µm RMS",loc="left",fontsize=12)
        ax.set(xticks=[],yticks=[])
        valley = row["pigments"][0]["total_valley_fraction"]
        ax.set_xlabel(f"{100*valley:.1f}% of pigment in lowest quarter",fontsize=10,labelpad=7)
    fig.text(.065,.044,"Top row shows the deep sheet. Bottom panels use the same ultramarine optical response for the slow-capture tracer.",size=9,color="#495b61")
    path.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(path,dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    study, maps = comparison(args.jobs)
    if args.figure:
        figure(study, maps, args.figure)
    print(json.dumps(study, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
