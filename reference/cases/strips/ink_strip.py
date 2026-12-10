# SPDX-License-Identifier: MPL-2.0
"""Immerse the Japanese strip, withdraw it, dry it and score its virtual scan."""
import argparse
import json
from functools import lru_cache
from importlib import import_module

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import brentq

from reference.transport.ink_sheet import InkSheet
from reference.paper.evaporation import vapour_density_kg_m3

_scanner = import_module("research.studies.japanese-ink-strip.measure")
CONDITIONS, METHOD, STUDY = _scanner.CONDITIONS, _scanner.METHOD, _scanner.STUDY
measure_strip = _scanner.measure_strip

P = STUDY["protocol"]
PAPER = STUDY["paper"]
WIDTH, HEIGHT, DEPTH = (float(P[key]) for key in ("strip_width_mm", "strip_length_mm", "immersion_depth_mm"))
IMMERSION = float(P["immersion_time_s"])
PITCH = METHOD["reported_pixel_pitch_mm"]
# Basis weight / bulk density minus solid fibre volume, kg/m3 to mm and µg/mm².
CAPACITY = 1000.*PAPER["basis_weight_g_m2"]*(1./PAPER["density_kg_m3"]-1./1500.)
EVAPORATION = 1000.*.0028*vapour_density_kg_m3(P["air_temperature_c"])*(1.-P["relative_humidity_percent"]/100.)
RATIO = {name: c["solids_percent"]/(100.-c["solids_percent"]) for name,c in CONDITIONS.items()}
# Optical sensitivity scale, anchored only to the immersed-region scanner threshold.
# Half a pore filling of dilute solids is assumed to reach threshold A.
EXTINCTION = -2.*np.log(CONDITIONS["diluted"]["threshold_a"]/255.)/(CAPACITY*RATIO["diluted"])
METRICS = ("max_rise_at_a_mm", "max_rise_b_minus_a_mm", "front_box_dimension_at_a")
SEEDS = (0, 1, 2, 3, 4)
# A dry specimen that started at capacity is dry by 2*C/E after withdrawal
# even without redistribution (sealed flow cannot create a new maximum).
END = 60.*np.ceil((IMMERSION+2.*CAPACITY/EVAPORATION+1.)/60.)


def paper_field(h, seed):
    """Sample one continuous sheet realisation on any of the refinement grids."""
    x = (np.arange(round(WIDTH/h))+.5)*h
    y = (np.arange(round(HEIGHT/h))+.5)*h
    rng = np.random.default_rng(seed)
    log_k = np.zeros((len(y),len(x)))
    for wavelength in (.5, 1., 2., 4., 8.):
        angle, phase = rng.uniform(0., 2.*np.pi, 2)
        position = np.cos(angle)*x + np.sin(angle)*y[:,None]
        log_k += np.cos(2.*np.pi*position/wavelength+phase)
    return np.exp(.35*log_k/np.sqrt(2.5)-.5*.35**2)


def sample_times():
    # Constant playback speed within each interval. All runs land on the
    # same output times, whether or not frames are requested.
    return np.unique(np.r_[np.arange(0,61,1.), np.arange(65,181,5.), np.arange(200,601,20.),
                           np.arange(660,END,60.), END])


def simulate(diffusivity, condition="stock", *, h=.25, step_scale=1., seed=0, clogging=False,
             capture_per_s=np.log(2.)/IMMERSION, immersion_s=IMMERSION, frames=False):
    """Return the dry sheet, optional timed field snapshots and first fully dry step."""
    if not np.isfinite(h) or h <= 0 or not np.isfinite(step_scale) or step_scale <= 0:
        raise ValueError("Expected positive finite resolution")
    if any(abs(length/h-round(length/h)) > 1e-8 for length in (HEIGHT, WIDTH, DEPTH)):
        raise ValueError("Choose a spacing that resolves the strip and immersion line exactly")
    if not 0 < immersion_s <= IMMERSION:
        raise ValueError("Immersion must be within the study's 60 s observation window")
    factor = paper_field(h, seed)
    sheet = InkSheet(factor.shape, spacing_mm=h, capacity_ug_mm2=CAPACITY, diffusivity_mm2_s=diffusivity,
                     surface_diffusivity_mm2_s=diffusivity, evaporation_ug_mm2_s=EVAPORATION,
                     capture_per_s=capture_per_s, release_per_s=0., mobility=factor,
                     clog_mass_ug_mm2=CAPACITY*RATIO["stock"] if clogging else None)
    band = slice(0, round(DEPTH/h))
    ratio = RATIO[condition]
    history = []
    dry_by = None
    for end in np.union1d(sample_times(), [immersion_s]):
        while sheet.time_s < end and dry_by is None:
            step = .5 if sheet.time_s < 90 else (2. if sheet.time_s < 300 else 5.)
            dt = min(step*step_scale, end-sheet.time_s)
            in_bath = sheet.time_s < immersion_s
            if in_bath:
                sheet.immerse(band, ratio)
            sheet.step(dt, exposed_rows=slice(band.stop, None) if in_bath else slice(None))
            if sheet.time_s <= immersion_s:
                sheet.immerse(band, ratio)
            if sheet.time_s >= IMMERSION and not np.any(sheet.water):
                dry_by = sheet.time_s
        if frames:
            history.append((end, sheet.water.copy(), sheet.mobile.copy(), sheet.deposited.copy()))
    if dry_by is None or np.any(sheet.mobile):
        raise ArithmeticError("Strip still contains water or suspended solids at the drying limit")
    return sheet, history, dry_by


