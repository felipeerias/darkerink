# SPDX-License-Identifier: MPL-2.0
"""Recover paired water widths and centreline moisture from Murali's thesis, page 43."""

import argparse
import csv
from math import log10
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree


# Colours of the experimental longitudinal profiles in Fig. 3.8a.
SERIES = {
    .05: "1 0 0", .1: "0 0 1", .2: "0 1 0", .5: "1 1 0",
    1.: "0 1 1", 2.: "1 0 1", 5.: "0",
}


def points(path):
    a, b, c, d, e, f = map(float, path.get("transform").split())
    xy = ((float(p.get("x")), float(p.get("y"))) for p in path if p.get("x") is not None)
    return [(a*x + c*y + e, b*x + d*y + f) for x, y in xy]


def centre_moisture(paths, colour, distance_mm):
    # The four Bézier arcs in each circular measurement marker are symmetric.
    # In the source geometry the centre is midway between the first move and
    # the endpoint of the second arc. The sheet's centreline has x=0 at the jet.
    x_cut = 185.12035 + distance_mm*(247.64165 - 185.12035)/20.
    samples = []
    for line in paths:
        if line.get("color") != colour or len(line) != 6 or line[2].tag != "curveto":
            continue
        a, b, c, d, e, f = map(float, line.get("transform").split())
        if 180 < e < 300 and 71.29 <= f <= 139.26:
            mid_x = (float(line[0].get("x")) + float(line[2].get("x3"))) / 2
            mid_y = (float(line[0].get("y")) + float(line[2].get("y3"))) / 2
            samples.append((a*mid_x + c*mid_y + e, b*mid_x + d*mid_y + f))
    samples.sort()
    for (x1, y1), (x2, y2) in zip(samples, samples[1:]):
        # Cutting across a substantial blank in a noisy trace is ambiguous.
        if x1 <= x_cut < x2 and x2-x1 < 1:
            y = y1 + (y2-y1)*(x_cut-x1)/(x2-x1)
            return (139.25763-y)/(139.25763-93.95226)
    raise ValueError(f"No resolved centreline sample at {distance_mm} mm for {colour}")


def cooling_measurements(paths):
    # Fig. 3.8b uses stroked centreline curves, including an orange stroke for
    # the yellow 0.5 mm/s moisture series in the panel above. Positive = cooling.
    for speed, moisture_colour in SERIES.items():
        colour = "1 .686 0" if speed == .5 else moisture_colour
        candidates = []
        for line in paths:
            if line.get("color") != colour or len(line) < 100:
                continue
            xy = points(line)
            if xy and 150 < xy[0][0] < 165 and 146 < xy[0][1] < 162:
                candidates.append((line, xy))
        if len(candidates) != 1:
            raise ValueError(f"Expected one thermal curve at {speed} mm/s")
        line, xy = candidates[0]
        locations = (5, 10, 15, 20, 25) if speed == .2 else (20,)
        for distance in locations:
            x_cut = 185.12035 + distance * (247.64165 - 185.12035) / 20
            values = []
            for node, (x1, y1), (x2, y2) in zip(line[1:], xy, xy[1:]):
                if node.tag == "lineto" and x1 <= x_cut < x2 and x2-x1 < 1.5:
                    y = y1 + (y2-y1) * (x_cut-x1)/(x2-x1)
                    values.append((y-153.21779) * 6/(194.40705-153.21779))
            if len(values) != 1:
                raise ValueError(f"Ambiguous thermal reading at {speed} mm/s, {distance} mm")
            yield (f"{speed:g}", distance, f"{distance/speed:g}", f"{values[0]:.4f}")


def width_markers(paths, *, author_simulation=False):
    """Read individual Fig. 3.9a symbols on the shared logarithmic axes."""
    markers = []
    for line in paths:
        if author_simulation:
            if (line.get("color") != "1 0 0" or len(line) != 6 or
                    line[1].tag != "lineto" or line[-1].tag != "closepath"):
                continue
            vertices = points(line)[:4]  # Four corners of the open red diamond.
        else:
            if line.get("color") != "0 .447 .741" or len(line) != 12:
                continue
            vertices = points(line)[0:10:2]  # Five outer vertices of the blue star.
        x = sum(v[0] for v in vertices) / len(vertices)
        y = sum(v[1] for v in vertices) / len(vertices)
        if 300.08 < y < 347.6:
            markers.append((x, y))

    for speed in SERIES:
        # x=.1 and 1 mm/s ticks are at 207.67 and 290.47 points.
        expected = 207.67 + 82.8 * log10(speed/.1)
        matches = [(x, y) for x, y in markers if abs(x-expected) < .1]
        if len(matches) != 1:
            raise ValueError(f"Expected one FWHM marker at {speed} mm/s, found {matches}")
        x, y = matches[0]
        width = 10**(2*(326.35975-y)/(326.35975-300.07777))
        yield speed, width, x, y


def measure(paths):
    for speed, width, x, y in width_markers(paths):
        yield (f"{speed:g}", 26, 20, 30, f"{20/speed:g}", f"{26/speed:g}", f"{width:.4f}",
               f"{centre_moisture(paths, SERIES[speed], 20.):.4f}", f"{x:.4f}", f"{y:.4f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="Murali's TU/e thesis")
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument("--cooling", action="store_true", help="extract co-located cooling from Fig. 3.8b")
    outputs.add_argument("--author-widths", action="store_true", help="extract simulated FWHM, Fig. 3.9a")
    outputs.add_argument("--profile", action="store_true", help="extract the 0.2 mm/s centreline")
    args = parser.parse_args()
    trace = subprocess.check_output(["mutool", "draw", "-F", "trace", "-o", "-", str(args.pdf), "52"])
    traces = list(ElementTree.fromstring(trace).iter("stroke_path"))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    cols = ("speed_mm_s", "rate_ug_s", "x_downstream_mm", "printed_length_mm", "age_s", "load_ug_mm")
    if args.cooling:
        writer.writerow(("speed_mm_s", "x_downstream_mm", "age_s", "cooling_k"))
        writer.writerows(cooling_measurements(traces))
    elif args.author_widths:
        writer.writerow(("figure", "speed_mm_s", "frequency_hz", "x_downstream_mm", "printed_length_mm",
                         "author_water_fwhm_mm", "width_x_pt", "width_y_pt"))
        for speed, width, x, y in width_markers(traces, author_simulation=True):
            writer.writerow(("3.9a", f"{speed:g}", 1000, 20, 30, f"{width:.4f}", f"{x:.4f}", f"{y:.4f}"))
    elif args.profile:
        writer.writerow((*cols, "centre_excess_kg_kg"))
        for x_mm in (5, 10, 15, 20, 25):
            writer.writerow((.2, 26, x_mm, 30, x_mm*5, 130,
                             f"{centre_moisture(traces, SERIES[.2], x_mm):.4f}"))
    else:
        writer.writerow((*cols, "water_fwhm_mm", "centre_excess_kg_kg", "width_x_pt", "width_y_pt"))
        writer.writerows(measure(traces))
