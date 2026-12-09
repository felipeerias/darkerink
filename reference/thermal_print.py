# SPDX-License-Identifier: MPL-2.0
"""Run the NF moving-print heat calculation and compare it with infrared and optical measurements."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import partial
import json
from pathlib import Path

import numpy as np

from .contact_hydraulics import ContactPotential
from .paper_evaporation import AMBIENT_C
from .print_mechanisms import FROZEN_D
from .thermal_line import ThermalLine


ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = ROOT/"studies/reference/print-geometry"
TRANSPORT = ROOT/"studies/reference/transport"
DEFAULT_SPEEDS = [.05,.1,.2,.5,1.,2.,5.]
FREQUENCIES = [30.,100.,300.,500.,1000.]
IR_TIMES = [1.,10.,50.,100.,300.,600.]
MOISTURE = 94./77.


def measure(line, save_field):
    x = line.speed_mm_s*line.time_s-line.x_centres_mm[::-1]
    temp = AMBIENT_C+line.delta_k[::-1,0]
    moisture = MOISTURE*line.pore_saturation[::-1,0]
    row = dict(time_s=line.time_s, maximum_cooling_k=-line.delta_k.min(),
               centreline_coldest_x_mm=x[np.argmin(temp)], minimum_temperature_c=temp.min(),
               nozzle_temperature_c=np.interp(0.,x,temp),
               wet_end_mm=line.wet_interval_mm(.1/MOISTURE)[1],
               water_fwhm_mm=(line.pore_width_mm(20.) if x[0] <= 20. <= x[-1] else None),
               centre_moisture_kg_kg=(np.interp(20.,x,moisture) if x[0] <= 20. <= x[-1] else None),
               input_ug=line.supplied_water_ug, sheet_ug=line.pore_water_ug, pool_ug=line.surface_water_ug,
               net_evaporated_ug=line.evaporated_water_ug, condensed_ug=line.condensed_water_ug,
               edge_saturation=line.edge_saturation,
               water_balance_ug=line.water_balance_error_ug, heat_terms_j=line.heat_j.copy(),
               sorption_j=line.sorption_heat_j, sensible_j=line.sensible_heat_j,
               heat_balance_j=line.heat_balance_error_j,
               centreline_x_mm=x.tolist(), centreline_temp_c=temp.tolist(), centreline_moisture=moisture.tolist())
    if save_field:
        row["field"] = dict(x_edges_mm=(line.speed_mm_s*line.time_s-line.x_edges_mm[::-1]).tolist(),
                            y_edges_mm=line.y_edges_mm.tolist(),
                            added_moisture=np.round(MOISTURE*line.pore_saturation[::-1],5).tolist(),
                            temperature_c=np.round(AMBIENT_C+line.delta_k[::-1],5).tolist())
    return row


def run_case(case, *, dx, dy, step, side, margin, times_override=None):
    law, speed, freq = case
    if not np.isfinite(speed) or speed <= 0. or not np.isfinite(freq) or freq <= 0.:
        raise ValueError("A moving print requires a positive speed and frequency")
    times = sorted(set(times_override)) if times_override else (
        IR_TIMES if speed==.05 and freq in (300.,500.) else [30./speed])
    if any(not np.isfinite(t) or t <= 0. for t in times):
        raise ValueError("Observation times must be positive and finite")
    length = speed*max(times)
    line = ThermalLine(.026*freq,speed,hydraulic=ContactPotential(law,full_saturation=True),
                       capacity_ug_mm2=94.,source="fixed_disk", surface_diffusivity_mm2_s=FROZEN_D,
                       x_bounds_mm=(-margin,length+margin),half_width_mm=side,dx_mm=dx,dy_mm=dy)
    rows = []
    for end in times:
        line.advance_to(end,max_step_s=min(step,.1/speed))
        rows.append(measure(line, speed==.2 and freq==1000.))
    return dict(law=law,speed_mm_s=speed,frequency_hz=freq,dx_mm=line.dx_mm,dy_mm=line.dy_mm,
                max_step_s=min(step,.1/speed),half_width_mm=side,margin_mm=margin,rows=rows)


def run(args):
    cases = [(law,v,f) for law in args.law for v in args.speed for f in args.frequency
             if v==.05 or f==1000.]
    if not cases:
        raise ValueError("The observed sweeps use 0.05 mm/s, or 1000 Hz at the remaining speeds")
    fn = partial(run_case,dx=args.dx,dy=args.dy,step=args.step,side=args.side,margin=args.margin,times_override=args.time)
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        results = list(executor.map(fn,cases))
    args.output.write_text(json.dumps(results,allow_nan=False))


def read_rows(path):
    with path.open() as stream:
        return [{k:(v if k=="figure" else float(v)) for k,v in row.items()} for row in csv.DictReader(stream)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--law", nargs="+", choices=("text","table"), default=["text","table"])
    parser.add_argument("--speed", nargs="+", type=float, default=DEFAULT_SPEEDS)
    parser.add_argument("--frequency", nargs="+", type=float, default=FREQUENCIES)
    parser.add_argument("--time", nargs="+", type=float, help="override observation times in seconds")
    parser.add_argument("--dx", type=float, default=.2)
    parser.add_argument("--dy", type=float, default=.1)
    parser.add_argument("--step", type=float, default=.5)
    parser.add_argument("--side", type=float, default=14.)
    parser.add_argument("--margin", type=float, default=16.)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
