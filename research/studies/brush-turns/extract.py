# SPDX-License-Identifier: MPL-2.0
"""Extract calibrated observations from the publisher PDF of Karimov et al. (2024)."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re
import subprocess

import numpy as np

PDF_SHA256 = "91b6b8005a9a5ff27bd51bf3405db112647369e1c1736c161e60175dc4d8b971"
NUMBER = r"-?\d+(?:\.\d+)?"
DIRECTORY = Path(__file__).resolve().parent


def pdf_object(pdf, number):
    return subprocess.check_output(["mutool", "show", "-b", str(pdf), str(number)])


def write_csv(path, headings, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headings)
        writer.writerows([[f"{value:.6f}" if isinstance(value, float) else value
                           for value in row] for row in rows])


def scan_sections(raster, to_mm, threshold):
    # Use centre-to-centre distances in the unannotated embedded image.
    # The PDF places its top left at (0, 206.448619 - 187.205089).
    dx = 248.001581 / raster.shape[1]
    dy = 187.205089 / raster.shape[0]
    top = 206.448619 - 187.205089

    def edges(profiles):
        bounds = []
        for profile in profiles:
            dark = np.flatnonzero(profile < threshold)
            if dark.size:
                bounds.append((dark[0], dark[-1]))
        bounds = np.asarray(bounds)
        return np.median(bounds.mean(axis=1) + .5), np.median(bounds[:, 1] - bounds[:, 0] + 1)

    # Incoming constant-width segment below the corner. Outgoing segment
    # before its lift taper. Restrict the lookup window to the corresponding arm.
    x_mid, width_in = edges(raster[240:355, :170])
    y_mid, width_out = edges(raster[:130, 520:590].T)
    return (threshold, x_mid * dx, top + y_mid * dy, width_in * dx * to_mm,
            width_out * dy * to_mm, dx * to_mm, dy * to_mm)


def thin_sections(image, threshold):
    # Fig. 13a is the left half of the embedded picture. Register the straight
    # arms before their lift tapers, well clear of the scored part of the corner.
    mask = image[:, :550].mean(axis=2) < threshold

    def bounds(line):
        active = np.flatnonzero(line)
        # Pixel edges are half a pixel beyond the integer centre coordinate.
        return np.array([active[0] - .5, active[-1] + .5])

    incoming = np.array([bounds(row) for row in mask[300:400]])
    outgoing = np.array([bounds(col) for col in mask[:, 310:370].T])
    x0, y0 = np.median(incoming.mean(axis=1)), np.median(outgoing.mean(axis=1))
    width = np.median(incoming[:, 1] - incoming[:, 0])
    rows = []
    for station in (1., 2., 3., 4., 6.):
        x = x0 + station * width
        left = int(x)
        section = (1 - (x - left)) * bounds(mask[:, left]) + (x - left) * bounds(mask[:, left+1])
        top, bottom = (section - y0) / width
        rows.append((threshold, x0, y0, width, station, top, bottom))
    return rows


def extract(pdf, output):
    if sha256(pdf.read_bytes()).hexdigest() != PDF_SHA256:
        raise ValueError("Use the linked publisher PDF v2. Its SHA-256 must match.")
    calibration = pdf_object(pdf, 361).decode("ascii")
    turn = pdf_object(pdf, 413).decode("latin1")
    scan = np.frombuffer(pdf_object(pdf, 787), np.uint8).reshape(622, 824)
    # Fig. 10, middle panel. Each blue disk starts at its top then draws a
    # quarter-circle to its rightmost point, whose y is the centre ordinate.
    blue = calibration.split("0 0.447059 0.741176 rg", 1)[1].split(" RG", 1)[0]
    markers = re.findall(rf"(553\.812) {NUMBER} m (?:\s*{NUMBER}){{5}}\s+({NUMBER}) c", blue)
    # The inner and outer paths of each disk share its centre ordinate.
    ys = list(dict.fromkeys(float(y) for _, y in markers))
    if len(ys) != 2:
        raise ValueError("Expected the two measured markers at z=10 in Figure 10")
    radii = [2 + 12 * (223.938 - y) / (223.938 - 19.039) for y in ys]

    # Fig. 12a. The FIRST stroked path in gold is the centreline connecting
    # experimental markers. Later paths in gold are filled markers/the legend.
    gold = turn.split("0.929412 0.694118 0.12549 RG", 1)[1].split(" S Q", 1)[0]
    points = [(float(x), -float(y)) for x, y in re.findall(rf"({NUMBER})\s+({NUMBER}) [ml]\b", gold)]
    if len(points) != 9:
        raise ValueError("Expected nine measured centreline vertices in Figure 12")
    bar = turn.split("0 0 0 RG 1.56 w", 1)[1]
    left, right = re.search(rf"({NUMBER}) -164\.562 m ({NUMBER}) -164\.562 l", bar).groups()
    to_mm = 10 / (float(right) - float(left))
    x_origin, y_origin = points[0][0], np.mean([p[1] for p in points[-2:]])
    rows = []
    for i, (u, v) in enumerate(points, start=1):
        role = "register-incoming" if i == 1 else "register-outgoing" if i >= 8 else "score"
        rows.append((i, role, u, v, (u - x_origin) * to_mm, (v - y_origin) * to_mm))

    output.mkdir(exist_ok=True, parents=True)
    write_csv(output / "centreline.csv", ("station", "role", "figure_u", "figure_v",
              "right_mm", "below_outgoing_mm"), rows)
    write_csv(output / "radii.csv", ("tcp_z_mm", "figure_v", "radius_mm"),
              [(10, y, r) for y, r in zip(ys, radii)])
    write_csv(output / "scan-registration.csv",
              ("gray_threshold", "incoming_figure_u", "outgoing_figure_v", "incoming_width_mm",
               "outgoing_width_mm", "pixel_width_mm", "pixel_height_mm"),
              [scan_sections(scan, to_mm, level) for level in (160, 190, 220)])
    thin = np.frombuffer(pdf_object(pdf, 818), np.uint8).reshape(592, 1100, 3)
    write_csv(output / "thin-sections.csv",
              ("gray_threshold", "incoming_centre_px", "outgoing_centre_px",
               "incoming_width_px", "station_widths", "upper_edge_widths", "lower_edge_widths"),
              [row for level in (64, 128, 192) for row in thin_sections(thin, level)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    extract(args.pdf, args.output)
