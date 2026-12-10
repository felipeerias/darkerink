# SPDX-License-Identifier: MPL-2.0
"""Compare brush transfer with the dried ink at three turns in the 鳥啼歌 films."""
from dataclasses import replace
import argparse
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

from examples.shared.brush_film import FPS, PAPER, WetGroup, place_stroke
from reference.optics.reflectance import dry_spectrum, spectrum_srgb
from .render import CREDIT, HERE, INK, PPM, SIZE_MM, SOLIDS_PER_WATER, STROKE_DATA, characters, glyph_strokes, paper

# Stroke number and turn in the ordered SVG centreline (109 units per em).
CASES = [('kana', 'ゑ', 1, (30.7, 57.7)), ('kana', 'る', 1, (27.4, 63.9)),
         ('mixed', '鳥', 3, (69.4, 23.7))]


def ease_pressure(mark, turn):
    """Approach the selected bend on a smaller contact area, keeping the pen down."""
    points = np.array(mark.points)
    xy = points[:, 1:3]
    at = np.argmin(np.linalg.norm(xy - turn, axis=1))
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    # A smooth approach and recovery over a few mm of travel.
    points[:, 3] *= 1. - .62*np.exp(-.5*((arc-arc[at])/1.65)**2)
    return replace(mark, points=tuple(map(tuple, points)))


def replay(marks, backing, relief):
    background = backing.copy()
    dry = spectrum_srgb(background)
    patch = WetGroup(marks, PPM, background, dry, paper=PAPER, paints=INK, elevation_um=relief, full_sheet=True)
    fresh = np.zeros(relief.shape)
    remaining = marks[0].water_ug
    for mark in marks:
        mark = replace(mark, water_ug=remaining, pigment_ug={'carbon':remaining*SOLIDS_PER_WATER})
        direct_brush = patch.brush(mark)
        _, direct = direct_brush.advance_to(direct_brush.end_s)
        fresh += direct[0]
        water, _ = place_stroke(mark, patch, dry, lambda *_: None)
        remaining -= water
        patch.advance(2/FPS)
    patch.dry(lambda *_: None, dry)
    np.testing.assert_allclose(fresh.sum(), patch.sheet.deposited.sum(), rtol=1.e-11)
    at_contact = spectrum_srgb(dry_spectrum({'carbon':fresh}, substrate=backing))
    return at_contact, dry


def turn_views(case, data, backing, relief, movements=False):
    setting, char, stroke, relative_turn = case
    origin, em = next((o, s) for ch, o, s in characters(setting) if ch == char)
    # Align a local patch to the original grid with room for all of the brush sweep.
    low = np.floor((origin-6.)*PPM).astype(int)
    high = np.ceil((origin+em+6.)*PPM).astype(int)
    region = np.s_[low[1]:high[1], low[0]:high[0]]
    local = origin-low/PPM
    scored = glyph_strokes(char, local, em, data[char])
    marks = [replace(m, movements=(), turning_contact=False) for m in scored]
    turn = local + np.array(relative_turn)*em/109.
    at_contact, dry = replay(marks, backing[region], relief[region])
    if movements:
        compact = [replace(m, movements=()) for m in scored]
        _, geometry = replay(compact, backing[region], relief[region])
        _, final = replay(scored, backing[region], relief[region])
        panels = (dry, geometry, final)
    else:
        marks[stroke-1] = ease_pressure(marks[stroke-1], turn)
        _, eased = replay(marks, backing[region], relief[region])
        panels = (at_contact, dry, eased)

    # Use identical square crops of 5 mm and a fixed visible-grey interval.
    x, y = np.rint(turn*PPM).astype(int)
    half = round(2.5*PPM)
    box = (x-half, y-half, x+half, y+half)
    crop = np.s_[y-half:y+half, x-half:x+half]
    before = at_contact[crop].astype(float).mean(axis=2)
    after = dry[crop].astype(float).mean(axis=2)
    grey = (after >= 130) & (after <= 220)
    assert grey.any()
    print(f'{char}: {np.sum(grey & (before <= 230))}/{grey.sum()} dry grey cells already visibly inked; '
          f'median absolute change {np.median(np.abs(before[grey] - after[grey])):.1f}/255.')
    return Image.fromarray(dry), box, [Image.fromarray(im[crop]) for im in panels]


def draw_comparison(out, movements=False):
    backing, relief = paper(PPM, size_mm=SIZE_MM)
    paths = json.loads(STROKE_DATA.read_text())['characters']
    tile = 204
    xs = [194, 423, 652]
    result = Image.new('RGB', (880, 765), '#f8f6ef')
    draw = ImageDraw.Draw(result)
    title = ImageFont.truetype('DejaVuSans.ttf', 23)
    label = ImageFont.truetype('DejaVuSans.ttf', 16)
    heading = 'Brush contact and hand movement at a turn' if movements else 'Where the grey at a brush turn comes from'
    labels = (['Turn on sheet', 'Original brush', 'Changing footprint', 'Footprint + gesture']
              if movements else ['Turn on sheet', 'Brush contact only', 'After drying', 'Lighter turn, dried'])
    draw.text((22, 16), heading, font=title, fill='#272926')
    for x, caption in zip([22, *xs], labels):
        draw.text((x, 63), caption, font=label, fill='#363936')
    for row, case in enumerate(CASES):
        native, box, crops = turn_views(case, paths, backing, relief, movements)
        y = 94 + row*218
        indicator = ImageDraw.Draw(native)
        indicator.rectangle(box, outline='#b15236', width=2)
        native.thumbnail((155, tile), Image.Resampling.LANCZOS)
        result.paste(native, (20, y+(tile-native.height)//2))
        for x, im in zip(xs, crops):
            result.paste(im.resize((tile, tile), Image.Resampling.NEAREST), (x, y))
    note = ('Each 5 mm square shows dry ink. The two kana retrace the line. The kanji pauses and presses.'
            if movements else 'Each detail shows the same 5 mm square. Only the final column changes brush pressure.')
    draw.text((22, 738), note, font=label, fill='#414441')
    info = PngImagePlugin.PngInfo()
    info.add_itxt('Copyright', CREDIT)
    result.save(out, pnginfo=info)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--movements', action='store_true')
    selected = parser.parse_args().movements
    name = 'torinaku-turns.png' if selected else 'torinaku-corners.png'
    draw_comparison(HERE/name, selected)
