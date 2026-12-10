# SPDX-License-Identifier: MPL-2.0
"""Construct timed brush strokes and calculate finite loads from swept areas."""
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from reference.brush.contact import footprint_mm


@dataclass(frozen=True)
class Stroke:
    label: str
    points: tuple
    water_ug: float
    pigment_ug: dict
    transfer_length_mm: float
    full_water_ug: float | None = None
    movements: tuple = ()
    turning_contact: bool = False


def stroke(label, anchors, seconds, water, paint, transfer, fish=None, full=None):
    """Smooth the drawn handle curve, interpolate pressure and ease the hand into each end."""
    anchors = np.asarray(anchors, dtype=float)
    lengths = np.linalg.norm(np.diff(anchors[:,:2],axis=0),axis=1)
    arc = np.r_[0.,np.cumsum(lengths)]
    t = np.linspace(0, 1, max(8, int(np.ceil(arc[-1]*1.9))))
    position = arc[-1]*(.46*t+.54*t*t*(3.-2.*t))
    coords = CubicSpline(arc, anchors[:,:2],bc_type='natural')(position)
    x,y = coords.T if fish is None else fish.place(*coords.T)
    depth = np.maximum(0.,PchipInterpolator(arc,anchors[:,2])(position))
    depth[0] = depth[-1] = 0.
    points = tuple(map(tuple,np.column_stack((t*seconds,x,y,depth))))
    return Stroke(label,points,water,paint,transfer,full)


def mark(name, seconds, water, paint, *knots):
    """Load the brush by swept area so thin lines carry a proportionate dose."""
    gesture = stroke(name, knots, seconds, 1., {}, 1.)
    path = np.asarray(gesture.points)
    widths = np.array([footprint_mm(d)[0] for d in path[:, 3]])
    distances = np.linalg.norm(np.diff(path[:, 1:3], axis=0), axis=1)
    widths = .5 * (widths[:-1] + widths[1:])
    area = np.dot(widths, distances)
    # The brush also transfers at its 1 mm/s dwell speed.
    sweep = np.dot(widths, distances + np.diff(path[:, 0]))
    transfer = max(1., .32 * sweep)
    load = area / -np.expm1(-sweep / (6. * transfer))
    return replace(gesture, water_ug=water*load, pigment_ug={n: m*load for n, m in paint.items()},
                   transfer_length_mm=transfer)
