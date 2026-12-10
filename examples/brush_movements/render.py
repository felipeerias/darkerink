# SPDX-License-Identifier: MPL-2.0
"""Render five brush gestures on the same paper in carbon ink and ultramarine."""
import argparse
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from examples.shared.brush_film import FPS, PAPER, export_film
from reference.paper.coldpress import coldpress_surface
from examples.shared.grain import _sample
from reference.optics.reflectance import render_srgb
from reference.painting import Painting
from examples.shared.materials import SOLIDS_PER_WATER


SIZE_MM = (28, 20)
PPM = 10
FRAME_SIZE = (1920, 1080)
PANEL_SIZE = (308, 220)
COLUMNS = (228, 564, 900, 1236, 1572)
ROWS = (303, 572)
DURATION = 3.
# The plate uses the same physical time and bounded water dose for each material.
TIMES = (*np.linspace(0., DURATION, round(DURATION*FPS)+1), 3.5, 4., 5., 7., 10., 15., 25., 40., 65., 100., 160.)
NCONTACT = round(DURATION*FPS)+1


@dataclass(frozen=True)
class Gesture:
    kind: str
    title: str
    instruction: str
    event: tuple
    points: tuple


GESTURES = (
    Gesture("fold", "Fold", "Pause at the corner", (.85, 1.5, 2.1), (
        (0, 4, 5, 0), (.24, 5.3, 5.4, 1.6), (.85, 13, 5.3, 1.75),
        (1.5, 21, 5.1, 1.75), (2.1, 21, 10., 1.65), (2.72, 21.2, 14.9, 1.5), (3, 21.2, 16, 0))),
    Gesture("return", "Return", "Reverse on the tip", (.72, 1.45, 2.16), (
        (0, 22.5, 3.5, 0), (.30, 20.6, 4.9, 1.5), (.72, 15.2, 8.3, 1.7),
        (1.45, 5.9, 14.1, 1.68), (2.16, 14.8, 11.7, 1.6), (2.77, 22, 9.5, 1.35), (3, 24., 8.9, 0))),
    Gesture("round", "Round turn", "Keep moving through the bend", (.78, 1.68, 2.53), (
        (0, 4.5, 5.1, 0), (.26, 6.6, 5.1, 1.5), (.78, 13.9, 5.1, 1.7),
        (1.08, 16.4, 5.5, 1.7), (1.37, 18.6, 6.7, 1.7), (1.68, 19.7, 8.9, 1.7),
        (1.98, 19.7, 11.3, 1.7), (2.26, 18.6, 13.4, 1.7), (2.53, 16.6, 14.8, 1.7),
        (2.78, 14.5, 15.4, 1.45), (3, 12.7, 15.5, 0))),
    Gesture("hook", "Hook", "Set the brush, then flick", (1.45, 2.04, 3.), (
        (0, 16.7, 3.5, 0), (.33, 17.3, 4.8, 1.6), (1.45, 17.3, 12.5, 1.85),
        (2.04, 17, 16.4, 1.86), (2.48, 14.3, 14.8, 1.55), (3, 10.2, 11.2, 0))),
    Gesture("press_lift", "Press and lift", "From tip to belly to tip", (.0, 1.52, 3.), (
        (0, 3.5, 14.7, 0), (.36, 6., 14.3, .42), (.8, 9.8, 13.0, 1.2),
        (1.52, 14.8, 10.1, 3.65), (2.11, 18.1, 7.8, 2.4), (2.65, 21.7, 5.9, .9), (3, 24.1, 5, 0))),
)
# The carbon ratio represents total soot and binder solids in the stock strip ink.
# Both kinetic presets are illustrative, as in the gallery's three-material comparison.
MATERIALS = (
    ('carbon', SOLIDS_PER_WATER, dict(capture_per_s=.45, release_per_s=.0004, passage=.17)),
    ('ultramarine', .038, dict(capture_per_s=.006, release_per_s=0., passage=.2)),
)


def make_scene(gesture, material, heights):
    name, ratio, kinetics = material
    water = 1050.
    start, apex, end = gesture.event
    return dict(version=1, size_mm=SIZE_MM, spacing_mm=1/PPM, step_s=1., brush_step_s=1/FPS,
                relief={'elevation_um': heights}, paper=asdict(PAPER), substrate_reflectance=.91,
                paints={name: kinetics}, observations_s=[0., TIMES[-1]],
                actions=[dict(kind='stroke', points=gesture.points, water_ug=water,
                              pigment_ug={name: ratio*water}, transfer_length_mm=14.,
                              turning_contact=True, movements=[
                                  dict(kind=gesture.kind, start_s=start, at_s=apex, end_s=end)])])


