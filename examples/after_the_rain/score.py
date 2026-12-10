# SPDX-License-Identifier: MPL-2.0
"""Hand-drawn margins, brush paths and colour loads for After the Rain."""
from dataclasses import dataclass, replace

import numpy as np

from examples.shared.strokes import mark


SIZE = (80, 60)
ROSE, RED, YELLOW = 'permanent_carmin', 'cadmium_red', 'cadmium_yellow'
BLUE, GREEN, EARTH = 'prussian_blue', 'phthalo_green', 'yellow_ochre'
GOLD = 'lemon_yellow'


@dataclass(frozen=True)
class Petal:
    name: str
    base: tuple
    rim: tuple
    bend: tuple
    rose: float
    red: float
    shadow: float
    phase: float
    rolled_edge: float = 0.
    pale_facet: bool = False


# Outer margins run across the face of each petal. Coordinates, including
# small doubles back at curled edges, are hand drawn on the 80 x 60 mm sheet.
PETALS = (
    Petal('Far petal, in rose', (42, 29),
          ((33,24),(27,19.5),(25.4,15),(25.1,12.2),(27,11.8),(26.7,10.4),
           (29,10.2),(30.2,8.1),(32,8.3),(34,6.4),(36.5,7.0),(39,6.8),
           (41,8.3),(43,10),(44.1,13),(43.7,18),(43.1,22)),
          (-4.2, .1), .131, .014, .18, .65, .15),
    Petal('Upper sunlit petal', (41.9,29.6),
          ((39.7,20.8),(40.5,16.4),(42.7,11.5),(45.0,8.8),(47.6,7.5),(48.7,7.8),
           (51,6.8),(52.8,7.4),(54.5,7.1),(55.8,8.5),(58.5,9.1),(59.1,11.4),
           (60.4,12.8),(59.2,15.2),(57.6,18.7),(54.2,21.6),(52,23.6)),
          (1.7,-3.6), .015, .044, .115, 2.84, .35, True),
    Petal('Wing petal', (43.2,29.1),
          ((50.8,24),(56.3,20.5),(60.1,18.4),(62.8,18.8),(64.4,18.5),
           (66.1,20.3),(68,22),(67.4,23.8),(68.3,25.7),(66.6,27.9),
           (66.7,30.8),(65,32.5),(64.9,34.2),(62.2,35.6),(58.7,35.6),
           (55.6,34.9),(50.4,32.7)),
          (3.6, -.90), .125, .067, .165, 4.19, .12),
    Petal('Petal turning towards the light', (42.8,29.4),
          ((51.8,31.7),(56.6,33.3),(60.5,36.4),(61.3,38.9),(60.4,40.7),
           (60.5,42.3),(58.7,43.7),(57.5,43.6),(56.6,45.3),(54.4,45.5),
           (52.7,47),(49.3,46.4),(47.5,47.6),(44.7,46),(43.9,43.9),
           (41.8,41.9),(41.4,38.2),(41.8,35.4)),
          (2.8,2.5), .031, .044, .16, 1.94, .47, True),
    Petal('Near petal, rolled hem', (42.5,29.0),
          ((43.5,35),(42.2,40.4),(40.1,43.2),(37.3,44.8),(36.5,46.3),
           (34.2,45.9),(32.4,47.0),(30.6,45.4),(28.3,45.1),(27.0,43.4),
           (24.5,43.0),(23.7,40.9),(21.2,40.1),(21.0,37.6),(19.1,36.2),
           (19.7,33.4),(18.6,31.7),(19.8,29.5),(19.5,27.9),(21.1,25.8),
           (22.8,25.6),(24.7,23.3),(27.5,22.2),(29.6,22.9),(34.0,24.7)),
          (-3.2,2.4), .041, .106, .175, 5.21, .78),
)


