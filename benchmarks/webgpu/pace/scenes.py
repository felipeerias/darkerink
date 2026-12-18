# SPDX-License-Identifier: MPL-2.0
"""Fixed 48 × 32 mm marks. Timing, pressure and loads are shared across resolutions."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from reference.brush.contact import footprint_mm
from ..oracle import inputs
from .paper import FORMATION, SIZE_MM, heights, paper_input

HZ = 60
FRAMES = 144
CHECKS = (30, 72, 108, FRAMES)
CASES = {"crossing": "Wet crossing", "ink": "Carbon gesture", "wash": "Meeting washes", "mizu": "水 · Water"}
PREWET = dict(kind="prewet", time_s=0., rect_mm=[10.1, 12.3, 38.6, 18.1], water_ug_mm2=10.)


def stroke(first, last, paint, water, solid, anchors):
    # A C2 handle path with monotone interpolation of pressure between the
    # authored extrema. Integrate the swept area once to set the finite load.
    knots = np.asarray(anchors)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(knots[:, :2], axis=0), axis=1))]
    phase = np.linspace(0., 1., last-first+1)
    stations = arc[-1]*(.52*phase + .48*phase**2*(3.-2.*phase))
    xy = CubicSpline(arc, knots[:, :2], bc_type="natural")(stations)
    depth = PchipInterpolator(arc, knots[:, 2])(stations)
    depth[0] = depth[-1] = 0.
    widths = np.array([footprint_mm(d)[0] for d in depth])
    widths = (widths[1:]+widths[:-1])/2
    distances = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    swept = widths @ (distances + 1/HZ)
    transfer = .22*swept
    area = (widths @ distances)/-np.expm1(-swept/(6*transfer))
    points = np.column_stack([np.arange(first, last+1)/HZ, xy, depth])
    return dict(kind="stroke", points=points.tolist(), turning_contact=True,
                water_ug=float(area*water), pigment_ug={paint: float(area*solid)},
                transfer_length_mm=float(transfer))


def scene(name, width, stock="flat", prewet=None):
    if type(width) is not int or width < 48 or width % 3:
        raise ValueError("Width must be a multiple of three of at least 48 pixels")
    blue, rose, ink = "ultramarine", "permanent_carmin", "carbon"
    if name == "crossing":
        actions = [
            stroke(0, 56, blue, 13, .073, [(6,19,0), (10,17,3.3), (21,14,3.9), (34,14,2.4), (44,17,0)]),
            stroke(60, 112, rose, 11, .082, [(31,4,0), (29,8,2.5), (26,16,3.2), (21,23,1.9), (14,28,0)]),
        ]
    elif name == "ink":
        actions = [
            stroke(0, 86, ink, 7, 1.45, [(8,10,0), (13,7,1.2), (25,5,2.2), (34,8,3.5),
                                         (36,14,3.1), (31,21,2), (21,25,1.2), (13,23,.55), (16,19,0)]),
            stroke(90, 120, ink, 5, .17, [(17,15,0), (21,14,1.9), (30,16,1.15), (42,24,0)]),
        ]
    elif name == "mizu":
        # Authored in writing order. The left arm folds in a single contact.
        # The inward slash and the long outward sweep are separate strokes.
        load = 6*.145/.855
        actions = [
            stroke(0, 30, ink, 6, load, [(23.3,3.8,0), (24,4.8,2.2), (24.15,6.4,1.9), (24,11,1.68), (24,20,1.9), (24.05,26,2.1),
                                         (23.9,27.6,2.35), (23.5,28,2.0), (21.6,26.7,.95), (18.6,24.6,0)]),
            stroke(38, 71, ink, 6, load, [(11.6,12.3,0), (13.1,13,1.7), (18.2,12,1.32), (20.2,11.9,1.9),
                                          (20,13.2,1.78), (16.6,19.2,1.6), (12.2,23.8,.78), (9.7,25.3,0)]),
            stroke(80, 101, ink, 6, load, [(34.4,7.1,0), (34.2,8.55,2.1), (31.2,11.65,1.7),
                                           (28.2,13.85,1.1), (24.8,15.7,0)]),
            stroke(108, 138, ink, 6, load, [(23.85,9,0), (25.2,12.25,1.05), (29,17.95,1.6),
                                            (33.3,21.7,2.55), (36.6,23.35,1.6), (39.5,24.05,0)]),
        ]
    elif name == "wash":
        blue, rose = "prussian_blue", "yellow_ochre"
        actions = [
            stroke(0, 88, blue, 16, .097, [(5,18,0), (10,20,4.2), (21,19,5), (31,12,4.8), (43,10,0)]),
            stroke(0, 94, rose, 13, .072, [(38,6,0), (38,12,4.7), (28,18,4), (16,16,4.1), (5,8,0)]),
            stroke(82, 124, blue, 7, .25, [(8,22,0), (16,25,1.35), (28,24,2), (42,16,0)]),
        ]
    else:
        raise ValueError(name)
    paints = {blue: dict(capture_per_s=.045, release_per_s=.065, passage=.24),
              rose: dict(capture_per_s=.028, release_per_s=.20, passage=.38),
              ink: dict(capture_per_s=.08, release_per_s=0., passage=.35)}
    paper = dict(capacity_ug_mm2=65, surface_diffusivity_mm2_s=1.1, pore_diffusivity_mm2_s=.08,
                 infiltration_per_s=.07, evaporation_ug_mm2_s=.95, crossgrain_ratio=.65)
    material = {}
    if stock == "coldpress":
        material = dict(formation=FORMATION.copy(), relief=dict(elevation_um=heights(width).tolist()))
    elif stock != "flat":
        raise ValueError(f"Unknown paper {stock}")
    chosen = {k: v for k, v in paints.items() if any(k in a["pigment_ug"] for a in actions)}
    if prewet is not None:
        if prewet not in ("pore", "surface"):
            raise ValueError("Choose a surface or pore prewet")
        actions.insert(0, dict(PREWET, layer=prewet))
    return dict(version=1, title=CASES[name], size_mm=list(SIZE_MM), spacing_mm=48/width, **material,
                # Avoid splitting a tick into a full step and a roundoff-sized remainder.
                step_s=1/HZ+1e-12, brush_step_s=1/HZ+1e-12, paper=paper, actions=actions,
                paints=chosen,
                observations_s=[i/HZ for i in range(1, FRAMES+1)])


def workload(name, width, stock="flat", prewet=None):
    s = scene(name, width, stock, prewet)
    bundle = inputs(s)
    bundle["spec"]["coats"] = 4
    if stock == "coldpress":
        bundle["spec"]["surface"] = paper_input(width)
    return bundle
