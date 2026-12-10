# SPDX-License-Identifier: MPL-2.0
"""Water supply to a prescribed contact in Murali's 500 Hz moving-print model.

Section 3.5.3 gives the simulated passage time 2*R/v ≈ 10 s at v=.05 mm/s,
implying R ≈ .25 mm. Here the reference water law transports the moisture
from an imposed disk at .99 of the measured available sheet capacity. The
required input is compared to the nominal experimental rate of 13 µg/s.
"""

import argparse
import json
from math import isfinite

import numpy as np

from reference.transport.planar_line import PlanarLine
from .print_mechanisms import CLOCK_LOSS, FROZEN_D
from .printed_line import CAPACITY_UG_MM2


class PrescribedContact(PlanarLine):
    """A prewetted contact of specified radius and saturation, with unknown supply.

    A cell is in contact when its centre lies inside the swept disk. At each
    source split, restore the contacted cells to target, counting every added
    microgram. Cell membership makes the footprint converge with mesh size.
    """

    def __init__(self, radius_mm, speed_mm_s, *, target=.99, capacity_ug_mm2=CAPACITY_UG_MM2,
                 diffusivity_mm2_s=FROZEN_D, loss_per_s=CLOCK_LOSS, power=8.,
                 x_bounds_mm=(-3., 10.), half_width_mm=3., dx_mm=.05, dy_mm=.05):
        if not isfinite(radius_mm) or radius_mm <= 0. or not 0. < target <= 1.:
            raise ValueError("Radius must be finite and positive and target in (0, 1]")
        super().__init__(0., speed_mm_s, capacity_ug_mm2=capacity_ug_mm2,
                         diffusivity_mm2_s=diffusivity_mm2_s, loss_per_s=loss_per_s,
                         surface_diffusivity_mm2_s=diffusivity_mm2_s, power=power,
                         footprint_mm=2.*radius_mm, x_bounds_mm=x_bounds_mm,
                         half_width_mm=half_width_mm, dx_mm=dx_mm, dy_mm=dy_mm)
        self.radius_mm = radius_mm
        self.target = target
        self.initial_water_ug = self._restore(0., 0.)
        if not self.initial_water_ug:
            raise ValueError("No cell centre lies in the initial disk. Refine the mesh.")
        self.resupplied_water_ug = 0.

    def _restore(self, x0, x1):
        xs, ys = self.x_centres_mm, self.y_centres_mm
        i = np.searchsorted(xs, x0 - self.radius_mm)
        j = np.searchsorted(xs, x1 + self.radius_mm, side="right")
        n = np.searchsorted(ys, self.radius_mm, side="right")
        # Distance to the segment traced by the centre. This also detects
        # cells crossed between consecutive substep endpoints.
        offset = np.maximum(np.maximum(x0 - xs[i:j], xs[i:j] - x1), 0.)
        contact = offset[:, None]**2 + ys[None, :n]**2 <= self.radius_mm**2
        patch = self._water[i:j, :n]
        addition = np.where(contact, np.maximum(self.target - patch, 0.), 0.)
        patch += addition
        return self._mass_per_cell * addition.sum()

    def _deposit(self, start, end):
        self.resupplied_water_ug += self._restore(self.speed_mm_s * start, self.speed_mm_s * end)

    @property
    def supplied_water_ug(self):
        return self.initial_water_ug + self.resupplied_water_ug


def measure_supply(radius_mm, spacing_mm, step_s, target=.99):
    speed, sample_times = .05, (32., 64., 96., 128.)
    line = PrescribedContact(radius_mm, speed, target=target, dx_mm=spacing_mm, dy_mm=spacing_mm)
    previous = 0.
    windows = []
    for end in sample_times:
        start = line.time_s
        line.advance_to(end, max_step_s=step_s)
        windows.append(dict(start_s=start, end_s=end,
                            rate_ug_s=(line.resupplied_water_ug - previous)/(end-start)))
        previous = line.resupplied_water_ug
    return dict(radius_mm=radius_mm, speed_mm_s=speed, target=line.target,
                dx_mm=line.dx_mm, dy_mm=line.dy_mm, step_s=step_s,
                initial_water_ug=line.initial_water_ug, resupplied_water_ug=line.resupplied_water_ug,
                evaporated_ug=line.evaporated_water_ug, internal_ug=line.pore_water_ug,
                surface_ug=line.surface_water_ug, balance_error_ug=line.water_balance_error_ug,
                edge_saturation=line.edge_saturation, windows=windows,
                travel_only_rate_ug_s=2.*radius_mm*speed*line.target*line.capacity_ug_mm2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius", type=float, action="append", help="disk radius in mm (repeatable, default .25)")
    parser.add_argument("--spacing", type=float, default=.05, help="maximum cell width in both directions in mm")
    parser.add_argument("--target", type=float, default=.99, help="maintained fraction of available sheet capacity")
    parser.add_argument("--step", type=float, default=.0625, help="maximum step in seconds")
    args = parser.parse_args()
    print(json.dumps([measure_supply(r, args.spacing, args.step, args.target) for r in args.radius or [.25]],
                     allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
