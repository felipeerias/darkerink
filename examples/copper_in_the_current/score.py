# SPDX-License-Identifier: MPL-2.0
"""Round-brush score for Copper in the Current. Page coordinates are millimetres."""
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import CubicSpline

from examples.shared.strokes import mark

SIZE = (96, 64)
P, U, G = 'prussian_blue', 'ultramarine', 'phthalo_green'
R, C, Y, O = 'cadmium_red', 'permanent_carmin', 'cadmium_yellow', 'yellow_ochre'
SEA = {P:.032,G:.025}
JADE = {G:.038,O:.013}
SKY = {U:.055,P:.009}
IRIS = {U:.048,C:.021}
VIOLET = {U:.085,C:.045}
HONEY = {O:.058,Y:.035}
PEACH = {O:.040,R:.026}
CORAL = {R:.103,C:.017}
COPPER = {R:.064,O:.087}
FLAME = {R:.098,Y:.042}
ROSE = {C:.101,R:.021}
PLUM = {C:.096,U:.065}
INK = {P:.109,C:.102,O:.015}
TEAL = {P:.072,G:.055}


def stroke(label, path, paint, strength=1., water=9., seconds=None, dry=False):
    """All pigment enters through the finite reservoir of the same round brush."""
    if seconds is None:
        length = np.linalg.norm(np.diff(np.asarray(path)[:,:2], axis=0), axis=1).sum()
        seconds = .16 + length/31.
    loaded = mark(label, seconds, water, {k:v*strength for k,v in paint.items()}, *path)
    return replace(loaded, turning_contact=True, full_water_ug=1.20*loaded.water_ug if dry else None)


def undertone():
    """A pale cross-wash connects the spaces between the darker currents."""
    tint = {P:.008, U:.007, C:.0018}
    result = []
    for i, x in enumerate(np.arange(-6.,101.,3.65)):
        bend = np.sin(.84*i)
        path=[(x+4.,-5.,0),(x+3.,2.,4.1),(x+1.4*bend,19.,4.5),
              (x+1.8*bend,34.,4.4),(x-2.,51.,4.55),(x-3.5,63.,4.1),(x-5.,69.,0)]
        if i%2:
            path.reverse()
        # Only the outside swipes can miss the page entirely.
        if -4. < x < 99.:
            result.append(stroke('Pale blue cross-wash',path,tint,.86,12.,.65))
    return result


def ground():
    # Interrupted bands, overlapping some wet neighbours and letting paper
    # remain in the track of the slanting light at the top right.
    rows = [
        (SEA,.84, [(-6,3),(6,3),(21,4),(34,1),(50,-1)]),
        (SKY,.46, [(45,-1),(37,3),(26,7),(8,8),(-5,6)]),
        (JADE,.76,[(-4,11),(12,11),(23,8),(40,5),(53,6)]),
        (IRIS,.45,[(93,-2),(82,3),(72,5),(56,3),(44,6)]),
        (HONEY,.43,[(44,8),(54,7),(66,4.5),(81,7),(101,4)]),
        (SEA,.85, [(101,10),(85,12),(72,11),(59,9),(47,13)]),
        (SKY,.60, [(-5,17),(6,15),(21,17),(34,12),(49,10)]),
        (IRIS,.74,[(51,13),(40,17),(29,19),(14,19),(-4,22)]),
        (SEA,.58, [(45,19),(56,16),(72,16.8),(87,15),(100,11)]),
        (JADE,.62,[(99,20),(83,19),(68,22),(52,22),(37,26)]),
        (SKY,.60, [(-5,27),(9,24),(23,25),(36,22),(48,21)]),
        (SEA,.72, [(49,26),(35,29),(20,28),(8,31),(-4,30)]),
        (IRIS,.46,[(46,32),(59,27),(73,28),(85,25),(101,26)]),
        (SEA,.73, [(101,31),(87,30),(73,34),(61,33),(49,35)]),
        (JADE,.72,[(-4,36),(8,36),(21,32),(34,35),(49,32)]),
        (SKY,.72, [(50,37),(40,38),(27,39),(11,41),(-5,42)]),
        (SKY,.78, [(42,42),(56,39),(71,39),(87,36),(100,37)]),
        (JADE,.82,[(101,42),(85,42),(73,44),(61,43),(47,46)]),
        (SEA,1.1, [(-6,46),(12,45),(25,46),(40,42),(49,43)]),
        (IRIS,.80,[(54,48),(37,48),(24,51),(6,51),(-5,53)]),
        (SEA,.96, [(48,52),(62,48),(75,49),(88,45),(102,47)]),
        (SKY,1.0, [(101,52),(90,52),(78,53),(64,54),(51,54)]),
        (JADE,.83,[(-4,58),(7,57),(23,54),(37,55),(52,51)]),
        (SKY,.82, [(59,57),(43,59),(31,57.5),(12,62),(-6,61)]),
        (IRIS,.86,[(44,64),(61,60),(73,59),(87,56.5),(101,58)]),
        (SEA,.94, [(101,64),(85,62),(68,65),(51,64),(36,69)]),
        (SEA,.77, [(-6,67),(8,64),(22,64),(32,63),(46,65)]),
    ]
    result = []
    for i,(tint, strength, pts) in enumerate(rows):
        depths = (0., 4.55 + .5*np.sin(i), 4.3-.6*np.sin(i*1.2), 3.65+.52*np.cos(i), 0.)
        path=[(*xy,d) for xy,d in zip(pts,depths)]
        result.append(stroke('Wet light across the shallows',path,tint,.45*strength,17.,.70))
    return result


