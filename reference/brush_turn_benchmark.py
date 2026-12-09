# SPDX-License-Identifier: MPL-2.0
"""Replay the Karimov 90-degree canvas turn against a published manual centreline."""
import argparse
import csv
from pathlib import Path

import numpy as np

from .paint_brush import BrushStroke, _contacts, footprint_mm


DATA = Path(__file__).resolve().parents[1] / "studies/reference/brush-turns"
DEPTH = 10.
SPEED = 25.
INCOMING_LENGTH = 45.
OUTGOING_LENGTH = 80.


def read_rows(name):
    with (DATA / name).open() as stream:
        return list(csv.DictReader(stream))


def native_reach():
    _, offset, drag = footprint_mm(DEPTH)
    return offset + .4 * drag


def centre_trajectory(turning, spacing_mm, radius_mm=None):
    """Use the production contact integrator and recover each taut patch's area centroid.

    Matching the Malevich lag uniformly scales all in-plane lengths of the
    composite footprint. Solve in the native length unit then map back to mm.
    The fixed input and requested physical substep size stay identical in each run.
    """
    scale = 1. if radius_mm is None else radius_mm / native_reach()
    if spacing_mm <= 0 or scale <= 0:
        raise ValueError("Spacing and radius must be positive")
    turn_time = INCOMING_LENGTH / SPEED
    points = np.array([[0., 0., INCOMING_LENGTH / scale, DEPTH],
                       [turn_time, 0., 0., DEPTH],
                       [turn_time + OUTGOING_LENGTH / SPEED, OUTGOING_LENGTH / scale, 0., DEPTH]])
    centres = []
    for patch in _contacts(points, spacing_mm / scale, 100. / scale, 0., turning):
        if patch.start < turn_time:
            continue
        # A fully pulled tuft stays stretched through a perpendicular turn.
        # The centroid of the taut contact is 2/5 of its length from the root.
        if patch.extension < 1. - 1e-10:
            raise ValueError("This measurement assumes a taut footprint")
        centres.append(scale * (patch.root + .4 * patch.drag * patch.tail))
    return np.array(centres)


def at_stations(curve, stations):
    """Read the outgoing branch. The flat-root model first curls behind the incoming axis."""
    branch = curve[np.argmin(curve[:, 0]):]
    if (np.any(np.diff(branch[:, 0]) <= 0.) or stations.min() < branch[0, 0]
            or stations.max() > branch[-1, 0]):
        raise ValueError("Stations must lie on the single-valued outgoing branch")
    return np.interp(stations, branch[:, 0], branch[:, 1])


def analytic_trajectory(radius):
    """Constant-radius towing solution, Karimov et al. Eqs. 5–7, up then right."""
    s = np.linspace(0., OUTGOING_LENGTH, 16001)
    alpha = 2 * np.arctan(np.exp(-s / radius))
    return np.column_stack((s - radius * np.cos(alpha), radius * np.sin(alpha)))


def observations():
    rows = read_rows("centreline.csv")
    scored = [row for row in rows if row["role"] == "score"]
    x = np.array([float(row["right_mm"]) for row in scored])
    y = np.array([float(row["below_outgoing_mm"]) for row in scored])
    return x, y


def errors(prediction, observation):
    delta = prediction - observation
    return np.array([delta.mean(), np.sqrt(np.mean(delta**2)), np.max(np.abs(delta))])


def thin_deposit_edges(turning, cells_per_width, stations):
    """Fresh deposited support at Fig. 13a sections, in units of incoming width."""
    depth = 3.
    width = footprint_mm(depth)[0]
    spacing = width / cells_per_width
    origin = 3. * width
    points = [[0., origin, origin + 12*width, depth], [1., origin, origin, depth],
              [2., origin + 13*width, origin, depth]]
    shape = (18 * cells_per_width, 18 * cells_per_width)
    brush = BrushStroke(shape, spacing, points, water_ug=100., pigment_ug=[1.],
                        turning_contact=turning)
    water, _ = brush.advance_to(2.)
    edges = []
    for station in stations:
        # The section lands on a boundary. The adjacent centres bracket it.
        col = int(round((3. + station) * cells_per_width))
        sections = []
        for j in (col-1, col):
            covered = np.flatnonzero(water[:, j] > 0.)
            sections.append([covered[0], covered[-1] + 1])
        edges.append(np.mean(sections, axis=0) / cells_per_width - 3.)
    return np.array(edges)


