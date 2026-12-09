# SPDX-License-Identifier: MPL-2.0
"""The Last Pool. Brush handle coordinates and contact depths are in millimetres."""
from dataclasses import replace

import numpy as np

from .koi_strokes import stroke
from .paint_brush import footprint_mm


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


blue = 'prussian_blue'
ochre = 'yellow_ochre'
rose = 'permanent_carmin'
black = 'ivory_black'
ultra = 'ultramarine'


def atmosphere():
    return [
        mark('Northern sky', 1.9, 24, {blue:.039, ultra:.020},
             (-13,1,0),(-4,1,7),(19,2.1,8.8),(42,1.8,7.8),(66,1,8.7),(85,.1,8),(96,0,0)),
        mark('Blue into pearl', 1.85, 24, {blue:.025, ultra:.009, rose:.0016},
             (94,6,0),(86,6,6),(63,6.4,6.2),(44,7,6.8),(31,6.7,7.2),(14,8.2,7.4),(-5,7.3,7),(-15,7,0)),
        mark('Apricot light', 1.75, 23, {ochre:.009, rose:.0035},
             (-14,14,0),(-4,13.5,7.4),(18,14,8.3),(43,14,7.6),(65,13.5,8.8),(88,14.5,9),(98,15,0)),
        mark('Light near the horizon', 1.55, 16, {ochre:.013, rose:.005},
             (95,18,0),(85,17.8,5),(63,17,4.7),(44,17.7,4.8),(18,18.3,4.6),(-3,18.6,5),(-12,18.2,0)),
        mark('Cloud breaking over the inlet', 1.25, 19, {ultra:.029, rose:.008, black:.004},
             (-8,7.4,0),(-2,7.6,1.1),(6,8.5,2.4),(15,8.2,3),(19.4,8.8,2.7),
             (24,8.6,2.05),(29,9.5,1.3),(35,9.6,.7),(41,9.35,0)),
        mark('Cloud wisp', .8, 14, {rose:.004, ultra:.014},
             (49,7.1,0),(54,6.6,.8),(60,6.7,1.4),(66,5.9,.9),(70.3,5.8,0)),
        mark('Lee side of the cloud bank', 1.15, 16, {rose:.009, ultra:.017, black:.004},
             (-7,9.5,0),(-1,9.8,1.9),(5,9.2,2.7),(11,8.7,1.5),(16,9.8,2.0),
             (21,9,1.4),(26,10.2,.9),(31,10.8,.8),(37,10.6,0)),
        mark('Pink light caught below cloud', .95, 13, {ochre:.009, rose:.008},
             (-6,11.6,0),(2,11.4,1.1),(8,10.8,1.5),(15,11.2,1.1),(21,10.9,.62),(24,11.2,0)),
        mark('High streak', .85, 12, {rose:.005, ultra:.014},
             (55,2.15,0),(61,2.6,.62),(67,2.0,1.1),(70,2.2,1.3),(74,1.6,.93),(83,1.3,0)),
        mark('Vapour picking up the last light', 1.0, 12, {rose:.004, ochre:.004, ultra:.005},
             (54,12.6,0),(58,12.4,.75),(62,11.8,1.05),(68,11.9,.85),(75,10.8,.8),(84,10.1,0)),
        mark('Sky in the channel', 1.8, 19, {blue:.028, ultra:.007},
             (-14,32,0),(-5,32,10),(15,30.3,10),(35,30,9.3),(56,29.4,8.8),(83,28,8.4),(97,28,0)),
        mark('Warm reflection', 1.5, 17, {ochre:.013, rose:.003},
             (89,24,0),(80,24,5.2),(56,24.7,5.7),(37,25.8,6.1),(15,25.3,6.8),(-8,25.6,6.4),(-14,26,0)),
        mark('Deepening water', 1.75, 22, {blue:.055, ultra:.018, ochre:.006},
             (94,38,0),(84,37,10),(61,36.3,10),(38,36.9,9.8),(16,38.6,10),(-5,39.5,10),(-15,40,0)),
        mark('Pool at the foot of the page', 1.5, 17, {blue:.085, ultra:.013, ochre:.012},
             (-13,45,0),(-2,44,9),(21,44,9.4),(47,43.4,9.2),(69,44,9),(87,44,8),(97,45,0)),
    ]