def simulate(gesture, material, heights):
    painting = Painting(make_scene(gesture, material, heights))
    brush = painting.brushes[0]
    blank = painting.image()
    samples = []
    widths = []
    for index, time in enumerate(TIMES):
        painting.advance_to(time)
        # Evaluate the regular spectral model on the cells containing paint.
        layers = painting.optical_layers(visible=True)
        selected = np.logical_or.reduce([np.any(layer>0., axis=0) for layer in layers])
        rgb = blank.copy()
        if selected.any():
            mixtures = [dict(zip(painting.names, layer[:, selected])) for layer in layers]
            rgb[selected] = render_srgb(mixtures, substrate=painting.substrate, mass_scale_ug_mm2=painting.optical_scale)
        samples.append(Image.fromarray(rgb).resize(PANEL_SIZE, Image.Resampling.LANCZOS))
        if index < NCONTACT:
            footprint = brush.contact_footprint
            widths.append(footprint[2] if footprint is not None else 0.)
    observation = painting.observe()
    np.testing.assert_array_equal(rgb, painting.image())
    np.testing.assert_allclose([observation['water_error_ug'], *observation['pigment_error_ug']], 0., atol=1.e-8)
    np.testing.assert_allclose(observation['supplied_water_ug']+brush.remaining_water_ug, 1050., atol=1.e-8)
    supplies = observation['supplied_pigment_ug']
    assert supplies[0] > 0.
    np.testing.assert_allclose(supplies+brush.remaining_pigment_ug, [1050.*material[1]], atol=1.e-8)
    np.testing.assert_allclose(observation['deposited_ug'], supplies, atol=1.e-8)
    if observation['surface_water_ug'] or observation['pore_water_ug']:
        raise ArithmeticError(f'{gesture.title} with {material[0]} is still wet at the closing frame')
    print(f'{gesture.kind} / {material[0]}: {observation["supplied_water_ug"]:.3f} µg water, '
          f'{supplies[0]:.3f} µg solids; maximum contact width {max(widths):.3f} mm', flush=True)
    return samples, np.array(widths), observation['supplied_water_ug']


def layout():
    paper, ink, secondary, stroke = '#f6f4ed', '#222c31', '#526064', '#c5c9c3'
    template = Image.new('RGB', FRAME_SIZE, paper)
    draw = ImageDraw.Draw(template)
    title = ImageFont.truetype('STIXTwoText-Regular.ttf', 78)
    heading = ImageFont.truetype('STIXTwoText-Medium.ttf', 38)
    regular = ImageFont.truetype('DejaVuSans.ttf', 20)
    small = ImageFont.truetype('DejaVuSans.ttf', 18)
    draw.text((50, 37), 'Five brush movements', font=title, fill=ink)
    draw.text((54, 146), 'Two painting materials follow the same timed gestures on matching paper.',
              font=regular, fill=secondary)
    draw.line((53, 203, 1881, 203), fill=stroke, width=2)
    for x, gesture in zip(COLUMNS, GESTURES):
        draw.text((x, 224), gesture.title, font=heading, fill=ink)
        draw.text((x, 275), gesture.instruction, font=small, fill=secondary)
    for y, medium, family, colour in [(ROWS[0], 'Carbon', 'ink', '#353936'),
                                       (ROWS[1], 'Ultramarine', 'watercolour', '#33538b')]:
        draw.line((55, y+65, 88, y+65), fill=colour, width=4)
        draw.text((53, y+78), medium, font=ImageFont.truetype('STIXTwoText-Medium.ttf', 29), fill=ink)
        draw.text((55, y+123), family, font=regular, fill=secondary)
    draw.text((54, 859), 'Contact width', font=regular, fill=ink)
    draw.text((55, 888), 'mm', font=small, fill=secondary)
    for width in (0, 2, 4):
        y = 924 - 15*width
        draw.text((209, y), str(width), font=small, fill=secondary, anchor='rm')
        for x in COLUMNS:
            draw.line((x+16, y, x+PANEL_SIZE[0]-16, y), fill='#e0e1d9', width=1)
    draw.line((52, 975, 1881, 975), fill=stroke, width=2)
    draw.text((54, 1002), 'Each stroke takes 3 s. Drying is accelerated after lift.', font=small, fill=secondary)
    draw.line((1732, 1020, 1787, 1020), fill=ink, width=3)
    draw.text((1800, 1007), '5 mm', font=small, fill=ink)
    return template


def contact_trace(draw, x, widths, count):
    left, right, base = x+16, x+PANEL_SIZE[0]-16, 924
    draw.line((left, base, right, base), fill='#b7beb9', width=1)
    if count < 2:
        return
    points = [(left+(right-left)*i/(NCONTACT-1), base-15*w) for i, w in enumerate(widths[:count])]
    draw.line(points, fill='#536f6a', width=3)
    if count < NCONTACT:
        px, py = points[-1]
        draw.ellipse((px-3, py-3, px+3, py+3), fill='#355653')


def paint(_ppm, emit):
    relief = _sample(coldpress_surface(*SIZE_MM, seed=31), SIZE_MM[1]*PPM, SIZE_MM[0]*PPM).astype(float)
    heights = ((relief-relief.mean())*(.5/relief.std())).tolist()
    sheet = layout()
    # All panels have the same substrate, so one unpainted RGB value fills them initially.
    blank = Painting(make_scene(GESTURES[0], MATERIALS[0], heights)).image()[0, 0]
    for x in COLUMNS:
        for y in ROWS:
            sheet.paste(tuple(map(int, blank)), (x, y, x+PANEL_SIZE[0], y+PANEL_SIZE[1]))
    emit(np.asarray(sheet), FPS//2)
    for x, gesture in zip(COLUMNS, GESTURES):
        carbon, carbon_width, carbon_water = simulate(gesture, MATERIALS[0], heights)
        blue, blue_width, blue_water = simulate(gesture, MATERIALS[1], heights)
        np.testing.assert_array_equal(carbon_width, blue_width)
        np.testing.assert_allclose(carbon_water, blue_water, atol=1.e-8)
        for i, (ink, watercolour) in enumerate(zip(carbon, blue)):
            current = sheet.copy()
            current.paste(ink, (x, ROWS[0]))
            current.paste(watercolour, (x, ROWS[1]))
            contact_trace(ImageDraw.Draw(current), x, carbon_width, min(i+1, NCONTACT))
            emit(np.asarray(current), 1 if i < NCONTACT else 2)
        sheet = current
    emit(np.asarray(sheet), 2*FPS)
    return sheet


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    export_film(parser.parse_args().out, 'brush-movements', paint, ppm=1, size_mm=FRAME_SIZE, frame_size=FRAME_SIZE)
