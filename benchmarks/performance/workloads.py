# SPDX-License-Identifier: MPL-2.0
"""Measure serial CPU construction, stepping and rendering at scene checkpoints."""
import os
import platform
from time import perf_counter

import numpy as np
import scipy

from reference.painting import Painting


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
