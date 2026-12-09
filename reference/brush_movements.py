# SPDX-License-Identifier: MPL-2.0
"""Execute named hand movements on a timed brush path, in seconds and millimetres."""
from collections.abc import Mapping
from numbers import Real

import numpy as np


KINDS = ('round', 'fold', 'return', 'hook', 'press_lift')


def _smooth(q):
    return q*q*(3.-2.*q)


def _leg(knots, start, end):
    times = np.r_[start, knots[(knots[:, 0] > start) & (knots[:, 0] < end), 0], end]
    poses = np.column_stack([np.interp(times, knots[:, 0], col) for col in knots[:, 1:].T])
    distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(poses[:, :2], axis=0), axis=1))]
    if np.any(np.diff(distance) == 0.):
        raise ValueError('Mark a moving leg on each side of a gesture; put the dwell in the gesture itself')
    vertex = distance/distance[-1]
    q = np.unique(np.r_[vertex, np.linspace(0., 1., 17)])
    # A geometric vertex and a sampling station can coincide to machine precision.
    q = np.r_[q[:-1][np.diff(q) > 1.e-12], 1.]
    q[0] = 0.
    samples = np.column_stack([np.interp(q, vertex, col) for col in poses.T])
    return q, samples, distance[-1]


def _window(knots, kind, start, at, end):
    u, inward, left_mm = _leg(knots, start, at)
    v, outward, right_mm = _leg(knots, at, end)
    if np.any(inward[1:, 2] <= 0.) or np.any(outward[:-1, 2] <= 0.):
        raise ValueError('A brush movement cannot cross a pen lift')
    depth = inward[-1, 2]
    if kind == 'round':
        # Maintain tangential speed on the authored curve, including at its apex.
        mid = start + (end-start)*left_mm/(left_mm+right_mm)
        return np.r_[np.column_stack((start+(mid-start)*u, inward))[:-1],
                     np.column_stack((mid+(end-mid)*v, outward))]
    if kind == 'press_lift':
        # Endpoints specify tip depth and the middle specifies belly depth.
        inward[:, 2] = inward[0, 2] + (depth-inward[0, 2])*_smooth(u)
        outward[:, 2] = depth + (outward[-1, 2]-depth)*_smooth(v)
        return np.r_[np.column_stack((start+(at-start)*u, inward))[:-1],
                     np.column_stack((at+(end-at)*v, outward))]

    # Decelerate into a stationary contact. File timestamps still bound the movement.
    arrive = at-.20*(at-start)
    depart = at+.20*(end-at)
    t_in = start+(arrive-start)*(.5*u+.5*(1.-np.sqrt(1.-u)))
    t_out = depart+(end-depart)*(.5*v+.5*np.sqrt(v))
    apex_xy = inward[-1, :2].copy()
    if kind == 'fold':
        seated = min(15., 1.14*depth)
        outward[:, 2] += (seated-depth)*(1.-_smooth(v))
        np.minimum(outward[:, 2], 15., out=outward[:, 2])
    elif kind == 'hook':
        seated = depth
        # The hook gathers in place then progressively lifts into the scored endpoint.
        outward[:, 2] = seated + (outward[-1, 2]-seated)*_smooth(v)
    else:  # A light re-press and short retrace onto the incoming line.
        inward[:, 2] *= 1.-.50*_smooth(u)
        seated = .76*depth
        outward[:, 2] *= .76+.24*_smooth(v)

    hold = np.array([[depart, *apex_xy, seated]])
    if kind == 'return':
        back = min(.55*depth, .22*left_mm, .22*right_mm)
        # Retain incoming vertices along the retraced section, even on a curved leg.
        q = np.unique(np.r_[1.-back/left_mm, u[u>1.-back/left_mm]])[::-1]
        retrace_xy = np.column_stack([np.interp(q, u, col) for col in inward[:, :2].T])
        retrace_end = depart+.20*(end-depart)
        retrace_time = depart+(retrace_end-depart)*(1.-q)/(back/left_mm)
        retrace = np.column_stack((retrace_time, retrace_xy, np.full(len(q), seated)))
        hold = np.r_[hold, retrace[1:]]
        # Rejoin the outgoing centreline smoothly over its first few tip widths.
        blend = 1.-_smooth(np.minimum(1., v*right_mm/(3.*back)))
        outward[:, :2] += blend[:, None]*(retrace_xy[-1]-apex_xy)
        t_out = retrace_end+(end-retrace_end)*(.5*v+.5*np.sqrt(v))

    return np.r_[np.column_stack((t_in, inward)), hold, np.column_stack((t_out, outward))[1:]]


def apply_movements(knots, movements=()):
    """Transform validated (t,x,y,depth) knots inside disjoint, annotated windows.

    Times address the original path. Each window joins the original endpoint
    poses and keeps its full duration. All distance/pressure ratios and timing
    fractions are authored examples rather than measured motor parameters.
    """
    if not isinstance(movements, (list, tuple)):
        raise ValueError('movements must be a sequence of gesture specifications')
    if not movements:
        return knots
    windows = []
    for spec in movements:
        if not isinstance(spec, Mapping) or set(spec) != {'kind', 'start_s', 'at_s', 'end_s'}:
            raise ValueError('A movement requires kind, start_s, at_s and end_s')
        kind = spec['kind']
        if kind not in KINDS:
            raise ValueError(f'Unknown brush movement {kind!r}')
        times = [spec[key] for key in ('start_s', 'at_s', 'end_s')]
        if not all(isinstance(t, Real) and not isinstance(t, bool) and np.isfinite(t) for t in times):
            raise ValueError('Movement times must be finite numbers')
        start, at, end = times
        if not knots[0, 0] <= start < at < end <= knots[-1, 0]:
            raise ValueError('Expected start_s < at_s < end_s inside the stroke')
        windows.append((start, at, end, kind))

    parts = []
    cursor = -np.inf
    for start, at, end, kind in sorted(windows):
        if start < cursor:
            raise ValueError('Brush movement windows must not overlap')
        parts.append(knots[(knots[:, 0] > cursor) & (knots[:, 0] < start)])
        changed = _window(knots, kind, start, at, end)
        # Pin event times against roundoff before joining to adjacent control knots.
        changed[0, 0], changed[-1, 0] = start, end
        parts.append(changed[1:] if start == cursor else changed)
        cursor = end
    parts.append(knots[knots[:, 0] > cursor])
    return np.concatenate(parts)