def reflections(cx, cy, length, spread, count, palette, seed, *, angle=0., depth=1., dry=False):
    """A group of neighbouring strokes, seen in one patch of reflected light."""
    rng = np.random.default_rng(seed)
    marks = []
    for i in range(count):
        x = np.clip(cx+rng.normal(0,spread[0]), .8, SIZE[0]-.8)
        y = np.clip(cy+rng.normal(0,spread[1]), .65, SIZE[1]-.65)
        reach = length*rng.uniform(.42,1.50)
        rise = reach*(angle+rng.uniform(-.14,.14))
        bow = rng.uniform(-.75,.72)
        d = depth*rng.uniform(.52,1.42)
        path = [(x-reach*.54,y-rise*.5,0), (x-reach*.27,y-.27*rise+bow,d),
                (x+reach*.16,y+.16*rise+.7*bow,.74*d),(x+reach*.50,y+.50*rise,0)]
        if i%3 == 0:
            path.reverse()
        tint = palette[rng.integers(len(palette))]
        marks.append(stroke('Broken reflection',path,tint,rng.uniform(.34,.86),
                            5.4 if dry else 8.4, .22+reach/55.,dry=dry))
    return marks


@dataclass
class Arm:
    name: str
    points: tuple
    width: float
    colours: tuple
    twist: int

    def __post_init__(self):
        xy = np.asarray(self.points)
        station = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
        self.length = station[-1]
        self.curve = CubicSpline(station/self.length,xy,bc_type='natural')

    def section(self, t):
        t = np.asarray(t)
        tangent = self.curve(t,1)
        normal = np.column_stack((-tangent[...,1],tangent[...,0]))
        normal /= np.linalg.norm(normal,axis=1)[:,None]
        breadth = self.width*(.16+.84*(1-t)**.80)*(.94+.06*np.cos(8*t))
        return self.curve(t),normal,breadth

    def pull(self, start, end, side, depth, paint, strength, *, dry=False):
        count = max(5, int(abs(end-start)*self.length/1.55))
        t = np.linspace(start,end,count)
        xy,normal,breadth = self.section(t)
        xy += normal*(side*breadth)[:,None]
        # Enter, press and lift over a finite travel at both ends. Adjacent
        # passes have different start and lift points as the arm turns over.
        stage=np.linspace(0,1,count)
        pressure=np.minimum(1.,np.minimum(stage/.17,(1.-stage)/.19))
        d=np.maximum(0.,depth*breadth*pressure)
        return stroke(self.name,[(*p,z) for p,z in zip(xy,d)],paint,strength,
                      6.4 if dry else 10.,dry=dry)

    def base(self):
        shade, body, tip = self.colours
        return [self.pull(.015,.43,.01,.86,shade,.65),
                self.pull(.29,.74,-.09,.89,body,.84),
                self.pull(.62,1.,.0,.97,tip,.93)]

    def turn(self):
        shade, body, tip = self.colours
        return [self.pull(.08,.45,.51*self.twist,.56,body,.77),
                self.pull(.37,.70,.53*self.twist,.52,tip,.70),
                self.pull(.74,.95,-.38*self.twist,.46,shade,.69,dry=True)]


