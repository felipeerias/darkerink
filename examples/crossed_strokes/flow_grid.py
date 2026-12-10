# SPDX-License-Identifier: MPL-2.0
"""A crossed-stroke sensitivity study of paper relief and wet surface mobility."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from functools import partial
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from examples.shared.brush_film import FPS
from .replay import (CHANGE_BRUSH, COLOURANTS, DURATION, GALLERY, NAMES,
                              PAPER, SIDE_MM, bare_view, cross_metrics, dry_view, gestures, substrates)
from reference.brush.contact import BrushStroke
from reference.transport.sheet import PaintSheet

HEIGHTS_UM = (0., .75, 2., 6.5)
MOBILITY = (.25, 1., 4.)
FINE_VALUES = (.25, .5, .75, 1.)
REFERENCE_HEIGHT_UM = 6.5
PPM = 10


@dataclass
class Dose:
    rows: slice
    cols: slice
    water: np.ndarray
    pigment: np.ndarray
    species: int


@dataclass
class Trial:
    ppm: int
    backing: np.ndarray
    reference_relief: np.ndarray
    doses: list
    water_ug: float
    pigment_ug: np.ndarray
    crossing_frame: int


@dataclass
class Measures:
    tooth_nominal_um: float
    tooth_sample_rms_um: float
    relative_surface_mobility: float
    surface_diffusivity_mm2_s: float
    fine_blue_variation_percent: float
    blue_transverse_rms_mm: float
    normalized_pigment_overlap: float
    wet_fraction_at_crossing: float
    dry_by_s: float


def prepare(ppm):
    """Record both finite brush reservoirs once, including every timed contact."""
    backings, elevations = substrates(ppm)
    shape = (SIDE_MM*ppm, SIDE_MM*ppm)
    doses = []
    water_ug = 0.
    pigment_ug = np.zeros(len(NAMES))
    crossing_frame = None
    centre = np.s_[23*ppm:25*ppm,23*ppm:25*ppm]
    for species, mark in enumerate(gestures()):
        if species:
            doses.extend([None]*round(CHANGE_BRUSH*FPS))
        brush = BrushStroke(shape,1/ppm,mark.points,water_ug=mark.water_ug,
                            pigment_ug=[mark.pigment_ug.get(n,0.) for n in NAMES],
                            transfer_length_mm=mark.transfer_length_mm)
        for frame in range(1, round(DURATION*FPS)+1):
            water, mass = brush.advance_to(frame/FPS)
            if species==1 and crossing_frame is None and water[centre].any():
                crossing_frame = len(doses)
            ys,xs = np.nonzero(water)
            if not len(ys):
                doses.append(None)
                continue
            rows = slice(ys.min(),ys.max()+1)
            cols = slice(xs.min(),xs.max()+1)
            doses.append(Dose(rows,cols,water[rows,cols].copy(),
                              mass[species,rows,cols].copy(),species))
        water_ug += mark.water_ug-brush.remaining_water_ug
        pigment_ug[species] = mark.pigment_ug[NAMES[species]]-brush.remaining_pigment_ug[species]
    if crossing_frame is None:
        raise ArithmeticError('Yellow missed the centre of the blue stroke')
    return Trial(ppm,backings[1],elevations[1],doses,water_ug,pigment_ug,crossing_frame)


def simulate(case, *, trial, refinement=1):
    height, factor = case
    ppm = trial.ppm
    bed = trial.reference_relief*(height/REFERENCE_HEIGHT_UM)
    paper = replace(PAPER,surface_diffusivity_mm2_s=PAPER.surface_diffusivity_mm2_s*factor)
    sheet = PaintSheet(bed.shape,spacing_mm=1/ppm,paper=paper,
                       colourants=COLOURANTS,elevation_um=bed)
    water = np.zeros(bed.shape)
    pigment = np.zeros_like(sheet.deposited)

    def advance(dt):
        for _ in range(refinement):
            sheet.step(dt/refinement)

    for i,dose in enumerate(trial.doses):
        if i==trial.crossing_frame:
            wet_fraction = (sheet.surface_water[23*ppm:25*ppm,23*ppm:25*ppm]>0).mean()
        if dose is not None:
            rows,cols = dose.rows,dose.cols
            water[rows,cols] = dose.water
            pigment[dose.species,rows,cols] = dose.pigment
            sheet.add(water=water,pigment=pigment)
            water[rows,cols] = 0.
            pigment[dose.species,rows,cols] = 0.
        advance(1/FPS)

    elapsed = 0.
    while sheet.surface_water.any() or sheet.pore_water.any():
        dt = .125 if elapsed<4 else .25 if elapsed<20 else .5
        advance(dt)
        elapsed += dt
        if elapsed>600:
            raise ArithmeticError(f'Wash failed to dry for {case}')
    if wet_fraction<=0 or sheet.surface_pigment.any() or sheet.pore_pigment.any():
        raise ArithmeticError(f'Expected wet-on-wet contact and a dry endpoint for {case}')
    np.testing.assert_allclose(sheet.supplied_water_ug,trial.water_ug,rtol=1.e-11)
    np.testing.assert_allclose(sheet.supplied_pigment_ug,trial.pigment_ug,rtol=1.e-11)
    np.testing.assert_allclose(sheet.deposited.sum(axis=(1,2))/ppm**2,trial.pigment_ug,rtol=1.e-11)
    np.testing.assert_allclose(sheet.balance()['water_error_ug'],0.,atol=1.e-8)

    variation, width, overlap = cross_metrics(sheet.deposited,ppm)
    result = Measures(height,float(bed.std()),factor,paper.surface_diffusivity_mm2_s,
                      100*variation,width,overlap,wet_fraction,sheet.time_s)
    print(f'{height:g} µm, {factor:g}×: blue variation {result.fine_blue_variation_percent:.2f}%, '
          f'width {width:.3f} mm, dry by {sheet.time_s:.1f} s',flush=True)
    return dry_view(sheet,trial.backing,bare_view(trial.backing)), result


def generate(out, jobs, *, fine=False):
    heights, factors = (FINE_VALUES, FINE_VALUES) if fine else (HEIGHTS_UM, MOBILITY)
    name = 'tooth-fluidity-fine' if fine else 'tooth-fluidity'
    highlight = (.75, .25) if fine else (6.5, 1.)
    trial = prepare(PPM)
    cases = list(product(heights,factors))
    solve = partial(simulate,trial=trial)
    if jobs==1:
        results = list(map(solve,cases))
    else:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(solve,cases))
    from .flow_view import grid_view
    panels = [rgb for rgb,_ in results]
    rows = [panels[i:i+len(factors)] for i in range(0,len(panels),len(factors))]
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as work:
        stage = Path(work)
        for detail,suffix in ((False,''),(True,'-detail')):
            image = grid_view(rows,heights,factors,highlight=highlight,detail=detail)
            image.save(stage/f'{name}{suffix}.png')
        with (stage/f'{name}.csv').open('w',newline='') as output:
            writer = csv.DictWriter(output, fieldnames=asdict(results[0][1]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(asdict(metrics) for _,metrics in results)
        for path in stage.iterdir():
            path.replace(out/path.name)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=GALLERY)
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--fine',action='store_true',
                        help='Compare shallow tooth and surface mobility in quarter increments from 0.25 to 1')
    args = parser.parse_args()
    if args.jobs<1:
        parser.error('--jobs must be positive')
    generate(args.out,args.jobs,fine=args.fine)