def leaf(name, base, mid, tip, width, strength, phase):
    """A pointed lamina with an arcing midrib and alternating margin teeth."""
    base, mid, tip = np.array([base, mid, tip], float)
    tangent = tip-base
    normal = np.array([-tangent[1], tangent[0]])/np.linalg.norm(tangent)
    rim = []
    for side, stations in [(1, np.linspace(.16, 1., 16)), (-1, np.linspace(.94, .16, 15))]:
        for i, q in enumerate(stations):
            centre = (1-q)**2*base + 2*q*(1-q)*mid + q*q*tip
            width_here = width * np.sin(np.pi*q)**1.06 * (1-.20*q)
            tooth = 1. if i % 2 else .88
            rim.append(centre + side*normal*width_here*tooth*(1.+side*.12))
    return Petal(name, base, tuple(rim), (.38*normal[0],.38*normal[1]),
                 0., 0., strength, phase)


def branches():
    bark = {EARTH:.066, BLUE:.034, ROSE:.021}
    return [
        mark('Branch rising in from the corner',1.1,8,bark,
             (-2,62,0),(5,57.9,1.45),(13.2,53.1,1.36),(21,48.5,1.12),(24.8,45.0,.96),(27.8,41.8,0)),
        mark('Ochre catching the branch',.65,6,{EARTH:.095},
             (2,59.7,0),(8,56.1,.7),(13.2,53,.59),(17.9,50.4,0)),
        mark('Low twig',.65,6,bark,
             (11.5,54.4,0),(15.2,52.1,.8),(21.3,52.5,.69),(27.6,53.9,.48),(32,56.3,0)),
        mark('Petiole in shade',.50,6,bark,
             (18,49.9,0),(18.8,48.4,.8),(17.3,44.9,.61),(15.2,41.9,0)),
        mark('Far petiole',.58,7,{GREEN:.025, BLUE:.018,EARTH:.043},
             (20.3,48.7,0),(23.3,47.7,.58),(27.8,47.7,.69),(33.4,47.9,.62),(40.8,48.2,.51),(46.3,49.0,0)),
    ]


LEAVES = (
    ('Pale foliage', (3.4,57.0), (.9,53.2), (-4.9,44.1), 3.0, .055, 1.5),
    ('Distant sage', (18,47.9), (14,40), (5.1,27.8), 5.0, .068, 4.8),
    ('A leaf in reflected light', (43.7,46.3), (53,47.6), (68.1,46.1), 4.0, .105, 4.6),
    ('Leaf raised behind the flower', (20.7,49.2), (22.8,42), (15.9,32.2), 4.5, .24, 2.1),
    ('Broad blue-green leaf', (18.9,48.3), (13.2,50.2), (1.7,36.8), 4.6, .45, 2.4),
    ('Downturned olive leaf', (24.3,52.7), (32.1,51.6), (41.4,60.6), 4.7, .32, 4.1),
    ('Dark tucked leaf', (38.3,42.6), (47.4,45.7), (55.6,54.7), 4.45, .33, 1.7),
)


def detail(name, knots, colour, seconds=.42, water=5.):
    return mark(name,seconds,water,colour,*knots)


