# SPDX-License-Identifier: MPL-2.0
"""Write the two 鳥啼歌 specimens with the finite reference brush and carbon ink."""
import argparse
from dataclasses import replace
import json
from pathlib import Path

import numpy as np
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path
from PIL import Image

from .brush_film import FPS, PAPER, WetGroup, export_film, place_stroke
from .koi_strokes import Stroke
from .paint_brush import footprint_mm
from .paint_optics import spectrum_srgb
from .paint_transport import Colourant
from .switchwater_movie import paper

HERE = Path(__file__).resolve().parent
STROKE_DATA = HERE / 'data' / 'torinaku' / 'strokes.json'
SIZE_MM = (117, 208)
PPM = 8
VERSES = {
    'mixed': ('鳥啼く声す 夢覚ませ', '見よ明け渡る 東を', '空色栄えて 沖つ辺に', '帆船群れゐぬ 靄の中'),
    'kana': ('とりなくこゑす ゆめさませ', 'みよあけわたる ひんかしを', 'そらいろはえて おきつへに', 'ほふねむれゐぬ もやのうち'),
}
# The stock strip ink contains 14.5% nonvolatile solids by mass (soot and binder).
SOLIDS_PER_WATER = .145 / (1. - .145)
INK = {'carbon': Colourant(capture_per_s=.45, release_per_s=.0004, passage=.17)}
CREDIT = ('Stroke paths © 2009/2010/2011 Ulrich Apel, KanjiVG (https://kanjivg.tagaini.net/). '
          'Adapted to simulated ink on paper. CC BY-SA 3.0 (https://creativecommons.org/licenses/by-sa/3.0/).')
# Entry, apex and departure as fractions of the directed KanjiVG path length.
# The る and ゑ reversals follow Yuasa's character demonstrations.
MOVEMENTS = {
    'kvg:0308b-s1': (('return', .07, .13, .20), ('return', .31, .38, .46)),
    'kvg:03091-s1': (('return', .035, .08, .13), ('return', .19, .24, .30),
                     ('return', .65, .71, .77)),
    'kvg:09ce5-s3': (('fold', .46, .64, .84),),
    'kvg:09ce5-s7': (('hook', .78, .93, 1.),),
    'kvg:0306e-s1': (('round', .37, .64, .90),),
}


