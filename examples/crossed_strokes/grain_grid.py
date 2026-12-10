# SPDX-License-Identifier: MPL-2.0
"""Crossed watercolour strokes on height-matched paper topographies."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from functools import partial
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, PngImagePlugin
from scipy.ndimage import gaussian_filter

from reference.coldpress_paper import coldpress_surface
from .replay import GALLERY, SIDE_MM
from reference.fibre_paper import fibre_surface
from examples.shared.grain import _sample
from .flow_grid import PPM, REFERENCE_HEIGHT_UM, prepare, simulate
from studies.reference.appearance.audit_surface import correlation_length


LABELS = ('Original tooth', 'Mixed fibres', 'Directional fibres', 'Scanned grain')
HEIGHTS_UM = (.25, .5, 2., 6.5)
FLOW = .25
SEED = 31
ANGLE = 35.
SCAN = (Path(__file__).resolve().parents[2] / 'studies/reference/appearance'
        / 'terschelling-relative-height.png')


def specimens(trial, *, generated=False):
    """Give each candidate the exact sampled RMS height of the original sheet."""
    original = trial.reference_relief
    with Image.open(SCAN) as source:
        scan = np.asarray(source, dtype=float)
    # Assign the 960-square source crop to the 48 mm page. The scan channel
    # stores relative heights. Its absolute horizontal and vertical scales
    # in this trial, as well as the 0.35 mm smoothing, are specified choices.
    scan = gaussian_filter(scan, .35*len(scan)/SIDE_MM, mode='reflect')
    if generated:
        surfaces = [scan]
        surfaces.extend(coldpress_surface(SIDE_MM, SIDE_MM, seed=seed) for seed in (31, 32))
        beds = []
    else:
        surfaces = [fibre_surface(SIDE_MM, SIDE_MM, seed=SEED, grain_angle_deg=angle)
                    for angle in (None, ANGLE)]
        surfaces.append(scan)
        beds = [original]
    for surface in surfaces:
        sampled = _sample(surface, *original.shape).astype(float)
        beds.append((sampled-sampled.mean()) * (original.std(dtype=float)/sampled.std()))
    return beds


def geometry(bed, ppm):
    dy, dx = np.gradient(bed, 1000/ppm)
    slope = np.hypot(dx, dy)
    # The smaller eigenvalue of the gradient tensor is along the ridges.
    tensor = [[np.mean(dx*dx), np.mean(dx*dy)], [np.mean(dx*dy), np.mean(dy*dy)]]
    values, axes = np.linalg.eigh(tensor)
    return dict(rms_slope=np.sqrt(np.mean(slope**2)), p95_slope=np.percentile(slope,95),
                ridge_axis_deg=np.rad2deg(np.arctan2(axes[1,0],axes[0,0])) % 180,
                gradient_variance_ratio=values[1]/values[0],
                correlation_x_mm=correlation_length(bed,1/ppm),
                correlation_y_mm=correlation_length(bed.T,1/ppm))


def replay(case, *, trial, beds, labels=LABELS):
    height, index = case
    bed = beds[index]
    rgb, stats = simulate((height, FLOW), trial=replace(trial, reference_relief=bed))
    return rgb, dict(pattern=labels[index], **asdict(stats),
                     **geometry(bed*(height/REFERENCE_HEIGHT_UM),trial.ppm))


def save_plate(image, path):
    # Keep the source credit and permission with each independently shared PNG.
    info = PngImagePlugin.PngInfo()
    with Image.open(SCAN) as source:
        for key in ('Source', 'Notice'):
            info.add_text(key, source.info[key])
    image.save(path, pnginfo=info)


def generate(out, jobs, *, generated=False):
    trial = prepare(PPM)
    beds = specimens(trial, generated=generated)
    labels = ('Scanned grain', 'Generated · seed 31', 'Generated · seed 32') if generated else LABELS
    heights = (.5, 2.) if generated else HEIGHTS_UM
    prefix = 'generated-coldpress' if generated else 'fibre-grain'
    cases = list(product(heights, range(len(beds))))
    solve = partial(replay, trial=trial, beds=beds, labels=labels)
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = list(pool.map(solve, cases))
    from .grain_view import paint_grid, paper_grid
    images = [im for im, _ in results]
    rows = [images[i:i+len(beds)] for i in range(0,len(images),len(beds))]
    stats = [stat for _, stat in results]
    sampled = [row['tooth_sample_rms_um'] for row in stats[::len(beds)]]
    unit_beds = [(z-z.mean(dtype=float))/z.std(dtype=float) for z in beds]
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        save_plate(paint_grid(rows, labels, heights, sampled), stage/f'{prefix}-strokes.png')
        save_plate(paper_grid(unit_beds, labels, PPM, sampled[heights.index(2.)]), stage/f'{prefix}-relief.png')
        with (stage/f'{prefix}.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=stats[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(stats)
        for path in stage.iterdir():
            path.replace(out/path.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=GALLERY)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--generated', action='store_true', help='Compare the scanned grain with two fresh sheets')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    generate(args.out, args.jobs, generated=args.generated)