# Each path leaves the web individually. Some arms fold back and disappear
# against the body; the long reaching one and the forward coil get more space.
ARMS = (
    Arm('Near the surface',((47.1,28.9),(43.5,27),(41.7,23.8),(42.4,20.0),(41.3,17.3),
        (38.4,16.5),(36.7,18.4),(37.4,20.8),(39.0,21.15),(39.9,19.6)),3.1,(IRIS,VIOLET,ROSE),1),
    Arm('Reaching into light',((44,28.9),(39.8,27.9),(35,26.9),(30,23),(24,20.8),
        (18.3,21.1),(14,24.3),(8.4,25.7),(4.4,25.0),(.8,22.9),(-1.5,22.8)),4.6,(PLUM,COPPER,ROSE),-1),
    Arm('Far hook',((54,31),(60,30.2),(68,27.4),(73,23.3),(76.7,19.6),
        (77.6,15.3),(75.9,13.5),(73.6,14.0),(73.1,16.3),(74.6,17.4)),
        3.3,(IRIS,VIOLET,SKY),1),
    Arm('Right-hand wave',((55.8,32.2),(62,32.0),(68.4,33.9),(75.5,34.2),(82.8,31.2),
        (88.4,27.5),(92.7,26.6),(96.2,27.1),(98.8,26.3)),
        4.25,(ROSE,CORAL,HONEY),-1),
    Arm('Western elbow',((45.8,31.5),(40,32.9),(34.3,32.7),(28.3,34.7),(23.7,38.6),
        (19.4,40.6),(16.8,39.4),(16.6,36.8),(18.4,35.8),(20.3,37.6)),
        4.1,(PLUM,CORAL,COPPER),1),
    Arm('Fold towards the sand',((55.1,34.1),(60,37.8),(63.8,42.7),(65.0,47.3),
        (69,50.5),(74.2,50.2),(77.7,46.9),(77,43.4),(74.4,42.6),(72.6,44.8)),
        4.65,(PLUM,COPPER,FLAME),1),
    Arm('Left foreground',((46.9,34.2),(43.9,38.5),(39.0,42.5),(33.5,43.1),(28,41.8),
        (22.4,41.9),(18.2,45.0),(18.8,48.5),(22.2,50.1),(25,48.9),(26.1,46.9)),
        5.05,(ROSE,FLAME,COPPER),-1),
    Arm('Low tide coil',((50.3,35.1),(53.2,40.2),(54.4,45.6),(51.9,50.3),(46.0,53.1),
        (40.5,54.8),(38.8,57.6),(41.4,60.2),(46.0,60.2),(48.9,57.5),(48.1,55.1),(45.9,54.8),(44.8,56.1),(45.5,57.5)),
        5.4,(COPPER,CORAL,PLUM),1),
)