def land():
    return [
        mark('Far ridge in the haze', 1.8, 13, {ultra:.037, rose:.009, black:.009},
             (-11,20.8,0),(-2,19.8,4.7),(9,18.8,5.1),(15,17.5,5.9),(18,16.8,6.5),(20,17.3,5.4),(23,17.9,5.2),
             (30,19.6,4),(39,20.2,3.1),(47,20.9,2.3),(57,21.6,0)),
        mark('Eastern range', 1.8, 13, {blue:.035, rose:.013, black:.013},
             (93,19.8,0),(83,19.6,3.9),(73,18.6,4.4),(68,18.2,4.6),(65,18.1,4.0),
             (61,18.8,3.5),(56.5,19.2,3.2),(49,20.1,2.5),(43,20.6,1.8),(33,21.3,0)),
        mark('Face of the western fell', .9, 10, {ultra:.052, rose:.012, black:.011},
             (16.1,13.95,0),(15.5,14.62,.8),(14.9,15.3,1.3),(12.2,17.1,1.7),
             (10.2,17.6,2.0),(8,18.2,1.4),(3.8,20.1,0)),
        mark('Fold below the summit', .75, 10, {ultra:.029, rose:.007, black:.011},
             (16.2,14.5,0),(17,15.6,.8),(17.5,16.7,1.3),(20.3,18.15,1.7),(23.4,19.65,0)),
        mark('Small spur', .7, 9, {blue:.032, rose:.008, black:.008},
             (68,16.15,0),(65.8,17,.83),(64.2,17.9,1.3),(61,18.65,1.3),(57.5,19.8,0)),
        mark('Low wooded headland', 1.5, 12, {blue:.063, ochre:.039, black:.027},
             (-10,22,0),(-2,21.5,3.2),(8,20.5,3.7),(15,20.8,2.8),(21,21.2,2.7),
             (23.5,21.1,2.3),(30,21.6,1.6),(40,21.8,.8),(47,21.65,0)),
        mark('Haze at the foot of the range', 1.25, 13, {ochre:.032, blue:.019, rose:.002},
             (92,21.1,0),(81,21.1,2.9),(64,21.5,2),(53,21.6,1.8),(46,22,1.5),(35,22.2,0)),
        mark('Sunlit distant marsh', 1.3, 14, {ochre:.094, black:.016, blue:.013},
             (-10,23.3,0),(-3,23,2.6),(13,23,2.7),(27,22.9,2.2),(37,23.3,1.6),(49,23.5,.6),(56,23.55,0)),
        mark('Old river shelf', 1.35, 13, {ochre:.095, blue:.031, black:.019},
             (90,24.3,0),(81,24.2,3.4),(65,24.3,3.2),(57,24.3,2.4),(51.3,24.5,1.4),(43,24.8,0)),
        mark('Willows across the inlet', .8, 9, {blue:.035, ochre:.028, black:.016},
             (86,22.2,0),(78,21.95,1.0),(76,21.65,1.3),(74,21.6,1.1),(72,21.8,.75),
             (70.9,21.75,.9),(69.7,21.95,.6),(64.5,22.2,0)),
        mark('Muddy point on the ebb', 1.35, 13, {ochre:.12, rose:.013, black:.036},
             (-11,27.5,0),(-2,27,5.1),(8,26.7,4.4),(19,26.2,3.8),(27,26.1,2.3),(34,25.9,.9),(41,25.8,0)),
        mark('Spartina in light', 1.35, 12, {ochre:.14, blue:.046, black:.022},
             (92,28,0),(83,28.2,5.2),(71,28,4.9),(63,27.5,4.1),(57,27,3.5),(53,26.8,1.8),(48,26.5,0)),
        mark('Right bank, clay', 1.65, 14, {ochre:.15, rose:.024, black:.043},
             (93,32.2,0),(82,31.8,6.5),(73,32.1,7.1),(62,33.4,6.3),(55,34.5,4.8),(46,34.9,2.4),(38,35.2,0)),
        mark('Marsh in the foreground', 1.6, 14, {ochre:.20, blue:.028, black:.022},
             (93,38,0),(82,37.7,8),(72,36.8,8.4),(65,37.4,7.6),(57,38.3,6.6),
             (51,39.2,4.6),(43,39.6,2.6),(33,40.2,0)),
        mark('Near bank in shadow', 1.6, 12, {blue:.061, ochre:.15, black:.038},
             (94,43,0),(83,42.8,7.7),(70,42,8.5),(57,42.9,7.7),(48,43.4,6.6),(40,44.5,5.2),(28,46.3,0)),
        mark('Torn margin at the left', 1.15, 12, {ochre:.13, blue:.066, black:.032},
             (-11,35,0),(-3,34.7,5.6),(4,33.7,5.2),(9,32.9,3.4),(14,32.5,1.8),(19,32.6,0)),
        mark('Edge of the pool', 1.0, 11, {ochre:.17, blue:.085, black:.046},
             (-8,42,0),(-2,40.4,5),(5,38.3,4),(9,37.8,2.4),(13.3,37,1.2),(16.5,36.8,0)),
        mark('Slumped lip of the bank', .8, 10, {ochre:.074, rose:.008, black:.023},
             (60,33.5,0),(57,33.95,1.35),(53,34.4,1.85),(50,34.65,1.35),
             (47.1,35.05,1.35),(43.6,34.9,1.1),(41.6,35.0,.75),(39.2,35.1,0)),
        mark('Wet silt below the sedge', .85, 10, {ochre:.084, rose:.009, blue:.021},
             (52,39,0),(48,39.25,1.15),(45.3,39.65,1.7),(42,39.75,1.55),
             (39.8,40.15,1.33),(37.1,40.3,.90),(34.6,40.3,0)),
        mark('A low island of mud', .8, 9, {ochre:.073, blue:.032, black:.020},
             (8.5,37.75,0),(10,37.3,1.15),(12.2,37.1,1.3),(13.8,36.8,.71),(16.1,36.85,0)),
    ]


