# SPDX-License-Identifier: MPL-2.0
"""CPU trajectories at the browser boundary for exercising the evaluator."""
import numpy as np

from benchmarks.webgpu.browser import field_stride
from benchmarks.webgpu.brushes import coat_count
from reference.painting import Painting


def pack(scene):
    painting = Painting(scene)
    n = len(painting.names)
    lifted = None
    if any(a["kind"] == "lift" for a in scene["actions"]):
        lifted = np.zeros((n+1, *painting.sheet.shape), dtype=np.float32)
        lift = painting.sheet.lift

        def record(demand):
            water, pigments = lift(demand)
            lifted[0] += water
            lifted[1:] += pigments
            return water, pigments
        painting.sheet.lift = record
    for time in painting.observations:
        painting.advance_to(time)
        sheet = painting.sheet
        fields = np.zeros((*sheet.shape, field_stride(n, coat_count(scene))), dtype=np.float32)
        fields[..., 0] = sheet.surface_water
        fields[..., 1] = sheet.pore_water
        for k in range(n):
            fields[..., 2+4*k:6+4*k] = np.stack([sheet.surface_pigment[k], sheet.pore_pigment[k],
                                                  sheet.deposited[k], sheet.pore_deposit[k]], axis=-1)
        fields[..., 2+4*n] = sheet.evaporated_water_ug / (np.prod(sheet.shape)*painting.spacing**2)
        for j, coat in enumerate(painting.glazes):
            offset = 3+4*n+j*n
            fields[..., offset:offset+n] = coat.transpose(1, 2, 0)
        if painting.brushes or lifted is not None:
            remaining = np.array([[b.remaining_water_ug, *b.remaining_pigment_ug] for b in painting.brushes])
            yield fields, painting.image(), remaining.reshape(-1, 1+n), None if lifted is None else lifted.copy()
        else:
            yield fields, painting.image()
