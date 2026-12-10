"""Re-extract a sparse set of experimental symbols in Liu et al., Figs. 7 and 8."""
import argparse
import csv
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

# Page coordinates in PDF points from top left. Each tuple contains the x positions
# for 0 and 1000 s, and the y positions for 0 and 40 mm (height) or 60 mg (mass).
AXES = {
    "height": (71.069, 268.609, 688.985, 562.667, 40),
    "mass": (340.073, 537.609, 223.297, 69.882, 60),
}
WIDTHS = {"#000000": 2, "#0000ff": 5, "#ff0000": 10}
TARGETS = (10, 50, 100, 200, 400, 600, 800, 1000)
NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+)")


def numbers(value):
    return [float(x) for x in NUMBER.findall(value)]


def extract(svg):
    series = {}
    for path in ElementTree.parse(svg).iter():
        shape = path.get("d", "")
        if path.get("stroke-width") != ".654" or not shape.endswith("Z"):
            continue
        width = WIDTHS.get(path.get("stroke"))
        if width is None:
            continue
        *_, x, y = numbers(path.attrib["transform"])
        a = numbers(shape)
        if width == 2:
            # Absolute square vertices transformed by a y-axis reversal.
            if not shape.startswith("M") or "H" not in shape or "V" not in shape:
                continue
            x, y = (a[0] + a[2]) / 2, y - (a[1] + a[3]) / 2
        elif width == 5:
            # The reference position of the triangle is its centroid.
            y -= 2 * a[3] / 3
        else:
            x += a[2]  # A diamond starts at its left vertex.
        quantity = "height" if y > 500 else "mass"
        x0, x1, y0, y1, ymax = AXES[quantity]
        t = (x - x0) * 1000 / (x1 - x0)
        value = (y - y0) * ymax / (y1 - y0)
        series.setdefault((width, quantity), []).append((t, value))
    for width in (2, 5, 10):
        # Legend entries follow the strictly increasing data symbols.
        rows = {}
        for quantity in AXES:
            trace = []
            for item in series[(width, quantity)]:
                if trace and item[0] <= trace[-1][0]:
                    break
                trace.append(item)
            if len(trace) < 55 or abs(trace[0][1]) > 0.05:
                raise ValueError(f"Unexpected {quantity} marker series for {width} mm")
            rows[quantity] = trace
        for target in TARGETS:
            t, height = min(rows["height"], key=lambda item: abs(item[0] - target))
            mass_t, mass = min(rows["mass"], key=lambda item: abs(item[0] - t))
            if abs(t - mass_t) > 0.2 or abs(t - target) > 16:
                raise ValueError(f"Unpaired symbols at {t:.2f} s")
            yield width, round((t + mass_t) / 2), f"{height:.2f}", f"{mass:.2f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(["mutool", "draw", "-o", str(Path(work) / "p%d.svg"),
                        str(args.pdf.resolve()), "7"], check=True)
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(("width_mm", "time_s", "height_mm", "mass_mg"))
        out.writerows(extract(Path(work) / "p7.svg"))


if __name__ == "__main__":
    main()