def web():
    pulls=[
        (ROSE,.78,[(42,26.8,0),(44.5,28.5,2.35),(47.4,30.5,3.2),(52,31.7,2.1),(56.2,32.4,0)]),
        (CORAL,.88,[(39.1,32.6,0),(43,31.6,2.1),(46.7,30.9,3.8),(51.1,30.4,3.3),(56,29.5,0)]),
        (COPPER,.86,[(42.8,37.2,0),(46.1,34.9,2.1),(49.8,32.9,3.25),(54.1,31.6,2.1),(58.4,31.8,0)]),
        (ROSE,.72,[(51.4,39.1,0),(51.6,35.4,2.3),(52.7,32.1,2.8),(55.1,30.0,2.0),(59.5,28.6,0)]),
        (PLUM,.56,[(59.3,37.3,0),(57.0,35.6,1.15),(54.8,33.7,2.25),(52.5,31.6,1.7),(49.8,29.2,0)]),
    ]
    return [stroke('Web between arm roots',path,c,s,10.) for c,s,path in pulls]


def mantle():
    # Arcing strokes climb from the head into the sac; their offset endings
    # leave small lights along the upper contour and a cool fold at the neck.
    data=[
        (IRIS,.57,[(49.3,27.4,0),(51.5,23.7,1.85),(56.5,17.6,2.85),(61.1,13.6,3.15),(65.0,12.5,2.6),(68.6,14.0,0)]),
        (PEACH,.76,[(51.0,26.4,0),(52.9,21.8,2.3),(57.1,16.6,3.3),(61.0,13.7,3.15),(66.0,12.7,1.55),(69.1,14.4,0)]),
        (FLAME,.48,[(49.9,28.1,0),(53,24.2,2.8),(57.4,20.1,3.7),(61.4,16.4,3.4),(65.8,14.3,2.55),(69.4,14.4,1.3),(70.5,15.8,0)]),
        (COPPER,.49,[(69.6,14.3,0),(69.0,16.0,1.5),(65.5,18.1,3.5),(61.0,20.8,3.35),(56.8,24.4,2.55),(53,27.8,0)]),
        (CORAL,.76,[(52.6,28.5,0),(56.8,25.9,2.45),(61.6,23.4,3.15),(66.3,20.4,2.75),(69.3,17.6,2.10),(70.3,15.2,0)]),
        (ROSE,.83,[(69.6,16.2,0),(69.0,19.6,2.3),(66.0,22.4,2.55),(62.4,24.0,2.35),(58.3,24.9,1.35),(55.5,26.8,0)]),
        (PLUM,.86,[(68.2,20.0,0),(66.1,23.0,1.32),(62.9,24.6,1.6),(58.8,25.8,1.45),(56.0,27.6,1.2),(53.1,29.6,0)]),
        (CORAL,.89,[(47.2,29.1,0),(48.1,26.9,1.97),(50.1,25.3,2.8),(52.8,25.3,2.20),(55.5,27.7,0)]),
        (COPPER,.89,[(46,30.8,0),(48.1,28.7,2.12),(51.1,28.2,2.9),(54.9,28.3,2.02),(57.4,29.4,0)]),
        (ROSE,.69,[(52,31.5,0),(53.3,30.1,1.35),(55.6,28.5,1.32),(58.2,27.6,0)]),
    ]
    data.extend([
        (PEACH,.46,[(54.5,19.8,0),(55.7,16.7,1.95),(59.3,13.4,2.9),
                      (63.1,11.9,2.9),(66.4,11.7,2.15),(69.3,13.2,1.8),(70.5,16.7,0)]),
        (FLAME,.57,[(58.3,14.9,0),(61.4,12.7,1.8),(64.9,11.7,2.28),
                    (68.5,12.2,2.5),(70.4,14.2,2.2),(70.8,17.0,1.78),(68.2,20.1,0)]),
        (ROSE,.81,[(71.0,14.6,0),(71.1,17.0,1.55),(70.0,19.5,1.97),
                    (67.7,21.4,1.63),(64.4,22.65,0)]),
        (COPPER,.81,[(46.4,30.0,0),(46.8,27.2,1.7),(48.4,25.2,2.45),
                     (51.0,24.8,2.05),(53.6,26.1,1.88),(55.8,28.7,0)]),
    ])
    return [stroke('Mantle and eye mound',path,c,s,9.3) for c,s,path in data]