def thin_report(details):
    rows = read_rows("thin-sections.csv")

    def observed(threshold):
        return np.array([[float(r["upper_edge_widths"]), float(r["lower_edge_widths"])]
                         for r in rows if int(r["gray_threshold"]) == threshold])

    stations = [float(r["station_widths"]) for r in rows if r["gray_threshold"] == "128"]
    target = observed(128)
    print("Fig 13a: fresh deposit vs experimental silhouette. Errors in incoming stroke widths.")
    print("Contact    Cells/width    Both edges RMS    Midline RMS")
    for turning, mode in ((False, "flat root"), (True, "centroid")):
        for resolution in (8, 16, 32):
            edges = thin_deposit_edges(turning, resolution, stations)
            rms = errors(edges, target)[1]
            mid_rms = errors(edges.mean(axis=1), target.mean(axis=1))[1]
            print(f"{mode:12} {resolution:9} {rms:17.3f} {mid_rms:14.3f}")
        if details:
            for station, physical, predicted in zip(stations, target, edges):
                print(f"  Station {station:.0f} widths: edges {physical.round(3)}; predicted {predicted.round(3)}")
            for threshold in (64, 192):
                print(f"  Threshold {threshold}: both edges RMS {errors(edges, observed(threshold))[1]:.3f}")


def report(details=False):
    x, y = observations()
    radius = np.mean([float(row["radius_mm"]) for row in read_rows("radii.csv")])
    print("Fig 12a: six scored stations, mm. Error = predicted minus traced distance below outgoing arm.")
    print("Brush          Contact          Mesh      Bias      RMS      Max       Min x")
    for label, r in (("composite", None), ("Malevich lag", radius)):
        for turning, mode in ((False, "flat root"), (True, "centroid")):
            for spacing in (1., .25, .0625):
                curve = centre_trajectory(turning, spacing, r)
                bias, rms, maximum = errors(at_stations(curve, x), y)
                print(f"{label:14} {mode:12} {spacing:7.4f} {bias:9.3f} {rms:8.3f} "
                      f"{maximum:8.3f} {curve[:, 0].min():11.3f}")
    exact = at_stations(analytic_trajectory(radius), x)
    print(f"Analytic towing at r={radius:.3f} mm: RMS {errors(exact, y)[1]:.3f} mm")
    if details:
        print("x, observed y, flat-root y, centroid y, analytic y (all mm; measured-radius replay)")
        curves = [centre_trajectory(turning, .0625, radius) for turning in (False, True)]
        for row in zip(x, y, *(at_stations(curve, x) for curve in curves), exact):
            print(" ".join(f"{value:8.3f}" for value in row))
        print("Sensitivity (RMS, flat root / centroid, mm)")
        registration = read_rows("centreline.csv")
        # Recover the extracted scale from two registered positions.
        last, first = registration[-1], registration[0]
        to_mm = float(last["right_mm"]) / (float(last["figure_u"]) - float(first["figure_u"]))
        for row in read_rows("scan-registration.csv"):
            # Reuse the same six markers with alternate line origins from the scan.
            dx = (float(registration[0]["figure_u"]) - float(row["incoming_figure_u"])) * to_mm
            dy = (float(registration[-1]["figure_v"]) - float(row["outgoing_figure_v"])) * to_mm
            values = [errors(at_stations(curve, x + dx), y + dy)[1] for curve in curves]
            print(f"Scan threshold {row['gray_threshold']}: {values[0]:.3f} / {values[1]:.3f}")
        # Figure 10 canvas fit RMSE is 0.58 mm. This perturbation is a scale test.
        for r in (radius - .58, radius + .58):
            values = [errors(at_stations(centre_trajectory(turning, .0625, r), x), y)[1]
                      for turning in (False, True)]
            print(f"Lag {r:.3f} mm: {values[0]:.3f} / {values[1]:.3f}")
        # Two scale-bar endpoints each displaced by 1/2 scan pixel in opposite directions.
        pixel = float(read_rows("scan-registration.csv")[1]["pixel_width_mm"])
        for factor in (10 / (10 + pixel), 10 / (10 - pixel)):
            values = [errors(at_stations(curve, x * factor), y * factor)[1] for curve in curves]
            print(f"Figure scale x{factor:.4f}: {values[0]:.3f} / {values[1]:.3f}")
    thin_report(details)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true")
    report(parser.parse_args().details)
