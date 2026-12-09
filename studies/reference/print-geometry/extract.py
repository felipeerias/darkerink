# SPDX-License-Identifier: MPL-2.0
"""Read measured moving-print extents from chapter 3 of Murali's thesis."""

import argparse
import csv
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

# One plotted trace at 0.5 mm/s uses both yellow and orange path segments.
SPEED_COLOURS = {
    .05: {"1 0 0"}, .1: {"0 0 1"}, .2: {"0 1 0"}, .5: {"1 1 0", "1 .686 0"},
    1: {"0 1 1"}, 2: {"1 0 1"}, 5: {"0"},
}


def read_page(pdf, page):
    trace = subprocess.check_output(["mutool", "draw", "-F", "trace", "-o", "-", str(pdf), str(page)])
    return ElementTree.fromstring(trace)


def mapped(path, x, y):
    a, b, c, d, e, f = map(float, path.get("transform").split())
    return a*x + c*y + e, b*x + d*y + f


def circle_centre(path):
    x = .5 * (float(path[0].get("x")) + float(path[2].get("x3")))
    y = .5 * (float(path[0].get("y")) + float(path[2].get("y3")))
    return mapped(path, x, y)


def star_centre(path):
    vertices = [(float(p.get("x")), float(p.get("y"))) for p in path[0:10:2]]
    x, y = (sum(axis)/5 for axis in zip(*vertices))
    return mapped(path, x, y)


def nominal(value, settings):
    # Round a nominal condition on a log axis, without rounding the observation.
    match = [s for s in settings if abs(value/s - 1) < .001]
    return match[0] if match else None


def frequency_and_end(x, y):
    # Fig. 3.6b, logarithmic ticks at 10/100 Hz and 1/10 mm.
    return 10**(1 + (x-163.19532)/(263.09980-163.19532)), 10**((436.75160-y)/(436.75160-411.17677))


def author_simulation(pdf):
    settings = (10, 20, 30, 50, 100, 300, 500, 1000)
    ends = {}
    for p in read_page(pdf, 50).iter("fill_path"):
        if len(p) != 5 or p.get("color") != "1 0 0" or p[-1].tag != "closepath":
            continue
        # Data diamonds are 6.25 path units wide. The legend symbol is smaller.
        if p[2].get("x") != "6.25":
            continue
        vertices = [(float(v.get("x")), float(v.get("y"))) for v in p[:4]]
        x, y = mapped(p, *(sum(axis)/4 for axis in zip(*vertices)))
        if 385.60 < y < 452.15:
            hz, end = frequency_and_end(x, y)
            frequency = nominal(hz, settings)
            if frequency is None or frequency in ends:
                raise ValueError(f"Unexpected or duplicated model symbol at {hz:g} Hz")
            ends[frequency] = end
    if set(ends) != set(settings):
        raise ValueError("Incomplete Fig. 3.6b simulation series")
    for hz in settings:
        yield "3.6b", ".05", hz, 600, f"{ends[hz]:.4f}"


def end_observations(pdf):
    ends = {}
    for p in read_page(pdf, 50).iter("stroke_path"):
        # Fig. 3.6b, blue experimental stars, upper-left origin in PDF points.
        if len(p) != 12 or p.get("color") != "0 .447 .741":
            continue
        x, y = star_centre(p)
        hz, end = frequency_and_end(x, y)
        frequency = nominal(hz, (30, 100, 300, 500, 1000))
        if frequency and 385.60 < y < 452.15:
            ends[("3.6b", frequency, 600)] = end

    frequencies = {"0 0 1": 300, "1 0 0": 500}
    for p in read_page(pdf, 54).iter("fill_path"):
        # Fig. 3.11a, both colours are experimental time series.
        if len(p) != 5 or p[2].tag != "curveto" or p.get("color") not in frequencies:
            continue
        x, y = circle_centre(p)
        t = nominal(10**((x-176.6242)/(240.0393-176.6242)), (1, 10, 50, 100, 300, 600))
        if t and 71.83 < y < 178.08:
            ends[("3.11a", frequencies[p.get("color")], t)] = 10**((143.387-y)/(143.387-101.266))
    if len(ends) != 17:
        raise ValueError(f"Expected 17 wet-end markers, found {len(ends)}")
    for (figure, frequency, t), end in sorted(ends.items(), key=lambda row: (row[0][0] != "3.6b", *row[0][1:])):
        yield figure, ".05", frequency, t, f"{end:.4f}"


def visible_bounds(pdf):
    by_speed = {speed: [] for speed in SPEED_COLOURS}
    for p in read_page(pdf, 52).iter("stroke_path"):
        if len(p) != 6 or p[2].tag != "curveto":
            continue
        x, y = circle_centre(p)
        x_mm = (x-185.12035)*20/(247.64165-185.12035)
        excess = (139.25763-y)/(139.25763-93.95226)
        # Bound the search to the experimental panel, ahead of its legend.
        if -9 < x_mm < 45 and .2 <= excess <= 1.23:
            for speed, colours in SPEED_COLOURS.items():
                if p.get("color") in colours:
                    by_speed[speed].append(x_mm)
    for speed, points in by_speed.items():
        if not points:
            raise ValueError(f"No visible wet points for {speed} mm/s")
        yield f"{speed:g}", 1000, 30, ".2", f"{min(points):.4f}", f"{max(points):.4f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--bounds", action="store_true", help="extract Fig. 3.8a wet-support bounds")
    choice.add_argument("--author-simulation", action="store_true", help="extract only Fig. 3.6b simulated wet ends")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.bounds:
        writer.writerow(("speed_mm_s", "frequency_hz", "printed_length_mm", "min_excess_kg_kg",
                         "leftmost_visible_wet_x_mm", "rightmost_visible_wet_x_mm"))
        writer.writerows(visible_bounds(args.pdf))
    elif args.author_simulation:
        writer.writerow(("figure", "speed_mm_s", "frequency_hz", "time_s", "author_simulated_wet_end_mm"))
        writer.writerows(author_simulation(args.pdf))
    else:
        writer.writerow(("figure", "speed_mm_s", "frequency_hz", "time_s", "wet_end_mm"))
        writer.writerows(end_observations(args.pdf))


if __name__ == "__main__":
    main()