def suckers(arm, stations, *, paired=False):
    marks=[]
    for i,t in enumerate(stations):
        for row in range(2 if paired and i%3 != 0 else 1):
            at = np.array([t+.010*row])
            xy,normal,b = arm.section(at)
            n = normal[0]*arm.twist
            tangent = arm.curve(at,1)[0]
            tangent /= np.linalg.norm(tangent)
            centre = xy[0] + (.61-.42*row)*b[0]*n
            r = (.35*b[0]+.09)*(1.-.23*row)
            # A comma catches the lip of a cup. Its open side leaves the
            # underlying arm colour visible.
            points = [centre-.54*r*tangent-.23*r*n, centre-.65*r*tangent+.27*r*n,
                      centre+.10*r*tangent+.62*r*n, centre+.73*r*tangent+.12*r*n]
            depths = (0., .45+.41*r, .39+.37*r, 0.)
            marks.append(stroke('Turned sucker', [(*p,d) for p,d in zip(points,depths)],
                                ({O:.032,C:.028} if i%3 else HONEY), 1.15, 4.7,.18))
            if row == 0 and i%3 != 2:
                a=centre-.41*r*tangent-.28*r*n
                bxy=centre+.36*r*tangent-.28*r*n
                marks.append(stroke('Shadow in the cup',
                                    [(*(a+.22*n),0),(*a,.34+.21*r),(*bxy,.31+.13*r),
                                     (*(bxy+.22*tangent),0)],PLUM,.8,3.3,.15))
    return marks


def mantle_lights():
    # Unequal adjacent touches leave warm and cool notes separate on the paper.
    marks=[]
    for x,y,dx,dy,d,tint in [
        (53.9,23.3,3.3,-3.0,.95,HONEY),(55.2,20.5,2.4,-2.1,.58,ROSE),
        (58.4,17.4,3.8,-2.3,1.15,HONEY),(61.2,15.4,3.2,-1.1,.67,PEACH),
        (62.2,14.1,2.3,-.4,.51,ROSE),(63.5,16.5,2.3,-.9,.85,FLAME),
        (66.5,15.1,2.0,.65,.76,ROSE),(64.2,18.3,3.7,-1.4,1.02,CORAL),
        (63.5,20.6,2.9,-1.15,.70,IRIS),(60.2,22.5,3.3,-1.6,.91,PLUM),
        (57.3,22.8,1.7,-1.0,.69,CORAL),(58.2,19.2,1.5,-.8,.51,HONEY),
        (54.0,24.9,2.1,-1.8,.65,CORAL),(61.0,17.2,1.6,-.7,.60,ROSE),
        (66.4,20.4,1.8,-1.0,.64,COPPER),(50.3,26.1,1.6,-.5,.71,HONEY),
        (52.6,27.5,2.3,-.37,.58,ROSE),(47.9,29.0,2.2,-.65,.72,PEACH)]:
        marks.append(stroke('Glancing mantle colour',[(x,y,0),(x+.27*dx,y+.24*dy,d),
                            (x+.65*dx,y+.64*dy-.12,.7*d),(x+dx,y+dy,0)],
                            tint,.96,5.8,.22,dry=(d<.70)))
    return marks


def skin_light(arm, phases, seed):
    """Interrupted strokes on a turning arm preserve wedges of the prior wash."""
    rng=np.random.default_rng(seed)
    marks=[]
    for t,side,tint in phases:
        xy,normal,b = arm.section(np.array([t]))
        n=normal[0]*arm.twist
        tangent=arm.curve(t,1)
        tangent /= np.linalg.norm(tangent)
        length=rng.uniform(1.5,3.6)
        d=rng.uniform(.52,1.04)
        centre=xy[0]+side*n*b[0]
        p=centre-.5*length*tangent
        mark_points=[(*p,0),(*(p+.28*length*tangent+.13*n),d),
                     (*(p+.62*length*tangent+.17*n),.85*d),(*(p+length*tangent),0)]
        marks.append(stroke('Broken colour on the arm',mark_points,tint,rng.uniform(.69,1.14),
                            5.2,.25,dry=(t>.7)))
    return marks


