# SPDX-License-Identifier: MPL-2.0
"""Run neutral painting scenes, compare full checkpoints, and measure CPU workloads."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
import scipy
from PIL import __version__ as pillow_version

from .painting import Painting, replay


DATA = Path(__file__).with_name('benchmarks')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(out):
    """Write reference snapshots and provenance. Ordinary checks never update them."""
    root = DATA.parents[1]
    source_names = ('painting.py', 'paint_brush.py', 'brush_movements.py', 'paint_transport.py',
                    'hydraulic_line.py', 'paper_ink.py', 'ink_drops.py', 'paper_relief.py',
                    'paint_optics.py', 'paint-depths.csv', 'paint-paper.csv', 'paint-d65-weights.csv')
    paths = [Path('reference')/name for name in source_names]
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    subprocess.run(['git', 'diff', '--quiet', revision, '--', *paths], cwd=root, check=True)
    scenes = sorted((DATA/'scenes').glob('*.json'))
    if not scenes:
        raise ValueError('No input scenes to freeze')
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as scratch:
        work = Path(scratch)
        archive = work/'cpu-v1.zip'
        with ZipFile(archive, 'w') as frozen:
            for scene in scenes:
                dest = work/scene.stem
                replay(json.loads(scene.read_text()), dest, save_fields=True)
                for item in sorted(dest.iterdir()):
                    info = ZipInfo(item.relative_to(work).as_posix())
                    frozen.writestr(info, item.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=6)
        manifest = {'version': 1, 'model_revision': revision, 'reference_archive': archive.name,
                    'archive_sha256': digest(archive),
                    'runtime': {'python': platform.python_version(), 'numpy': np.__version__,
                                'scipy': scipy.__version__, 'pillow': pillow_version},
                    'model_sha256': {str(p): digest(root/p) for p in paths},
                    'scenes_sha256': {p.stem: digest(p) for p in scenes}}
        record = work/'manifest.json'
        record.write_text(json.dumps(manifest, indent=2)+'\n')
        archive.replace(out/archive.name)
        record.replace(out/record.name)


def read_cases(selection=()):
    manifest = json.loads((DATA / 'manifest.json').read_text())
    available = manifest['scenes_sha256']
    if set(available) != {p.stem for p in (DATA/'scenes').glob('*.json')}:
        raise ValueError('The frozen manifest and scene directory list different cases')
    if unknown := set(selection) - available.keys():
        raise ValueError(f'Unknown scene IDs: {sorted(unknown)}')
    cases = {}
    for name in selection or available:
        path = DATA / 'scenes' / (name+'.json')
        if digest(path) != available[name]:
            raise ValueError(f'{name}: scene differs from the frozen input')
        cases[name] = json.loads(path.read_text())
    return manifest, cases


def check(candidate, cases, manifest):
    from .bench_compare import compare_runs

    archive = DATA / manifest['reference_archive']
    if digest(archive) != manifest['archive_sha256']:
        raise ValueError('CPU archive differs from the frozen reference')
    with TemporaryDirectory(prefix='darkerink-expected-') as temp:
        with ZipFile(archive) as frozen:
            # Only the bundled, checksum-checked CPU archive is unpacked.
            frozen.extractall(temp, [p for p in frozen.namelist() if p.split('/')[0] in cases])
        by_case = {name: compare_runs(Path(temp)/name, candidate/name) for name in cases}
    return {'suite': manifest['version'], 'model_revision': manifest['model_revision'],
            'passed': all(r['passed'] for r in by_case.values()), 'cases': by_case}


def timed_run(scene):
    start = perf_counter()
    p = Painting(scene)
    initialisation = perf_counter()-start
    advance = render = 0.
    for t in p.observations:
        start = perf_counter()
        p.advance_to(t)
        advance += perf_counter()-start
        start = perf_counter()
        p.image()
        render += perf_counter()-start
    return {'init_s': initialisation, 'advance_s': advance, 'render_s': render,
            'simulated_s_per_wall_s': p.observations[-1]/advance}


def refinement(cases):
    """Hold source doses fixed and report field displacement on the original cells."""
    from .paint_scene_check import compare, solve

    result = {}
    for name, scene in cases.items():
        original = solve((scene, 1, 1))
        short_step = solve((scene, 1, 2))
        fine_grid = solve((scene, 2, 2))
        area = scene['spacing_mm']**2
        result[name] = {'species': list(scene['paints']),
                        'half_step': compare(original, short_step, area),
                        'half_spacing_at_half_step': compare(short_step, fine_grid, area)}
    return result


def write_refinement_summary(result, stream):
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(('scene', 'refinement', 'max_surface_water_l1_ug', 'max_pore_water_l1_ug',
                     'max_single_species_retained_l1_ug', 'max_rgb_rmse_levels', 'time_of_max_rgb_s'))
    for name, study in result.items():
        for variant in ('half_step', 'half_spacing_at_half_step'):
            rows = study[variant]
            peak = max(rows, key=lambda r: r['display_rgb_rmse_levels'])
            maxima = (max(r['surface_water_l1_ug'] for r in rows), max(r['pore_water_l1_ug'] for r in rows),
                      max(max(r['retained_pigment_l1_ug_per_species']) for r in rows), peak['display_rgb_rmse_levels'])
            writer.writerow((name, variant, *(format(v, '.8g') for v in maxima), peak['time_s']))


def timings(cases, repeat, grid_scale):
    if repeat < 1 or grid_scale < 1:
        raise ValueError('The number of measured runs and grid scale must both be positive')
    result = {}
    for name, original in cases.items():
        scene = {**original, 'spacing_mm': original['spacing_mm']/grid_scale}
        first = timed_run(scene)
        warm = [timed_run(scene) for _ in range(repeat)]
        result[name] = {'sheet_mm': scene['size_mm'], 'spacing_mm': scene['spacing_mm'],
                        'cells_xy': [round(v/scene['spacing_mm']) for v in scene['size_mm']],
                        'paints': list(scene['paints']), 'physical_end_s': scene['observations_s'][-1],
                        'checkpoints': len(scene['observations_s']), 'first_run': first, 'warm_runs': warm,
                        'warm_median': {k: float(np.median([run[k] for run in warm])) for k in first}}
    return {'backend': 'Python CPU', 'platform': platform.platform(), 'machine': platform.machine(),
            'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
            'openblas_num_threads': os.getenv('OPENBLAS_NUM_THREADS'), 'cases': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run', help='export each case using the ordinary CPU scene replay')
    run.add_argument('out', type=Path)
    compare = sub.add_parser('check', help='compare exported checkpoints to the frozen CPU archive')
    compare.add_argument('candidate', type=Path)
    compare.add_argument('--report', type=Path, help='save full per-time errors as JSON')
    refine = sub.add_parser('refine', help='compare independent time and space refinements at each checkpoint')
    refine.add_argument('--summary', action='store_true', help='write a compact CSV of worst checkpoint errors')
    measure = sub.add_parser('time', help='measure fixed CPU workloads serially, excluding export and comparison')
    measure.add_argument('--repeat', type=int, default=3)
    measure.add_argument('--grid-scale', type=int, default=1, help='multiply cells per axis on the same physical sheet')
    capture = sub.add_parser('freeze', help='build a reviewable reference archive and manifest in a chosen directory')
    capture.add_argument('out', type=Path)
    for cmd in (run, compare, refine, measure):
        cmd.add_argument('--case', action='append', default=[], help='scene ID, repeat to select several')
    sub.add_parser('list', help='show available cases and their simulated duration')
    args = parser.parse_args()
    if args.command == 'freeze':
        freeze(args.out)
        return 0
    manifest, cases = read_cases(getattr(args, 'case', ()))
    if args.command == 'list':
        for name, scene in cases.items():
            print(f"{name:25} {scene['observations_s'][-1]:6g} s  {scene['title']}")
    elif args.command == 'run':
        for name, scene in cases.items():
            replay(scene, args.out/name, save_fields=True)
            print(name, flush=True)
    elif args.command == 'check':
        report = check(args.candidate, cases, manifest)
        if args.report:
            args.report.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
        for name, r in report['cases'].items():
            print(name, 'PASS' if r['passed'] else 'FAIL', *r['errors'][:2])
        return 0 if report['passed'] else 1
    elif args.command == 'refine':
        result = refinement(cases)
        if args.summary:
            write_refinement_summary(result, sys.stdout)
        else:
            print(json.dumps(result, indent=2, allow_nan=False))
    else:
        report = timings(cases, args.repeat, args.grid_scale)
        report.update(suite=manifest['version'], reference_archive_sha256=manifest['archive_sha256'])
        print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
