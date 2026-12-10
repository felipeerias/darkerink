# SPDX-License-Identifier: MPL-2.0
"""Switchwater, a two-layer brush score on an 80 × 45 mm sheet."""
import numpy as np

from examples.shared.strokes import Stroke
from reference.brush.contact import footprint_mm


DEPTH_MM = 2.6


def _mark(label, vertices, bend_mm, seconds, water_depth, paint):
    """Round each turn locally. Water and pigment loads refer to swept area."""
    vertices = np.asarray(vertices, dtype=float)
    lengths = np.linalg.norm(np.diff(vertices, axis=0), axis=1)
    path = [vertices[0]]
    for i in range(1, len(vertices)-1):
        corner = vertices[i]
        radius = min(bend_mm, .46*min(lengths[i-1], lengths[i]))
        entry = corner + (vertices[i-1]-corner)*(radius/lengths[i-1])
        exit_point = corner + (vertices[i+1]-corner)*(radius/lengths[i])
        for t in np.linspace(0., 1., max(4, int(np.ceil(radius*3)))):
            path.append((1-t)**2*entry + 2*(1-t)*t*corner + t*t*exit_point)
    path.append(vertices[-1])
    path = np.array(path)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    t = np.linspace(0., 1., max(8, int(np.ceil(arc[-1]*3))))
    travel = arc[-1]*(.5*t + .5*t*t*(3.-2.*t))
    xy = np.column_stack([np.interp(travel, arc, p) for p in path.T])
    width, _, drag = footprint_mm(DEPTH_MM)
    # Lift while still travelling. Scale the release to the tuft length, and
    # reserve a full-pressure body even for the short accent strokes.
    lift_mm = min(1.35*drag, .35*arc[-1])
    remaining = np.clip((arc[-1]-travel)/lift_mm, 0., 1.)
    depth = DEPTH_MM*remaining**2*(3.-2.*remaining)
    points = tuple((s, x, y, d) for s, (x,y), d in zip(t*seconds, xy, depth))

    # Use the full-pressure sweep to size each initial brushful. The lift
    # transfers less liquid near the tip and leaves the balance in the brush.
    transfer = .58*arc[-1]
    fraction = -np.expm1(-(arc[-1]+seconds)*width/(6.*transfer))
    load_area = width*arc[-1]/fraction
    return Stroke(label, points, water_depth*load_area,
                  {name: mass*load_area for name, mass in paint.items()}, transfer)


def layers():
    """Successive strokes within each group share their still-mobile colour."""
    wash = [
        _mark('Incoming tide', [(7,31),(14,27),(25,27.6),(33,25),(40,17.5),
              (46,13.5),(56,14.1),(66,12),(72,9.2)], 6., 2.2, 22.,
              {'prussian_blue':.034, 'phthalo_green':.026}),
        _mark('Blue channel', [(10,33),(19,31),(27,27.7),(35,25.2),(42,22.5),
              (51,22.4),(61,19.4),(69,15.5)], 5., 1.9, 24.,
              {'prussian_blue':.086}),
        _mark('Pale return', [(66,10.3),(59,11.8),(51,9.7),(44,11.5),
              (38,16.4),(31,21.9),(23,22.2),(16.5,24.0)], 5., 1.7, 20.,
              {'phthalo_green':.034, 'prussian_blue':.014, 'yellow_ochre':.005}),
        _mark('Gold crossing', [(19,8.7),(26,10.4),(32,15.5),(40,24.3),
              (47.3,27.4),(58.7,27.9),(68,23.0)], 5.1, 1.8, 22.,
              {'yellow_ochre':.088, 'cadmium_red':.009}),
        _mark('Drawn sand', [(58.5,27.2),(49,25.1),(43,23.5),(37,18.3),
              (31,13.7),(28.8,10.4)], 3.4, 1.3, 16.,
              {'yellow_ochre':.052}),
        _mark('Rose shoal', [(25,36.0),(32,33.8),(39,32.7),(45,28.5),
              (51,26.2),(59,27.1),(65,30.5)], 4.9, 1.6, 17.,
              {'permanent_carmin':.034, 'yellow_ochre':.018}),
        _mark('Green eddy', [(18,31.5),(24.5,32.8),(31.7,31.2),(39.8,26.5),
              (46,23.7),(53,23.0),(59.5,24.5)], 4.6, 1.5, 20.,
              {'phthalo_green':.043, 'prussian_blue':.014}),
    ]
    marks = [
        _mark('Turning current', [(15,32),(21,27.5),(26.5,19.5),(28,25.5),(37,12.8),
              (39,23.0),(48.6,10.6),(51.5,14.3),(55.7,11.9)], .75, 2.6, 12.,
              {'prussian_blue':.39, 'phthalo_green':.059}),
        _mark('Outer bank', [(29.1,35.6),(36.5,30.4),(35.9,33.2),
              (42.3,27.3),(46.5,23.6)], 1., 1.1, 11.,
              {'phthalo_green':.14, 'prussian_blue':.105}),
        _mark('Vermilion switch', [(38.4,12.4),(44.5,16.7),(50.3,22.5),
              (53.1,14.8),(59.2,27.3),(62.8,20.4),(69.5,25.8)], .7, 1.9, 12.,
              {'cadmium_red':.39, 'permanent_carmin':.052, 'yellow_ochre':.035}),
        _mark('Slate break', [(54.4,13.3),(58.0,10.7),(57.5,13.0),
              (63.4,8.9),(66.2,9.2)], .56, .8, 9.,
              {'prussian_blue':.13, 'permanent_carmin':.12}),
        _mark('Silt tongue', [(13.5,25.5),(18.3,22.3),(23.1,21.6)],
              2.6, .65, 12., {'yellow_ochre':.18, 'cadmium_red':.036}),
        _mark('Warm confluence', [(34.0,21.2),(38.1,19.8),(36.8,22.4),
              (42.2,19.8)], .55, .70, 10., {'cadmium_red':.23, 'yellow_ochre':.16}),
        _mark('Spindrift', [(63.6,26.2),(66.6,24.7),(70.6,23.5)],
              1.6, .55, 10., {'phthalo_green':.087, 'prussian_blue':.063}),
        _mark('Distant buoy', [(69,12.2),(72.1,10.5)],
              .5, .35, 9., {'cadmium_red':.23, 'yellow_ochre':.05}),
    ]
    return wash, marks