def tide_shadow():
    # A submerged disturbance seen in pieces through the surface light.
    data=[
        (IRIS,.51,[(27.7,28.3,0),(31.7,29.3,1.5),(37.2,30.8,2.15),(44.5,32.0,1.1),(47.4,32.0,0)]),
        (SKY,.47,[(37.2,35.8,0),(42.5,34.8,1.6),(49.1,34.9,2.55),(57.3,34.0,2.10),(63.9,32.5,0)]),
        (VIOLET,.65,[(43.0,37.5,0),(48.0,37.0,1.6),(53.3,36.4,2.1),(59.5,35.0,1.25),(64.0,34.5,0)]),
        (SEA,.88,[(49.5,36.8,0),(55.2,36.6,1.4),(62.7,35.6,2.15),(67.8,33.4,1.48),(72.5,32.7,0)]),
        (IRIS,.56,[(57.0,29.9,0),(63.4,28.1,2.4),(71.0,24.8,2.2),(75.2,21.3,1.2),(77.5,19.3,0)]),
        (SKY,.61,[(49.3,54.4,0),(54.5,52.2,1.25),(58.5,49.4,1.8),(59.5,44.8,1.36),(57.6,42.1,0)]),
        (IRIS,.62,[(62.6,46.9,0),(66.4,50.9,1.80),(72.4,53.0,1.49),(78.6,51.6,.85),(82.3,49.5,0)]),
        (IRIS,.52,[(20.7,49.2,0),(24.6,47.2,1.65),(30.6,46.3,1.95),(36.6,46.7,1.36),(41.7,45.5,0)]),
    ]
    return [stroke('Refracted shadow',path,c,strength,15.) for c,strength,path in data]


def mottling():
    marks=[]
    for x,y,dx,dy,d,tint in [
        (55.2,18.8,1.6,-.7,.73,PEACH),(56.7,17.1,2.2,-.9,.72,ROSE),
        (58.9,15.0,1.4,.2,.80,ROSE),(60.7,13.6,2.65,-.4,.86,HONEY),
        (62.9,13.1,1.7,.5,.58,VIOLET),(65.7,12.2,1.4,.70,.82,FLAME),
        (64.3,14.5,2.5,.1,1.05,PEACH),(65.8,15.5,1.72,1.1,.83,CORAL),
        (68.0,15.6,1.4,1.4,.89,ROSE),(68.6,17.6,1.25,.2,.68,VIOLET),
        (61.8,18.0,1.9,-.25,.87,HONEY),(60.2,19.3,1.7,-.35,.66,CORAL),
        (57.3,20.2,2.45,-.63,.71,FLAME),(57.2,21.5,1.35,-.1,.48,PLUM),
        (54.2,22.0,1.65,-.51,.60,IRIS),(59.7,21.3,2.75,-.55,.68,ROSE),
        (60.8,24.3,2.7,-.65,.67,IRIS),(48.0,25.6,2.0,-.8,.70,CORAL),
        (45.9,29.2,1.9,-.42,.74,FLAME),(49.7,31.4,2.45,.29,.83,COPPER),
        (51.4,32.7,1.48,.7,.65,VIOLET),(54.1,31.6,1.69,-.1,.65,ROSE),
        (43.8,31.8,2.0,-.63,.66,PEACH),(46.7,33.7,1.5,-1.,.75,ROSE)]:
        pts=[(x,y,0),(x+.22*dx,y+.38*dy,d),(x+.62*dx,y+.75*dy,.73*d),(x+dx,y+dy,0)]
        marks.append(stroke('A fleck of changing skin',pts,tint,1.05,5.5,.19))
    return marks