def petal_accents(form):
    # Broken branches of the large pleats. A little fresh water in the nearer
    # lips shifts the still-mobile colour just before that wash dries.
    wine = {ROSE:.037, BLUE:.003}
    blush = {ROSE:.018, RED:.012}
    if form is PETALS[0]:
        return [
            detail('Far crease',[(32.4,13.4,0),(32.9,15.0,.44),(35.6,19.0,.72),
                   (38.2,21.8,1.05),(41.0,26.0,0)],wine,.52,4.8),
            detail('Fork in the far crease',[(34.0,15.2,0),(34.9,17.3,.43),
                   (36.2,19.5,.55),(37.7,21.2,0)],blush,.34,3.5)]
    if form is PETALS[1]:
        return [
            detail('Light through the high petal',[(46.2,21.7,0),(47.4,18.4,1.15),
                   (49.1,15.8,1.25),(51.3,12.8,.82),(54.2,10.8,0)],{},.66,17.),
            detail('Rose along a thin fold',[(45.3,24.1,0),(47.3,20.5,.64),
                   (50.0,17.8,.57),(53.9,15.9,.35),(56.7,14.4,0)],blush,.48,4.)]
    if form is PETALS[2]:
        return [
            detail('Crimson under the turned lip',[(48.3,28.8,0),(51.2,29.1,1.08),
                   (55.7,30.3,1.14),(60.4,31.1,.63),(63.2,30.8,0)],wine,.64,5.5),
            detail('Small fork on the wing',[(53.1,29.8,0),(56.7,29.5,.45),
                   (59.3,29.8,.41),(61.5,30.4,0)],blush,.42,3.7)]
    if form is PETALS[3]:
        return [
            detail('Water catching the low fold',[(47.4,35.2,0),(49.8,38.0,1.25),
                   (53.4,40.8,1.65),(56.3,41.7,.70),(57.3,41.3,0)],{},.62,16.),
            detail('Low branching crease',[(46.2,32.1,0),(48.0,34.2,.76),(49.9,36.5,.58),
                   (53.1,38.8,.36),(55.4,39.6,0)],blush,.56,4.3)]
    return [
        detail('Carmine feathering in the near wash',[(40.7,29.9,0),(38.2,30.3,.83),
               (35.8,31.3,.86),(32.7,32.4,.57),(28.5,32.4,0)],wine,.67,6.),
        detail('Short fork in the returning lip',[(36.8,30.9,0),(35.0,32.4,.54),
               (33.0,33.4,.41),(30.2,34.1,0)],blush,.36,4.),
        detail('Lifting a broken light',[(22.8,29.2,0),(24.0,31.1,.73),(25.4,32.1,1.27),
               (27.8,32.7,.82),(29.2,32.9,0)],{},.49,13.)]


def stem_axis(t):
    t = np.asarray(t)
    return 43.0+19.7*t+.9*t*(1.-t), 29.2-9.8*t-2.15*t*t


def pollen():
    # Uneven pairs of anthers around the upper third of the tube.
    return [(.66,-1.0,.59),(.69,.9,.63),(.70,-1.4,.57),(.74,-.55,.58),
            (.75,1.5,.72),(.77,-1.35,.68),(.79,.48,.52),(.81,1.13,.70),
            (.82,-1.55,.68),(.84,-.52,.50),(.86,.97,.57),(.875,-1.23,.63),
            (.89,.18,.53),(.915,.78,.60),(.929,-.82,.51)]


def pollen_position(t, offset):
    x,y = stem_axis(t)
    return x+.49*offset,y+.87*offset


STIGMAS = [(62.45,16.5,.55),(62.87,15.35,.57),(64.16,15.18,.64),
           (65.0,16.17,.54),(64.35,17.37,.50)]


def atmosphere():
    sage={GREEN:.0020,BLUE:.0022,EARTH:.0053}
    cool={BLUE:.0027,GREEN:.0014,ROSE:.0007}
    return [
        mark('A breath of green behind the twig',1.05,17,sage,
             (-5,53,0),(-1,50,4.8),(5,46.5,5.4),(11,43,3.9),(20.8,38,.9),(25,35,0)),
        mark('Broken light in the garden',.85,15,cool,
             (-2,31,0),(1.9,32.8,2.7),(5.4,34.9,3.4),(10.4,36.8,3.0),
             (15.1,37.2,1.5),(20.5,35.6,0)),
        mark('Under the lower leaves',1.05,18,{EARTH:.0051,BLUE:.0014},
             (-1,60,0),(6,57.8,4.4),(15,53.8,4.9),(25.5,50.7,3.4),(33,51.4,0)),
        mark('Fading olive beyond the bloom',.95,18,sage,
             (51.3,45.7,0),(57.4,46.6,2.3),(64,45.5,4.3),(70.8,42.7,3.2),(77.4,41,0)),
    ]


