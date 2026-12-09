# SPDX-License-Identifier: MPL-2.0
"""Controlled Fabriano wash and pinned-rim comparisons. Run from the repository root."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from scipy.ndimage import label

from .paint_tooth import PAPER as TOOTH_PAPER, PIGMENT_UG_MM2, WATER_UG_MM2, sample_paper, valley_fraction
from .paint_transport import Colourant, PaintSheet, Paper
from .paint_washes import CAPACITY, INITIAL_WATER, OBS, RADIUS, STOCK_SOLIDS, THRESHOLDS
from .paint_washes import peak_width, quadrant, radial_mean

SPAN = 37.5
PERIOD = 18.75
PAPER = Paper(capacity_ug_mm2=CAPACITY, pore_diffusivity_mm2_s=.002,
              surface_diffusivity_mm2_s=2., infiltration_per_s=.0005, evaporation_ug_mm2_s=.16)
PIGMENT = Colourant(capture_per_s=.0001, release_per_s=0., passage=0., surface_dispersion_mm2_s=.05)
RESULTS = Path(__file__).resolve().parents[1] / "studies/reference/wash-refinement"


def water_pattern(shape, spacing, geometry):
    """Two equal-area masks. Axes of reflection pass through the centre of a wet patch."""
    axis = (np.arange(shape[0])+.5)*spacing
    phase = np.abs((axis + PERIOD/2) % PERIOD - PERIOD/2)
    if geometry == "grid":
        return np.minimum(phase[:, None], phase[None, :]) < PERIOD/10
    if geometry == "islands":
        return np.maximum(phase[:, None], phase[None, :]) < 3*PERIOD/10
    if geometry == "internal":
        return np.zeros(shape, bool)
    raise ValueError("Unknown prewet geometry")


def finish(sheet, dt):
    while np.any(sheet.surface_water) or np.any(sheet.pore_water):
        if sheet.time_s >= 16000:
            raise ArithmeticError("Sheet reached its drying deadline")
        sheet.step(dt)
    if np.any(sheet.surface_pigment) or np.any(sheet.pore_pigment):
        raise ArithmeticError("Dry sheet has mobile solids")
    error = sheet.balance()
    if abs(error["water_error_ug"]) > 1e-9*sheet.supplied_water_ug or not np.allclose(
            error["pigment_error_ug"], 0, atol=1e-9):
        raise ArithmeticError("Dry sheet budget failed")
    return error


def dose(sheet, disk, fraction=1.):
    pigment = fraction*STOCK_SOLIDS
    weight = disk / (4*disk.sum()*sheet.spacing_mm**2)
    sheet.add(water=(50000.-pigment)*weight, pigment=pigment*weight)


def wet_run(task, paper=PAPER):
    geometry, share, advancing, spacing, dt = task
    radius = quadrant(SPAN, spacing)
    mask = water_pattern(radius.shape, spacing, geometry)
    disk = radius <= RADIUS
    if share and (np.any(disk & ~mask) or not np.isclose(mask.mean(), .36)):
        raise ValueError("Mesh must resolve the common area and cover the same source disk")
    constrained = geometry != "internal" and not advancing
    sheet = PaintSheet(radius.shape, spacing_mm=spacing, paper=paper, colourants=[PIGMENT],
                       surface_mask=mask if constrained else None)
    if share:
        sheet.add(water=mask*(INITIAL_WATER*share/mask.mean()))
    sheet.add(layer="pore", water=INITIAL_WATER*(1.-share))
    dose(sheet, disk)
    components, _ = label(mask)
    origin = components[0, 0]
    reachable = np.mean(components == origin) if share else 0.
    error = finish(sheet, dt)
    mass = sheet.deposited[0]
    cell_area = 4*spacing**2
    diameters = [2*np.sqrt(cell_area*np.count_nonzero(mass >= t)/np.pi) for t in THRESHOLDS]
    return dict(geometry=geometry, surface_share=share, advancing=advancing, spacing_mm=spacing, dt_s=dt,
                initially_wet_fraction=float(mask.mean()), source_connected_fraction=float(reachable),
                input_water_ug=4*sheet.supplied_water_ug, dry_time_s=sheet.time_s,
                diameter_mm=diameters, edge_peak_ug_mm2=float(max(mass[-1].max(), mass[:, -1].max())),
                water_error_ug=4*error["water_error_ug"], pigment_error_ug=4*error["pigment_error_ug"][0])


class CaptureBandSheet(PaintSheet):
    """A local irreversible surface sink acting before the ordinary exchange step."""
    def __init__(self, *args, band_rate, **kwargs):
        super().__init__(*args, **kwargs)
        self.band_rate = band_rate
        self.band_total_ug = 0.

    def _exchange(self, dt):
        fraction = -np.expm1(-self.band_rate*dt)
        captured = self.surface_pigment*fraction
        self.surface_pigment -= captured
        self.deposited += captured
        self.band_total_ug += self.spacing_mm**2*captured.sum()
        super()._exchange(dt)


def profile_observations():
    rows = OBS["profile"]
    radius = np.array([r["relative_radius"] for r in rows])
    signal = np.array([r["radial_intensity"] for r in rows])
    train_r = np.r_[0., radius[::2], 1.]
    train_i = np.r_[signal[0], signal[::2], 0.]
    mean_signal = np.sum(np.diff(train_r**2)*(train_i[:-1]+train_i[1:])/2)
    gain = mean_signal*np.pi*RADIUS**2/(STOCK_SOLIDS/2)
    return radius, signal, gain


def rim_run(task):
    width, rate, spacing, dt, evaporation = task
    radius = quadrant(9., spacing)
    disk = radius <= RADIUS
    flux = (50000.-STOCK_SOLIDS/2)/(2500*np.pi*RADIUS**2)
    factor = np.ones(radius.shape)
    if evaporation == "edge":
        local = 1./np.sqrt(1.-(radius[disk]/RADIUS)**2+.15**2)
        factor[disk] = local/local.mean()
    # The prescribed trapping zone extends a fixed distance inward from the pinning
    # circle. A sin² ramp removes a rate discontinuity at its inner boundary.
    ramp = np.clip(1.-(RADIUS-radius)/width, 0., 1.)
    band_rate = rate*disk*np.sin(np.pi*ramp/2)**2
    sheet = CaptureBandSheet(radius.shape, spacing_mm=spacing,
                             paper=replace(PAPER, evaporation_ug_mm2_s=flux),
                             colourants=[replace(PIGMENT, surface_dispersion_mm2_s=0.)],
                             surface_mask=disk, evaporation_factor=factor, band_rate=band_rate)
    dose(sheet, disk, .5)
    error = finish(sheet, dt)
    mass = sheet.deposited[0]
    r, measured, gain = profile_observations()
    prediction = gain*radial_mean(mass, spacing, r*RADIUS)
    dense = np.linspace(0., 1.08, 325)
    curve = gain*radial_mean(mass, spacing, dense*RADIUS)
    return dict(width_mm=width, rate_per_s=rate, spacing_mm=spacing, dt_s=dt, evaporation=evaporation,
                prediction=prediction.tolist(), train_rmse=float(np.mean((prediction[::2]-measured[::2])**2)**.5),
                reserved_rmse=float(np.mean((prediction[1::2]-measured[1::2])**2)**.5),
                peak_at_r=float(dense[np.argmax(curve)]), peak_signal=float(curve.max()),
                half_excess_width_r=peak_width(dense, curve), captured_by_band_ug=4*sheet.band_total_ug,
                outer_tenth_fraction=float(mass[radius >= .9*RADIUS].sum()/mass.sum()),
                dry_time_s=sheet.time_s, water_error_ug=4*error["water_error_ug"],
                pigment_error_ug=4*error["pigment_error_ug"][0])


def valley_run(task):
    depth, spacing, dt = task
    pattern, low = sample_paper(spacing)
    species = [Colourant(capture_per_s=rate, passage=passage, release_per_s=0.)
               for rate in (.005, 1.) for passage in (0., 1.)]
    sheet = PaintSheet(pattern.shape, spacing_mm=spacing, paper=TOOTH_PAPER, colourants=species,
                       elevation_um=depth*pattern)
    sheet.add(water=WATER_UG_MM2, pigment=PIGMENT_UG_MM2)
    # Resolve the short film phase separately from the long tail of pore drying.
    while sheet.time_s < 20:
        sheet.step(min(dt, 20-sheet.time_s))
    error = finish(sheet, 4*dt)
    rows = []
    for i, c in enumerate(species):
        deposit, pore = sheet.deposited[i], sheet.pore_deposit[i]
        rows.append(dict(capture_per_s=c.capture_per_s, passage=c.passage,
                         valley_fraction=valley_fraction(deposit, low),
                         pore_retained_fraction=float(pore.sum()/deposit.sum()),
                         dry_mass_ug=spacing**2*deposit.sum(), pigment_error_ug=error["pigment_error_ug"][i]))
    return dict(target_rms_um=depth, spacing_mm=spacing, early_step_s=dt, valley_area=low.mean(),
                water_error_ug=error["water_error_ug"], rows=rows)


def uptake_control(task):
    """Vary capacity and uptake on the fine grid, with identical physical doses."""
    geometry, share, capacity, infiltration = task
    paper = replace(PAPER, capacity_ug_mm2=capacity, infiltration_per_s=infiltration)
    row = wet_run((geometry, share, True, .625, 2.5), paper=paper)
    row.update(capacity_ug_mm2=capacity, infiltration_per_s=infiltration)
    return row


def particle_scales():
    """Settling vs thermal diffusion over the model film for published DLS modes."""
    height_um, temperature_k, viscosity_pa_s = WATER_UG_MM2, 295.15, .001
    rows = []
    for paint, sizes in (("Ultramarine", (1669, 3810)), ("Permanent Rose", (99, 272))):
        for size in sizes:
            diameter_m = size*1e-9
            diffusion_um2_s = 1e12*1.380649e-23*temperature_k/(3*np.pi*viscosity_pa_s*diameter_m)
            for excess_density in (500, 1500):
                speed_um_s = 1e6*excess_density*9.80665*diameter_m**2/(18*viscosity_pa_s)
                rows.append(dict(paint=paint, diameter_nm=size, assumed_excess_density_kg_m3=excess_density,
                                 diffusion_um2_s=diffusion_um2_s, settling_um_s=speed_um_s,
                                 settling_time_s=height_um/speed_um_s,
                                 settling_peclet_over_film=height_um*speed_um_s/diffusion_um2_s))
    return dict(film_height_um=height_um, temperature_k=temperature_k, viscosity_pa_s=viscosity_pa_s, rows=rows)


def run(study, jobs):
    with ProcessPoolExecutor(jobs, mp_context=get_context("spawn")) as pool:
        if study == "wet":
            cases = [(name, share, free) for name in ("grid", "islands")
                     for share in (1., .5) for free in (True, False)] + [("internal", 0., True)]
            rows = list(pool.map(wet_run, [(*case, h, dt) for h, dt in ((.9375, 5.), (.625, 2.5))
                                           for case in cases]))
            observed = {name: np.mean([s["diameter_over_d0"] for s in OBS["equal_loading"] if s["stage"] == name])
                        for name in ("I", "II", "III")}
            for row in rows:
                baseline = next(r for r in rows if r["geometry"] == "internal" and
                                r["spacing_mm"] == row["spacing_mm"])
                row["ratio_to_internal"] = (np.array(row["diameter_mm"])/baseline["diameter_mm"]).tolist()
            return dict(period_mm=PERIOD, cutoffs_ug_mm2=THRESHOLDS,
                        measured_ratios={s:x/observed["III"] for s, x in observed.items()}, runs=rows)
        if study == "uptake":
            return list(pool.map(uptake_control, [(geom, share, cap, rate) for cap in (320., 640.)
                                                   for rate in (.0005, .05)
                                                   for geom, share in (("grid", 1.), ("islands", .5), ("internal", 0.))]))
        if study == "granulation":
            rows = list(pool.map(valley_run, [(depth, h, dt) for h, dt in ((.125, .25), (.0625, .125))
                                              for depth in (0., .5, 6.5, 26.)]))
            return dict(controls=rows, particle_scales=particle_scales())
        fit = list(pool.map(rim_run, [(w, rate, .075, 5., "edge") for w in (.225, .45, .675, .9)
                                      for rate in (.001, .003, .01, .03)]))
        best = min(fit, key=lambda row: row["train_rmse"])
        candidates = [(best["width_mm"], best["rate_per_s"], "edge"), (.45, 0., "edge"), (.45, 0., "uniform")]
        runs = list(pool.map(rim_run, [(w, k, h, dt, ev) for h,dt in ((.1125,5.),(.075,5.),(.075,2.5),(.05,2.5))
                                       for w,k,ev in candidates]))
        runs += list(pool.map(rim_run, [(best["width_mm"], best["rate_per_s"], h, dt, "edge")
                                        for h, dt in ((.0375, 2.5), (.025, 2.5), (.025, 1.25))]))
        return dict(gain_mm2_ug=profile_observations()[2], training_sweep=fit, refinement=runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("rim", "wet", "uptake", "granulation"))
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or RESULTS / f"{args.study}.json"
    output.write_text(json.dumps(run(args.study, args.jobs), indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