def eye():
    return [
        stroke('Ochre eyelid',[(47.4,28.0,0),(48.9,26.8,1.0),(50.2,26.45,1.43),
               (51.5,26.85,1.18),(52.4,27.65,0)],HONEY,1.3,5.),
        stroke('Violet in the crease',[(46.9,28.9,0),(48.35,28.3,.64),(50.1,28.1,.61),
               (51.8,27.55,0)],PLUM,.89,4.),
        stroke('Horizontal pupil',[(47.9,27.65,0),(48.85,27.18,.58),(50.15,26.98,.68),
               (51.4,27.03,.39),(51.9,27.05,0)],INK,2.0,4.5),
        stroke('Warm rim of the siphon',[(52.7,30.15,0),(53.7,29.37,.70),(55.2,29.02,.82),
               (56.15,29.5,.62),(55.65,29.93,0)],COPPER,1.05,4.9),
        stroke('Shadow in the siphon',[(53.55,30.06,0),(54.3,29.60,.58),
               (55.2,29.55,.46),(55.75,29.8,0)],PLUM,1.0,4.2),
    ]


def ripples(start, direction, count, palette, seed, depth):
    """Broken ribbons, with neighbouring notes laid alongside one another."""
    rng = np.random.default_rng(seed)
    strokes=[]
    for band in range(count):
        x = start[0] + rng.uniform(-4.,5.)
        y = start[1] + 1.25*band + rng.uniform(-.6,.6)
        for j in range(rng.integers(3,7)):
            length = rng.uniform(1.7,6.3)*(1. if band%3 else 1.35)
            dy = direction*length+rng.uniform(-.5,.48)
            if 0. < x < 95 and 0. < y < 63.7:
                bend = rng.uniform(-.62,.72)
                d = depth*rng.uniform(.54,1.47)
                path=[(x,y,0),(x+.23*length,y+bend,d),(x+.55*length,y+dy*.56,
                      d*rng.uniform(.45,1.20)),(x+length,y+dy,0)]
                strokes.append(stroke('Dabs along a broken current',path,palette[(j+band)%len(palette)],
                                      rng.uniform(.48,1.10),6.6,.20+length/45.))
            x += length+rng.uniform(-.90,1.8)
            y += dy
    return strokes


def crown_lights():
    data = [
        (FLAME,.68,[(41.4,28.8,0),(44.4,28.5,2.15),(47.5,28.9,2.20),(50.8,30.4,.95),(53.3,32.3,0)]),
        (COPPER,.71,[(42.7,32.7,0),(45.6,31.1,1.55),(48.5,30.6,1.85),(52.7,30.9,1.35),(55.7,32.9,0)]),
        (CORAL,.61,[(44.3,36.3,0),(46.2,34.3,1.23),(48.5,32.6,1.75),(50.3,32.4,.86),(54.3,35.6,0)]),
        (ROSE,.66,[(50.4,37.6,0),(50.6,35.3,1.5),(49.7,33.6,1.45),(48.6,32.5,.88),(45.6,33.8,0)]),
        (PLUM,.73,[(54.2,34.7,0),(55.2,33.1,.9),(56.9,31.8,1.1),(60.9,32.0,0)]),
        (HONEY,.78,[(46.1,30.3,0),(47.4,29.5,.68),(49.0,29.6,.76),(50.2,30.2,0)]),
    ]
    return [stroke('Fold of webbing', path, tint, strength,9.) for tint,strength,path in data]


