# SPDX-License-Identifier: MPL-2.0
"""Hand-scored gestures for The Quiet Turn. Dimensions in mm, time in seconds."""
from dataclasses import dataclass
from math import cos, radians, sin

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator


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


class Fish:
    """Map local handle coordinates, with the nose near zero, to a bend on the page."""
    def __init__(self, nose, angle, scale, bend):
        self.x, self.y = nose
        self.cos = cos(radians(angle))*scale
        self.sin = sin(radians(angle))*scale
        self.spine = PchipInterpolator([-12,0,10,20,30,40,48,60,72], bend)

    def place(self, u, v):
        v = v + self.spine(u)
        return self.x+self.cos*u-self.sin*v, self.y+self.sin*u+self.cos*v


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


def warm_fish(f):
    def mark(name, path, sec, water, paint, transfer):
        return stroke(name,path,sec,water,paint,transfer,f)
    wash = [
        mark('Pearl body', [(0,0,0),(1.3,-.6,1.9),(3,-.2,4.3),(8,.4,8.2),
                            (15,1,7.4),(23,0,6.3),(30,-.7,4.6),(37,-1.1,2.7),
                            (42,.5,1.6),(46.5,1.9,.65),(48,2.5,0)],
             2.05,1740,{'prussian_blue':11.5,'yellow_ochre':2.8,'carbon':23},29),
        mark('Return wash along peduncle', [(45.6,1.6,0),(42.1,.2,.88),(37.6,-.86,1.35),
                                            (33.7,-.9,1.8),(29.8,-.4,2.15),(26.8,.05,1.15),(24.8,.2,0)],
             .91,175,{'prussian_blue':1.15,'yellow_ochre':.24,'carbon':3.85},15),
        mark('Upper caudal lobe', [(43.5,.9,0),(45,.95,1.2),(48.5,1.2,2.9),
                                   (52.5,-.5,2.6),(56.5,-3.6,.9),(59,-5.4,0)],
             .83,205,{'prussian_blue':2.1,'carbon':4,'yellow_ochre':.36},9),
        mark('Lower caudal lobe', [(44.6,1.1,0),(46,2.2,.9),(49,4.5,1.8),
                                   (52.4,6.8,1.65),(55.5,8.3,.7),(57,9.2,0)],
             .72,168,{'prussian_blue':1.8,'carbon':2.7},8),
        mark('Far pectoral', [(8.55,-1.55,0),(10.25,-2.9,1.45),(13,-6.6,2.5),
                              (17.2,-9.6,1.65),(20.2,-10.7,0)],
             .70,178,{'prussian_blue':1.7,'carbon':2.6},9),
        mark('Near pectoral fan', [(9.5,1.55,0),(10.25,3.1,1.65),(11.9,6.6,3.15),
                                   (15.5,9.1,3.2),(18.6,10.6,1.4),(21.1,10.85,0)],
             .89,230,{'yellow_ochre':1.5,'prussian_blue':2.3,'carbon':3.0},10),
        mark('Ventral flick', [(25.5,2.2,0),(26.7,3.2,.85),(30.4,4.9,1.2),(34.2,5.1,0)],
             .46,75,{'prussian_blue':1.25,'yellow_ochre':.4},7),
    ]
    markings = [
        mark('Vermilion crown', [(1.9,-.2,0),(3.0,-.6,1.8),(4.6,-.7,4.1),(7.1,.3,4.6),
                                  (8.6,1.1,2.6),(10.,1.6,0)],
             .85,272,{'cadmium_red':32,'yellow_ochre':1.5},8),
        mark('Shoulder splash', [(14.5,2.3,0),(15.1,1.5,1.3),(16.3,-.55,3.1),
                                  (18.8,-.8,3.8),(21.4,-.75,2.65),(22.8,.4,0)],
             .71,235,{'cadmium_red':31,'yellow_ochre':1.2},8),
        stroke('Broken saddle', [(28.5,-.47,0),(29.35,-.55,.66),(30.75,-.56,1.6),
                                 (32.6,-.62,1.45),(34.65,-.73,.74),(36.2,-.91,0)],
               .57,98,{'cadmium_red':8.2,'yellow_ochre':.45},8,f,full=142),
        mark('Tail-root accent', [(41.,-.1,0),(42.1,.85,1.15),(43.6,1.0,1.1),(45.5,1.6,0)],
             .36,48,{'cadmium_red':7.6,'carbon':.8},5),
    ]
    return wash,markings