def calyx():
    olive={EARTH:.072,GREEN:.058,BLUE:.031}
    return [
        detail('Sepal turning around the cup',[(22.8,46.1,0),(24.9,44.9,1.2),
               (27,43.9,1.35),(29.95,43.5,.8),(32,44.35,0)],olive,.62,6.5),
        detail('A single outturned sepal',[(24.5,45,0),(25,43.6,.84),
               (25.1,42.1,.60),(24.1,40.65,0)],olive,.36,5.)
    ]


def leaf_accents():
    cool={BLUE:.031,GREEN:.013,EARTH:.016}
    return [
        detail('Bent vein in the blue leaf',[(6.4,41.8,0),(9.8,44.2,.49),
               (12.6,46.0,.66),(15.7,47.35,.47),(17.,47.6,0)],cool,.50,4.4),
        detail('Lost edge, blue leaf',[(5.6,43.2,0),(6.5,44.6,.46),(9.7,47.6,.78),
               (12.1,48.3,.50),(14.8,48.7,0)],cool,.44,4.1),
        detail('Leaf turning away',[(27.8,53.35,0),(30.2,54.2,.62),
               (32.4,55.0,.52),(36.7,57.2,0)],{EARTH:.08,BLUE:.018},.48,5.),
        detail('A fork in the vein',[(30,54.1,0),(31.6,54.0,.39),
               (33.8,54.2,.36),(36,55.1,0)],{EARTH:.049,BLUE:.020},.36,4.2),
    ]


def column():
    branches = []
    for i,(t, offset, size) in enumerate(pollen()):
        x,y=stem_axis(t-.028)
        cx,cy=pollen_position(t,offset)
        branches.append(detail('Amber filament',
            [(x,y,0),((x+cx)/2,(y+cy)/2,.38),(cx,cy,0)],
            {EARTH:.11,RED:.014},.15,3.))
    for x,y,r in STIGMAS:
        branches.append(detail('A carmine style branch',
            [(61.2,18.3,0),(62.05,17.78,.51),((62.05+x)*.5,(17.78+y)*.5,.39),(x,y,0)],
            {ROSE:.16,RED:.045},.18,4.))
    return [detail('Staminal column, warm side',
                [(42.5,29.35,0),(43.5,29.16,1.18),(46.8,27.50,1.06),
                 (51.3,25.2,.87),(55.1,22.9,.77),(59.7,19.6,.66),(62.7,17.22,0)],
                {RED:.090,ROSE:.065,EARTH:.009},.95,8.),
            detail('Copper thread under the column',
                [(42.9,29.8,0),(44.9,29.01,.5),(48.4,27.3,.45),
                 (52.4,25.1,.42),(56.7,22.4,.34),(59.5,20.2,0)],
                {ROSE:.13,EARTH:.045},.62,4.), *branches]


def tips():
    marks=[]
    for i,(t,offset,size) in enumerate(pollen()):
        x,y=pollen_position(t,offset)
        colour = {YELLOW:.23,EARTH:.033} if i%3 else {GOLD:.24,YELLOW:.15}
        slant = -.28 if i%3==0 else .21
        dab=detail('Pollen-bearing anther',
            [(x-.29,y+slant,0),(x-.10,y+.45*slant,.90*size),
             (x+.14,y-.45*slant,size),(x+.29,y-slant,0)],colour,.16,4.2)
        marks.append(replace(dab,turning_contact=True))
    for i,(x,y,size) in enumerate(STIGMAS):
        dab=detail('Rounded stigma',
            [(x-.27,y+.09,0),(x-.10,y+.04,size*1.52),(x+.14,y-.04,size*1.47),(x+.28,y-.08,0)],
            {ROSE:.24, RED:.14 if i%2 else .19},.19,4.5)
        marks.append(replace(dab,turning_contact=True))
    return marks
