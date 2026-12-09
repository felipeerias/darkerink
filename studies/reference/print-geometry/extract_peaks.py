# SPDX-License-Identifier: MPL-2.0
"""Extract moving-print moisture peaks and longitudinal profiles from Murali’s thesis."""

import argparse
from bisect import bisect_left
import csv
from pathlib import Path
import sys

from extract import mapped, nominal, read_page


def vertices(path):
    return [mapped(path, float(p.get("x")), float(p.get("y"))) for p in path]


def frequency_peaks(pdf):
    # Fig. 3.6a, labelled left-hand log scale. These vector paths join all
    # marker centres; the smaller legend symbols have no such data polyline.
    definitions = {
        "0 .447 .741": ("experiment", (30, 100, 300, 500, 1000)),
        "1 0 0": ("author_simulation", (10, 20, 30, 50, 100, 300, 500, 1000)),
    }
    peaks = {}
    for path in read_page(pdf, 50).iter("stroke_path"):
        specs = definitions.get(path.get("color"))
        if not specs or len(path) != len(specs[1]) or any(p.tag != "lineto" for p in path[1:]):
            continue
        xy = vertices(path)
        if not all(319.03 < y < 385.60 for _, y in xy):
            continue
        series, frequencies = specs
        for x, y in xy:
            hz = 10 ** (1. + (x - 163.19576) / (263.11366 - 163.19576))
            frequency = nominal(hz, frequencies)
            key = series, frequency
            if frequency is None or key in peaks:
                raise ValueError(f"Unexpected Fig. 3.6a frequency {hz:g} in {series}")
            peaks[key] = 2 ** ((334.21299 - y) / (352.98890 - 334.21299))
    for series, frequencies in definitions.values():
        if {hz for s, hz in peaks if s == series} != set(frequencies):
            raise ValueError(f"Missing Fig. 3.6a readings for {series}")
        for hz in frequencies:
            yield "3.6a", series, ".05", hz, 600, f"{peaks[series, hz]:.4f}"


def transient_peaks(pdf):
    # Fig. 3.10a. The long paths join the measured sample centres and pass
    # through x=0. Detached, low-signal segments lie farther down the print.
    colours = {"0": 1, "0 1 1": 10, "0 1 0": 50, "0 0 1": 100, "1 .686 0": 300, "1 0 0": 600}
    samples = {}
    x0 = 156.3249
    y0, y1 = 129.86536, 93.19605
    for path in read_page(pdf, 53).iter("stroke_path"):
        time = colours.get(path.get("color"))
        if time is None or len(path) < 9 or any(p.tag != "lineto" for p in path[1:]):
            continue
        xy = vertices(path)
        if not all(74.86 < y < y0 for _, y in xy) or not xy[0][0] < x0 < xy[-1][0]:
            continue
        if time in samples or any(x2 <= x1 for (x1, _), (x2, _) in zip(xy, xy[1:])):
            raise ValueError(f"Ambiguous Fig. 3.10a profile at {time} s")
        for (x1, a), (x2, b) in zip(xy, xy[1:]):
            if x1 <= x0 < x2:
                if x2 - x1 > .3:  # adjacent samples are about .09 mm apart
                    raise ValueError("A gap across the impingement point prevents interpolation")
                nozzle_y = a + (b - a) * (x0 - x1) / (x2 - x1)
                break
        peak_y = min(y for _, y in xy)
        samples[time] = (y0-peak_y)/(y0-y1), (y0-nozzle_y)/(y0-y1)
    if set(samples) != set(colours.values()):
        raise ValueError("Missing transient moisture profiles")
    for time, (peak, nozzle) in sorted(samples.items()):
        yield "3.10a", ".05", 300, time, f"{peak:.4f}", f"{nozzle:.4f}"


def longitudinal_profile(pdf):
    # Fig. 3.5a, sheet centreline. Black, orange, green, blue, and red
    # indicate increasing delivery frequency. Wet and thermal traces use
    # the same colours, so constrain data paths to the moisture axes.
    colours = {"0": 30, "1 .686 0": 100, "0 1 0": 300, "0 0 1": 500, "1 0 0": 1000}
    x0, x20 = 159.53693, 220.33457
    y0, y1 = 134.51079, 92.49005
    stations = [n / 4 for n in range(5)] + [n / 2 for n in range(3, 11)] + [2.5*n for n in range(3, 17)]
    samples = {}
    for path in read_page(pdf, 49).iter("stroke_path"):
        hz = colours.get(path.get("color"))
        if hz is None or len(path) < 2 or any(p.tag != "lineto" for p in path[1:]):
            continue
        xy = vertices(path)
        if not all(71.47 <= y <= y0 + .001 for _, y in xy):
            continue
        x = [(u - x0)*20/(x20 - x0) for u, _ in xy]
        values = [(y0 - v)/(y0 - y1) for _, v in xy]
        # Adjacent samples on the traces are spaced 0.090–0.094 mm.
        # Exclude the legend/axis guides, and isolated far-tail fragments
        # whose entire trace is below 0.2 kg/kg. Keep low samples within
        # an eligible run. Interpolate strictly inside a single path.
        if max(values) < .2 or any(not 0 < b - a <= .105 for a, b in zip(x, x[1:])):
            continue
        for distance in stations:
            if not x[0] <= distance <= x[-1]:
                continue
            i = max(1, bisect_left(x, distance))
            fraction = (distance-x[i-1])/(x[i]-x[i-1])
            key = hz, distance
            if key in samples:
                raise ValueError(f"Overlapping Fig. 3.5a data paths at {key}")
            samples[key] = values[i-1] + fraction*(values[i]-values[i-1])
    if {hz for hz, _ in samples} != set(colours.values()):
        raise ValueError("Missing wet trace in Fig. 3.5a")
    for (hz, distance), value in sorted(samples.items()):
        yield "3.5a", ".05", hz, 600, f"{distance:g}", f"{value:.4f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--longitudinal", action="store_true", help="read the frequency-dependent profiles in Fig. 3.5a")
    choice.add_argument("--transient", action="store_true", help="read the time sequence at 300 Hz in Fig. 3.10a")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.longitudinal:
        writer.writerow(("figure", "speed_mm_s", "frequency_hz", "time_s",
                         "x_downstream_mm", "centre_excess_kg_kg"))
        writer.writerows(longitudinal_profile(args.pdf))
    elif args.transient:
        writer.writerow(("figure", "speed_mm_s", "frequency_hz", "time_s",
                         "centreline_peak_excess_kg_kg", "nozzle_excess_kg_kg"))
        writer.writerows(transient_peaks(args.pdf))
    else:
        writer.writerow(("figure", "series", "speed_mm_s", "frequency_hz", "time_s", "peak_excess_kg_kg"))
        writer.writerows(frequency_peaks(args.pdf))