def centreline(svg_path):
    """Sample the directed cubic centreline in its original 109-unit frame."""
    pen = RecordingPen()
    parse_path(svg_path, pen)
    parts = []
    for operation, points in pen.value:
        if operation == 'moveTo' and not parts:
            parts.append(np.asarray(points, float))
        elif operation == 'curveTo':
            a = parts[-1][-1]
            b, c, d = np.array(points)
            polygon_length = sum(np.linalg.norm(v) for v in (b-a, c-b, d-c))
            t = np.linspace(0., 1., max(3, int(np.ceil(polygon_length)) + 1))[1:, None]
            parts.append((1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d)
        elif operation != 'endPath':
            raise ValueError(f'Unexpected stroke operation {operation}')
    return np.concatenate(parts)


def gesture(path, cell_origin, em, nominal_width, water, capacity):
    """Fit pressure and pen timing to an ordered centreline, in mm and seconds."""
    xy = cell_origin + centreline(path['d'])*em/109.
    distances = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    length = distances[-1]
    arc = np.linspace(0., length, max(9, int(np.ceil(length/.12))+1))
    xy = np.column_stack([np.interp(arc, distances, col) for col in xy.T])
    tangent = np.gradient(xy, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]

    # Broader downward pulls, less pressure through a tight turn, and a brief lift.
    width = nominal_width*(.88 + .23*tangent[:, 1] + .09*np.sin(np.pi*arc/length))
    depth = (width + .16524925217401618) / 1.1645319534289584
    curvature = np.linalg.norm(np.gradient(tangent, arc, axis=0), axis=1)
    depth *= 1. - .28*np.minimum(1., .8*curvature)
    entry = np.minimum(1., arc/min(.40, length*.23))
    exit_ramp = np.minimum(1., (length-arc)/min(.75, length*.41))
    pressure = depth * np.sin(entry*np.pi/2) * np.sin(exit_ramp*np.pi/2)

    # Lead the ink centre slightly along the tangent to allow for the tuft's lag.
    _, offset, drag = footprint_mm(float(depth.mean()))
    xy += min(.35*(offset + .4*drag), .22*length)*tangent
    duration = .18 + length/39.
    progress = arc/length
    time = duration*(.75*progress + .25*(1.-np.cos(np.pi*progress))/2)
    points = tuple(map(tuple, np.column_stack((time, xy, pressure))))
    movements = tuple(dict(kind=kind, start_s=np.interp(start, progress, time),
                           at_s=np.interp(at, progress, time), end_s=np.interp(end, progress, time))
                      for kind, start, at, end in MOVEMENTS.get(path['id'], ()))
    return Stroke(path['id'], points, water, {'carbon': water*SOLIDS_PER_WATER}, 41., capacity,
                  movements=movements, turning_contact=bool(movements))


def characters(setting):
    """Place four verses top to bottom, starting with the rightmost column."""
    em, advance = (20.1, 19.4) if setting == 'mixed' else (15.9, 14.85)
    for col, verse in enumerate(VERSES[setting]):
        center = 97.1 - col*25.7
        top = 11.3
        for ch in verse:
            if ch == ' ':
                top += 4.3
                continue
            # Kana sit slightly smaller alongside their visually denser kanji.
            size = .92*em if setting == 'mixed' and ord(ch) < 0x3100 else em
            yield ch, np.array((center-size/2, top + (em-size)/2)), size
            top += advance


def glyph_strokes(ch, origin, em, paths):
    """Score the strokes for one character with its initial brush load."""
    capacity, remaining = 5100., 3670.
    nominal_width = em*(.067 if ord(ch) < 0x3100 else .065/(1. + .035*max(0, len(paths)-6)))
    return [gesture(p, origin, em, nominal_width, remaining, capacity) for p in paths]


def write_glyph(ch, origin, em, paths, ppm, backing, relief, display, emit):
    # Each character starts with a freshly loaded brush. Its strokes share that inventory.
    marks = glyph_strokes(ch, origin, em, paths)
    remaining = marks[0].water_ug
    patch = WetGroup(marks, ppm, backing, display, paper=PAPER, paints=INK, elevation_um=relief)
    water_total = 0.
    solids_total = 0.
    for mark in marks:
        mark = replace(mark, water_ug=remaining, pigment_ug={'carbon': remaining*SOLIDS_PER_WATER})
        water, solids = place_stroke(mark, patch, display, emit)
        water_total += water
        solids_total += solids.item()
        remaining -= water
        patch.advance(2/FPS)
        emit(display, 2)
    patch.dry(lambda *_: None, display)
    np.testing.assert_allclose((patch.sheet.supplied_water_ug, patch.sheet.supplied_pigment_ug.item()),
                               (water_total, solids_total), rtol=1.e-11)
    emit(display, 4)


def paint(setting, ppm, emit):
    paths = json.loads(STROKE_DATA.read_text())['characters']
    backing, relief = paper(ppm, size_mm=SIZE_MM)
    display = np.concatenate([spectrum_srgb(rows) for rows in np.array_split(backing, 32)])
    emit(display, FPS//2)
    for ch, origin, em in characters(setting):
        write_glyph(ch, origin, em, paths[ch], ppm, backing, relief, display, emit)
        print(ch, end='', flush=True)
    print(flush=True)
    emit(display, 2*FPS)
    return Image.fromarray(display)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('setting', choices=VERSES)
    cli.add_argument('--out', type=Path, default=HERE/'gallery')
    args = cli.parse_args()
    export_film(args.out, 'torinaku-'+args.setting, lambda ppm, emit: paint(args.setting, ppm, emit),
                ppm=PPM, size_mm=SIZE_MM, frame_size=(1080, 1920), attribution=CREDIT)
