# SPDX-License-Identifier: MPL-2.0
"""Extract the five captioned FSS width pairs in Venditti et al., Fig. 4f."""
import argparse
import csv
from math import log10
import subprocess
import sys
from xml.etree import ElementTree


def observations(pdf):
    trace = subprocess.check_output(["mutool", "draw", "-F", "trace", "-o", "-", pdf, "6"])
    root = ElementTree.fromstring(trace)
    wet = []
    dye = []
    for path in root.iter("fill_path"):
        color = path.get("color")
        if (color, len(path)) not in (("0 0 0", 16), ("0 1 0", 5)):
            continue
        a, b, c, d, tx, ty = map(float, path.attrib["transform"].split())
        points = [(float(node.attrib["x"]), float(node.attrib["y"])) for node in path
                  if "x" in node.attrib]
        xs = [a*x + c*y + tx for x, y in points]
        ys = [b*x + d*y + ty for x, y in points]
        center = ((min(xs) + max(xs))/2, (min(ys) + max(ys))/2)
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)
        # The open black diamonds have hollow contours. The smaller black
        # squares belong to Rhodamine B. Green filled diamonds denote FSS.
        if color == "0 0 0" and 5.7 < width < 6.0 and 7.2 < height < 7.4:
            wet.append(center)
        elif color == "0 1 0" and 4.1 < width < 4.3 and 4.3 < height < 4.6:
            dye.append(center)

    def at_x(markers, target_x):
        matches = [(x, y) for x, y in markers if abs(x - target_x) < 0.1]
        if len(matches) != 1:
            raise ValueError(f"Expected one FSS symbol at PDF x={target_x:.2f}, found {matches}")
        return matches[0]

    for speed in (0.1, 0.2, 0.5, 1, 2):
        # Major x ticks at 0.1 and 1 mm/s. Major y ticks at 0.1 and 10 mm.
        target_x = 106.60 + 93.64 * log10(speed / 0.1)
        wet_x, wet_y = at_x(wet, target_x)
        dye_x, dye_y = at_x(dye, target_x)
        wet_mm, dye_mm = (10**(-1 + 2 * (396.391 - y) / (396.391 - 299.780))
                          for y in (wet_y, dye_y))
        yield [speed, *(f"{v:.3f}" for v in (wet_x, wet_y, dye_x, dye_y, wet_mm, dye_mm))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="Institutional copy of the published paper")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["speed_mm_s", "wet_x_pt", "wet_y_pt", "dye_x_pt", "dye_y_pt",
                     "wet_width_mm", "dye_width_mm"])
    writer.writerows(observations(parser.parse_args().pdf))