def cool_fish(f):
    def mark(name, path, sec, water, paint, transfer):
        return stroke(name,path,sec,water,paint,transfer,f)
    wash = [
        mark('Indigo body', [(0,0,0),(1.6,.5,2.35),(3.7,.1,4.4),(8,-.5,7.65),
                             (13,-.55,7.95),(19,.1,7.05),(27,.55,5.35),(34,.8,4.15),
                             (39,.55,2.6),(45,-.4,1.3),(48,-1.0,0)],
             2.08,1590,{'prussian_blue':37,'yellow_ochre':2.8,'carbon':15},32),
        mark('Indigo tail sweep', [(43,-.1,0),(45.2,-.6,1.3),(49,-3.5,2.6),
                                   (53.2,-6.4,2.45),(57,-7.8,1.2),(60,-8.1,0)],
             .88,204,{'prussian_blue':9.8,'yellow_ochre':.3,'carbon':1.3},10),
        mark('Short caudal sweep', [(44.2,-.2,0),(46.8,.1,1.35),(49.9,2.4,2.1),
                                    (53,5.5,1.8),(54.1,8,.9),(54.6,9.1,0)],
             .64,134,{'prussian_blue':5.3,'carbon':2.4},9),
        mark('Swept pectoral', [(8.1,-1.6,0),(9.8,-3.3,1.7),(12.6,-7.1,3.15),
                                (16.7,-9.15,2.55),(21,-9.5,.6),(22.4,-9.35,0)],
             .80,178,{'prussian_blue':4.4,'yellow_ochre':.85,'carbon':2.2},10),
        mark('Short pectoral', [(10.35,1.85,0),(12.75,3.75,1.8),(16.1,7,2.0),
                                (19.75,8.2,1.5),(22,8.1,0)],
             .59,140,{'prussian_blue':4.1,'carbon':1.25},9),
        mark('Small ventral fin', [(27.1,-1.6,0),(28.6,-3.0,1.0),(31.5,-4.9,1.2),(34.5,-5.4,0)],
             .46,74,{'prussian_blue':1.9},7),
    ]
    markings = [
        mark('Blue nape', [(3.6,.75,0),(5.35,.85,2.6),(8.5,.55,3.75),
                           (11.1,-.25,2.5),(12.8,-1.15,0)],
             .65,175,{'prussian_blue':11.7,'carbon':7.4},8),
        mark('Ochre flank', [(13.8,-2.3,0),(14.75,-1.6,1.6),(16.7,.2,2.75),
                             (18.1,1.55,2.35),(20.7,2.0,.8),(22.,1.9,0)],
             .66,162,{'yellow_ochre':34.0},8),
        mark('Indigo spine', [(23.5,1.5,0),(25.2,1,1.1),(28.9,.15,2.7),
                              (32.8,.4,2),(35.6,.9,.95),(38.6,.6,0)],
             .7,145,{'prussian_blue':11.,'carbon':7},9),
    ]
    return wash,markings