def passes():
    yield 'Pale cross-wash', 1.3, undertone()
    yield 'First bands of light', 1.30, ground()
    # The water is a field of broken brushwork. Long lilac wakes give way to
    # short moving reflections; spacing and heading change across the page.
    for cx,cy,length,spread,n,palette,seed,angle,depth in (
        (13,9,12,(8,4.8),15,(SEA,SKY,IRIS,JADE),20,-.09,1.8),
        (36,6,10,(6.7,2.9),11,(IRIS,PEACH,JADE,SKY),9,-.17,1.15),
        (70,6,10,(10,3.2),17,(HONEY,PEACH,JADE,SEA),42,-.18,1.40),
        (88,17,10,(6.5,5.0),12,(JADE,SEA,IRIS),23,-.29,1.75),
        (12,54,12,(9.2,5.4),18,(SKY,TEAL,VIOLET,JADE),38,-.07,2.0),
        (78,54,14,(10.6,6.4),20,(SKY,SEA,TEAL,IRIS),51,-.16,2.0),
    ):
        yield 'Scattered reflections', .49, reflections(cx,cy,length,spread,n,palette,seed,angle=angle,depth=depth)

    for start,slope,n,palette,seed,d in [
        ((-1,2),.13,4,(JADE,SEA,SKY,IRIS),731,1.25),
        ((28,5),-.10,3,(IRIS,PEACH,SEA),736,.84),
        ((58,7),-.17,4,(JADE,HONEY,PEACH,SEA),735,1.0),
        ((0,18),-.12,3,(SEA,IRIS,TEAL),88,1.16),
        ((77,16),-.18,3,(TEAL,JADE,SKY),301,1.1),
        ((3,47),-.09,5,(VIOLET,SEA,SKY,TEAL),123,1.31),
        ((66,54),-.17,5,(TEAL,SKY,IRIS,SEA),22,1.28),
        ((26,59),-.16,3,(JADE,IRIS,SKY),971,1.1)]:
        yield 'Moving light', .28, ripples(start,slope,n,palette,seed,d)

    yield 'Shadow in the water below', .77, tide_shadow()
    for arm in ARMS[:3]:
        yield arm.name, .44, arm.base()+arm.turn()
    yield 'The arm crown', .65, web()
    yield 'The mantle in copper and rose', .58, mantle()
    for arm in ARMS[3:]:
        yield arm.name,.38,arm.base()+arm.turn()
    yield 'Folds catching low sun',.36,crown_lights()
    yield 'Colour breaking on the mantle', .22, mantle_lights()+mottling()
    for i, stations, paired in [
        (1,(.39,.45,.51,.575,.64),False),(3,(.49,.55,.61,.67,.73),False),
        (5,(.35,.405,.46,.515,.575,.64),True),(6,(.28,.33,.385,.445,.505,.57,.63),True),
        (7,(.38,.43,.485,.54,.60,.665,.73),True)]:
        yield 'Suckers catching the light',.18,suckers(ARMS[i],stations,paired=paired)
    for i, phases in [
        (1,[(.25,-.46,ROSE),(.35,-.52,PEACH),(.40,-.54,HONEY),(.48,-.48,IRIS),
            (.55,-.49,ROSE),(.64,-.47,HONEY),(.76,-.43,VIOLET)]),
        (3,[(.23,-.38,CORAL),(.32,-.55,ROSE),(.46,-.48,HONEY),(.56,-.45,PEACH),(.73,-.49,IRIS)]),
        (5,[(.15,-.43,IRIS),(.23,-.55,PLUM),(.31,-.55,PEACH),(.48,-.48,FLAME),(.62,-.43,HONEY)]),
        (6,[(.14,-.44,HONEY),(.21,-.53,ROSE),(.26,-.59,PEACH),(.36,-.48,CORAL),
            (.42,-.48,HONEY),(.53,-.51,FLAME),(.67,-.46,IRIS),(.73,-.40,ROSE)]),
        (7,[(.13,-.48,HONEY),(.23,-.53,ROSE),(.31,-.52,IRIS),(.40,-.51,FLAME),
            (.45,-.62,PEACH),(.55,-.49,CORAL),(.63,-.55,HONEY),(.76,-.46,PLUM)])]:
        yield 'Reflected colour on the skin',.20,skin_light(ARMS[i],phases,310+i)
    yield 'One watchful eye', .18, eye()
    for cx,cy,l,spread,n,palette,seed,angle in (
        (8,29,4.8,(4.3,3.6),8,(SEA,IRIS,HONEY),55,-.16),
        (32,52,5.6,(5.4,3.4),8,(IRIS,TEAL,JADE),57,.06),
        (81,39,5.9,(5.2,2.0),8,(HONEY,SEA,JADE),54,-.19),
        (68,8,5.2,(6,2.3),8,(PEACH,HONEY,IRIS),60,-.19),
    ):
        yield 'The last surface lights',.21,reflections(cx,cy,l,spread,n,palette,seed,
                                                       angle=angle,depth=.86,dry=True)