def shallows():
    marks = [
        mark('Undercut clay edge', .93, 6, {ochre:.091, rose:.017, black:.048},
             (78,32.9,0),(74,33.2,.98),(70.5,33.1,.76),(67,34,.9),(63,34.45,.59),
             (61.8,34.85,.85),(58.4,35.2,.47),(54,35.8,.62),(50.1,35.65,0)),
        mark('Bar of gravel', .78, 6, {ochre:.092, black:.032, rose:.010},
             (11,27.85,0),(15,27.65,.85),(19.1,27.32,.64),(23.8,27.38,.65),(26,27.07,.44),(31,26.9,0)),
        mark('Last light on the salt grass', .85, 6, {ochre:.104, rose:.014},
             (69,30.15,0),(72,29.8,.99),(74,29.88,.73),(77,29.45,1.4),(80,29.76,1.2),(84,29.,0)),
        mark('Copper sedge', .76, 6, {ochre:.12, rose:.015},
             (51,39,0),(55,38.6,.85),(58,38.65,1.4),(61.5,37.9,1.25),(65.5,38.2,1.0),(69,37.9,0)),
    ]
    # A two-thirds-full brush reaches the hollows. Dilute pigment keeps the grass faint.
    for x,y,length,rise,depth in [(1,26.2,9,-.75,1.5),(9,25.6,5,-.5,.89),(3,33.4,4,-.8,1.2),
                                  (61,27,9,-.7,.93),(73,26.8,9,-.9,1.1),(70,32,8,-1.1,1.2),
                                  (53,38.3,7,-1.4,.98),(56,38.2,4,-.95,.86),
                                  (65,38,9,-1.7,1.4),(61.5,42.2,7,-1.6,1.7),(72.4,41.3,9,-1.3,1.6)]:
        tuft = mark('Broken salt grass', .48, 4.8, {ochre:.0375, black:.0168, blue:.0138},
                    (x,y,0),(x+.3*length,y+.42*rise,depth),(x+.64*length,y+.7*rise,.8*depth),
                    (x+length,y+rise,0))
        marks.append(replace(tuft, full_water_ug=1.5*tuft.water_ug))
    # Broken reflection of the wader, with paper showing between the disturbance rings.
    for x, y, length, depth in [(21,36.6,2.5,.54),(21.65,37.3,2.7,.68),(19.2,38.25,4.8,.8),
                                (20,39.1,3.4,.7),(18.5,39.7,2.9,.49)]:
        marks.append(mark('Broken reflection', .27, 6, {blue:.042,black:.030,ochre:.012},
                          (x,y,0),(x+.3*length,y-.15,depth),(x+.66*length,y,.67*depth),(x+length,y+.12,0)))
    # Discontinuous horizontal reflections get larger towards the near bank.
    for x, y, length, depth, strength in [
            (33,22.5,12,.39,.55),(55,23.1,8,.42,.43),(35,24.4,7,.42,.48),
            (38,26.6,6,.50,.70),(31.2,27.15,4,.39,.47),(43,28.1,7,.64,.48),
            (37,28.9,3,.44,.6),(46,29.55,9,.65,.78),(41,29.8,4,.40,.6),
            (31,31.8,6,.46,.5),(33.8,32.2,3,.42,.48),(43,33.0,7,.56,.52),
            (16.4,36.1,8,.51,.8),(22,36.4,5,.47,.64),(18.4,37.1,3.5,.52,.55),
            (12,39.35,8.7,.72,.64),(23.4,40.8,5.6,.50,.55),(2,43.2,10,.84,.63)]:
        marks.append(mark('Tidal ripple', .34, 5, {blue:.027*strength, ochre:.013*strength, black:.010*strength},
                          (x,y,0),(x+.25*length,y-.05,.79*depth),(x+.62*length,y+.05,.62*depth),(x+length,y,0)))
    return marks