@lru_cache(maxsize=8)
def scan_coordinates(h):
    nx, ny = round(WIDTH/PITCH), round(HEIGHT/PITCH)
    baseline = ny-round(DEPTH/PITCH)
    col = ((np.arange(nx)+.5-nx/2)*PITCH+WIDTH/2)/h-.5
    row = ((baseline-np.arange(ny)-.5)*PITCH+DEPTH)/h-.5
    return np.array(np.broadcast_arrays(row[:,None],col)), baseline


def dry_scan(deposit, h, extinction=EXTINCTION):
    coordinates, baseline = scan_coordinates(h)
    loading = map_coordinates(deposit, coordinates, order=1, mode="nearest", prefilter=False)
    return np.floor(255.*np.exp(-extinction*loading)+.5).astype(np.uint8), baseline


def measurements(deposit, h, condition, extinction=EXTINCTION):
    scan, baseline = dry_scan(deposit, h, extinction)
    return measure_strip(scan, baseline, condition)


def fit_stock(clogging, h=.25, step_scale=1.):
    target = CONDITIONS["stock"][METRICS[0]]["mean"]
    def residual(d):
        sheet, _, _ = simulate(d, h=h, step_scale=step_scale, clogging=clogging)
        measured = measurements(sheet.deposited, h, "stock")
        rise = measured[METRICS[0]]
        return (HEIGHT-DEPTH if rise is None else rise)-target
    # Sampled scan heights are quantised; the final fit is accurate to one scan pixel.
    return brentq(residual, .002, 1., xtol=.00012)


def summarize(sheet, h, condition, dry_by):
    reading = measurements(sheet.deposited,h,condition)
    return dict(condition=condition, dry_by_s=dry_by, **{key: reading[key] for key in METRICS},
                dry_solids_above_dip_ug=float(sheet.deposited[round(DEPTH/h):].sum()*h**2),
                status_a=reading["status_a"], status_b=reading["status_b"],
                supplied_water_ug=sheet.supplied_water_ug, supplied_solids_ug=sheet.supplied_solids_ug,
                evaporated_water_ug=sheet.evaporated_water_ug, **sheet.balance())


def run_case(task):
    name, condition, seed, d, spacing, scale, immersion, capture = task
    sheet, _, dry = simulate(d, condition, h=spacing, step_scale=scale, seed=seed,
                             clogging=name=="clogging", immersion_s=immersion, capture_per_s=capture)
    result = summarize(sheet, spacing, condition, dry)
    result.update(seed=seed, candidate=name, spacing_mm=spacing, step_scale=scale,
                  immersion_s=immersion, capture_per_s=capture)
    result["optical_sensitivity"] = {}
    for multiplier in (.5,2.):
        m = measurements(sheet.deposited,spacing,condition,multiplier*EXTINCTION)
        result["optical_sensitivity"][str(multiplier)] = {key:m[key] for key in METRICS}
    return result


def main():
    from concurrent.futures import ProcessPoolExecutor
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit", action="store_true",help="repeat the stock-only fits")
    parser.add_argument("--jobs",type=int,default=1)
    parser.add_argument("--refine",action="store_true",help="also refine the representative sheet")
    parser.add_argument("--controls", action="store_true", help="also try shorter immersion and zero wet capture")
    args=parser.parse_args()
    ds = {name:fit_stock(name=="clogging") for name in ("common","clogging")} if args.fit else FROZEN_D
    capture = np.log(2.)/IMMERSION
    tasks=[(name,condition,seed,d,.25,1.,IMMERSION,capture) for name,d in ds.items()
           for condition in CONDITIONS for seed in SEEDS]
    if args.refine:
        tasks.extend((name,condition,0,d,h,scale,IMMERSION,capture) for name,d in ds.items() for condition in CONDITIONS
                     for h,scale in ((.25,.5),(.125,.5)))
    if args.controls:
        tasks.extend(("common",condition,0,ds["common"],.25,1.,duration,rate)
                     for condition in CONDITIONS for duration,rate in ((5.,capture),(30.,capture),(60.,0.)))
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        rows=list(pool.map(run_case,tasks))
    print(json.dumps(dict(diffusivity_mm2_s=ds, capacity_ug_mm2=CAPACITY, evaporation_ug_mm2_s=EVAPORATION,
                          optical_extinction_mm2_ug=EXTINCTION,
                          observations={key:{m:c[m] for m in METRICS} for key,c in CONDITIONS.items()},
                          rows=rows),indent=2,allow_nan=False))


FROZEN_D = {'common': 0.0591608849246547, 'clogging': 0.07012446775693033}


if __name__ == "__main__":
    main()