def ink(f, blue):
    def mark(name, path, sec, water, paint, transfer):
        return stroke(name,path,sec,water,paint,transfer,f)
    # Features go down one at a time, including the two separate pupil touches.
    strokes = []
    for side in (-1,1):
        # A turning dab seats the pupil in a short, lighter eye socket.
        rim = [(-1.6,side*1.70,0),(-1.1,side*2.1,.54),(-.51,side*2.23,.76),
               (.12,side*2.13,.54),(.65,side*1.88,0)]
        strokes.append(mark('Eye socket',rim,.37,16,{'yellow_ochre':6.3,'carbon':1.4},1.5))
        pupil = [(-.62,side*2.02,0),(-.48,side*2.18,.47),(-.66,side*2.34,.67),
                 (-1.03,side*2.23,.66),(-1.08,side*1.96,.54),(-.85,side*1.87,.53),
                 (-.57,side*1.99,0)]
        strokes.append(mark('Pupil touch',pupil,.37,7,{'carbon':5.4,'prussian_blue':.42},.55))
    side = -1 if blue else 1
    strokes += [
        mark('Gill hook',[(6.75,side*.85,0),(7.65,side*1.4,.46),(8.35,side*2.6,.70),
                          (8.22,side*3.6,.56),(7.78,side*4.1,0)],
             .43,17,{'carbon':6.7,'prussian_blue':.33},2.7),
        mark('Mouth and far barbel',[(-7.25,-side*1.9,0),(-6.1,-side*2.0,.36),
                                     (-4.80,-side*1.3,.44),(-4.1,-side*.82,.55),
                                     (-4.5,-side*.22,.66),(-4.66,side*.49,.46),(-4.2,side*.95,0)],
             .58,20,{'carbon':5.7,'yellow_ochre':.26},3.1),
        mark('Barbel',[(-3.5,side*.65,0),(-4.25,side*1.2,.36),(-5.5,side*1.9,.41),
                       (-6.9,side*2.1,.33),(-7.90,side*1.8,0)],
             .40,14,{'carbon':5.3},2.3),
        mark('Pectoral ray',[(11.25,side*4.3,0),(12.6,side*6.35,.56),(15.1,side*8.0,.57),
                             (18.2,side*9.0,.30),(19.6,side*9.2,0)],
             .43,16,{'carbon':4.2,'yellow_ochre':.22},4.2),
    ]
    if not blue:
        strokes.append(mark('Short dorsal stroke',[(14.1,.7,0),(16.8,.63,.65),(21.4,.4,.71),
                                                   (25.6,-.05,.38),(27.8,-.2,0)],
                            .68,28,{'carbon':6.1,'yellow_ochre':.45},6.5))
    return strokes


def composition():
    red = Fish((75,18.7),156,1.09,[0,0,.9,-1.35,-4.85,-3.6,.35,4.7,5.8])
    blue = Fish((51.8,54.3),-18,.98,[0,0,-.7,.45,3.75,4.0,.25,-5.8,-7.5])
    red_wash,red_mark = warm_fish(red)
    blue_wash,blue_mark = cool_fish(blue)
    current = [
        stroke('Current beyond red tail',[(8.5,39.2,0),(6.95,36.2,.6),(7.5,32.85,.8),
                                          (11.2,28.05,.68),(16.5,24.85,.32),(22,22.9,0)],
               1.0,85,{'prussian_blue':2.0,'yellow_ochre':.35},10.),
        stroke('Current near blue tail',[(118.4,33.7,0),(118.9,39.2,.51),(115.5,44.6,.69),
                                         (110.5,48.5,.59),(103.7,51.8,.37),(98.0,52.5,0)],
               1.0,84,{'prussian_blue':1.7,'yellow_ochre':.4},12.),
        stroke('Surface echo',[(114.3,48.2,0),(110.5,50.45,.40),(106.,52.45,.49),(101.4,53.85,0)],
               .54,28,{'prussian_blue':.64},7.),
    ]
    # Keep the pale fins in the same wash as each body. Recharge for the saturated
    # patches, then use a small brush for the eyes and calligraphic accents.
    return [red_wash, blue_wash, red_mark, blue_mark, ink(red,False), ink(blue,True), current[:1], current[1:]]
