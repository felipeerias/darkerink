# SPDX-License-Identifier: MPL-2.0
"""Read the measured IR time histories and centreline minima from Murali's thesis."""

import argparse
from bisect import bisect_left
import csv
from pathlib import Path
import sys

from extract import circle_centre, mapped, nominal, read_page


TIMES = (1, 10, 50, 100, 300, 600)


def cooling_history(pdf):
    # Page coordinates of the 1 and 100 s ticks, and the 1 and 10 K ticks.
    x1, x100 = 176.56746, 303.48158
    y1, y10 = 247.65804, 177.96257
    frequencies = {"0 0 1": 300, "1 0 0": 500}
    points = {}
    for path in read_page(pdf, 54).iter("fill_path"):
        frequency = frequencies.get(path.get("color"))
        if frequency is None or len(path) != 5 or any(p.tag != "curveto" for p in path[1:]):
            continue
        x, y = circle_centre(path)
        if not y10 < y < 284.10:  # lower panel only
            continue
        time = nominal(10 ** (2 * (x-x1) / (x100-x1)), TIMES)
        if time is None or (frequency, time) in points:
            raise ValueError("Unexpected or duplicate time in Fig. 3.11b")
        points[frequency, time] = 10 ** ((y1-y) / (y1-y10))
    for frequency in sorted(frequencies.values()):
        for time in TIMES:
            yield "3.11b", ".05", frequency, time, f"{points[frequency, time]:.4f}"


def centerline_minima(pdf):
    # Fig. 3.10b. Absolute °C scale. Each coloured polyline joins 158 IR samples.
    x0, x20 = 156.3249, 219.9906
    y17, y20 = 185.108, 166.774
    times = {"0": 1, "0 1 1": 10, "0 1 0": 50, "0 0 1": 100, "1 .686 0": 300, "1 0 0": 600}
    rows = {}
    for path in read_page(pdf, 53).iter("stroke_path"):
        time = times.get(path.get("color"))
        if time is None or len(path) != 158 or any(p.tag != "lineto" for p in path[1:]):
            continue
        xy = [mapped(path, float(p.get("x")), float(p.get("y"))) for p in path]
        if not all(130.10 < y <= y17 for _, y in xy):
            continue
        xs = [(x-x0) * 20 / (x20-x0) for x, _ in xy]
        temperatures = [17 + (y17-y) * 3 / (y17-y20) for _, y in xy]
        # The plot frame clips the first and last line segments.
        if time in rows or any(not .44 < b-a < .45 for a, b in zip(xs[1:-2], xs[2:-1])):
            raise ValueError("Unexpected centreline sample spacing or duplicate IR trace")
        minimum = min(temperatures)
        cold_x = [x for x, t in zip(xs, temperatures) if t == minimum]
        i = bisect_left(xs, 0)
        nozzle = temperatures[i-1] - xs[i-1] * (temperatures[i]-temperatures[i-1]) / (xs[i]-xs[i-1])
        rows[time] = minimum, cold_x[0], cold_x[-1], nozzle
    for time in TIMES:
        yield "3.10b", ".05", 300, time, *(f"{v:.4f}" for v in rows[time])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("series", choices=("history", "minima"))
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    header = ["figure", "speed_mm_s", "frequency_hz", "time_s"]
    if args.series == "history":
        writer.writerow(header + ["maximum_cooling_k"])
        writer.writerows(cooling_history(args.pdf))
    else:
        writer.writerow(header + ["minimum_temperature_c", "coldest_x_first_mm", "coldest_x_last_mm", "nozzle_temperature_c"])
        writer.writerows(centerline_minima(args.pdf))