def heron():
    slate = {blue:.052, black:.048, ochre:.008}
    feather = {blue:.093, black:.074, rose:.007}
    leg = {ochre:.116, black:.124, blue:.030}
    return [
        mark('Far leg', .45, 5, leg,(21.6,31.0,0),(21.45,32.2,.54),(20.86,33.4,.43),
             (20.74,33.62,.50),(20.96,34.3,.41),(20.55,35.8,.36),(20.25,36.05,0)),
        mark('Near leg', .5, 6, leg,(23.1,30.8,0),(23,32.35,.7),(23.15,33.55,.46),
             (23.3,34.1,.53),(23.65,35.7,.42),(24.4,36.0,0)),
        mark('Breast and folded body', .85, 9, slate,(16.7,31.65,0),(19,31.3,1.3),
             (21.5,30.7,2.45),(23.5,30.2,2.6),(24.9,29.5,1.8),(25.6,28.9,0)),
        mark('Curved neck', .65, 7, {blue:.038, black:.035, ochre:.007},
             (23.6,30.6,0),(24.15,29.5,1.45),(25.0,28.2,1.35),(24.9,27.45,1.1),
             (24.1,26.6,.94),(23.85,25.85,.82),(24.25,25.1,.79),(25.45,24.75,.5),(26.25,24.7,0)),
        mark('Head', .40, 6, slate,(23.45,25.6,0),(24.65,24.86,.77),
             (25.55,24.58,1.04),(26.45,24.64,.71),(26.85,24.8,0)),
        mark('Folded flight feathers', .7, 6, feather,(24.35,29.5,0),(23.3,29.8,1.2),
             (21.6,30.2,1.53),(20.1,30.75,1.1),(18.3,31.3,.75),(16.4,31.85,0)),
        mark('Low trailing feather', .42, 4, slate,(22.6,30.85,0),(21.6,31.05,.62),
             (19.0,31.65,.66),(17.45,32.05,0)),
        mark('Shoulder', .37, 4, {blue:.055, ultra:.028, black:.037},
             (24.1,29.15,0),(23.6,29.24,.67),(22.5,29.51,.86),(21.8,29.91,.63),(20.3,30.4,0)),
        mark('Trailing primary', .42, 4, feather,(21.9,30.55,0),(21.1,30.75,.62),
             (19.9,31.25,.75),(18.4,31.35,.49),(16.1,31.95,0)),
        mark('Shadow under the cheek', .38, 4, {blue:.059, black:.047},
             (25.5,24.95,0),(24.5,25.1,.53),(24.05,25.65,.49),(24.3,26.35,.39),(24.85,26.95,0)),
        mark('Throat plumes', .36, 4, slate,(24.9,28.1,0),(25.0,28.65,.52),
             (24.75,29.4,.56),(24.8,29.95,.36),(24.58,30.7,0)),
        mark('Dusk on the bill', .42, 5, {ochre:.30, black:.054, rose:.014},
             (25.68,24.7,0),(26.32,24.76,.69),(27.2,24.8,.57),(28.9,24.85,.43),(30.65,24.88,0)),
        mark('Dark crown and plume', .42, 4, feather,(26.5,24.55,0),(25.87,24.4,.51),
             (25.05,24.44,.59),(24.1,24.7,.42),(23.1,24.82,.35),(21.85,24.76,0)),
        mark('Eye', .2, 1.5, {black:.55},(25.66,24.62,0),(25.91,24.6,.45),(26.07,24.61,0)),
    ]


def reeds():
    marks = []
    # Each tuft fans out from a different point on the sloping bank.
    tufts = [
        (55.2,40.3,[(-2.2,-3.1),(-.8,-3.8),(.4,-2.1),(2.5,-3.3)]),
        (63.3,43.2,[(-4.8,-6.3),(-3.3,-7.7),(-1.4,-6.4),(.4,-9.1),(1.5,-7),(3.2,-6.4),(4.1,-3.5)]),
        (70.2,44.2,[(-2,-3.7),(-1.3,-5.3),(.8,-5.9),(2.8,-8.0),(4.4,-6.4)]),
        (76.1,43.7,[(-1.9,-3.2),(.1,-6.1),(2.3,-5.4),(4.7,-4.9)]),
        (5.2,37.5,[(-1.5,-2.1),(-.5,-2.65),(.7,-3.6),(1.9,-2.75)]),
    ]
    for u,v, blades in tufts:
        for i,(dx,dy) in enumerate(blades):
            x = u + .32*(i-len(blades)/2)
            marks.append(mark('Sedge blade', .29, 4, {ochre:.15, blue:.088+.014*(i%3), black:.074},
                             (x,v,0),(x+.14*dx,v+.29*dy,.68),
                             (x+.50*dx,v+.70*dy,.54),(x+dx,v+dy,0)))
    for x,y,dx,dy in [(61,36.15,-.66,-1.55),(63.72,34.4,.05,-1.8),(72.9,36.4,.54,-1.48)]:
        marks.append(mark('Seed head', .27, 4, {ochre:.23, black:.16, rose:.027},
                          (x,y,0),(x+.30*dx,y+.29*dy,.70),(x+.76*dx,y+.72*dy,.71),(x+dx,y+dy,0)))
    straw = {ochre:.16, black:.086, blue:.038}
    plumes = {ochre:.14, black:.078, rose:.028}
    for x,y,height,bend in [(72.8,46.1,17.4,-4.8),(76.4,46.2,20.4,-7.4),(79.9,45.8,14.8,-2.3)]:
        tip_x, tip_y = x+bend, y-height
        marks.append(mark('Reed culm', .59, 4, straw,(x,y,0),(x-.18,y-.13*height,.60),
                          (x+.18*bend,y-.52*height,.48),(x+.54*bend,y-.82*height,.42),
                          (tip_x,tip_y,0)))
        marks.append(mark('Flag leaf', .44, 4, straw,(x+.16*bend,y-.48*height,0),
                          (x+.37*bend,y-.56*height,.75),(x+.68*bend-.5,y-.59*height,.63),
                          (x+.85*bend-1.2,y-.59*height,0)))
        marks.append(mark('Wind-bent plume', .34, 4, plumes,
                          (tip_x+.8,tip_y+.9,0),(tip_x+.22,tip_y+.18,.79),
                          (tip_x-.63,tip_y-.61,1.05),(tip_x-1.4,tip_y-.92,.69),(tip_x-2.5,tip_y-1.14,0)))
        marks.append(mark('Loose spikelets', .27, 3, plumes,
                          (tip_x+.35,tip_y+.28,0),(tip_x-.46,tip_y-.18,.49),
                          (tip_x-1.12,tip_y-.32,.46),(tip_x-1.95,tip_y-.24,0)))
    return marks


def passes():
    return (('Sky and reflected light', 4., atmosphere()),
            ('Ranges and tidal flats', 1.3, land()),
            ('Surface of the channel', .45, shallows()),
            ('Grey heron and sedges', .25, heron() + reeds()))
