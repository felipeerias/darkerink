# SPDX-License-Identifier: MPL-2.0
"""Comparison plates for dry crossed strokes and their sampled paper topographies."""
import numpy as np
from PIL import Image, ImageDraw

from .crossed_strokes_view import GROUND, INK, MUTED, RULE, _border, _font


MARGIN = 40
LEFT = 244
TOP = 185
GAP = 20
SIZE = (480, 280)
# Same 24 × 14 mm window as the preceding crossed-stroke detail grids.
CROSSING = (11, 17, 35, 31)
DETAIL = (17, 20.5, 29, 27.5)


def _plate(labels, title, subtitle, height):
    xs = [LEFT + col*(SIZE[0]+GAP) for col in range(len(labels))]
    image = Image.new('RGB', (xs[-1]+SIZE[0]+MARGIN, height), GROUND)
    draw = ImageDraw.Draw(image)
    draw.text((MARGIN, 66), title, font=_font('DejaVuSerif.ttf', 49), fill=INK, anchor='ls')
    draw.text((MARGIN, 111), subtitle, font=_font('DejaVuSans.ttf', 24), fill=MUTED, anchor='ls')
    for x, label in zip(xs, labels):
        draw.text((x+SIZE[0]//2, TOP-19), label, font=_font('DejaVuSerif.ttf', 31),
                  fill=INK, anchor='ms')
    return image, draw, xs


def _crop(box, ppm):
    return tuple(round(v*ppm) for v in box)


def _bar(draw, x, y, length_mm, pixels_per_mm):
    length = round(length_mm*pixels_per_mm)
    draw.line((x, y, x+length, y), fill=INK, width=3)
    for edge in (x, x+length):
        draw.line((edge, y-5, edge, y+5), fill=INK, width=2)
    draw.text((x+length+10, y), f'{length_mm:g} mm', font=_font('DejaVuSans.ttf', 19),
              fill=MUTED, anchor='lm')


def _paste(image, draw, panel, x, y):
    _border(draw, x, y, SIZE)
    image.paste(panel.resize(SIZE, Image.Resampling.NEAREST), (x, y))


def paint_grid(images, labels, nominal_heights, sampled_heights):
    """Show the same dry 24 × 14 mm detail on each 48 mm square sheet."""
    if not len(labels) or not len(images) or any(len(row) != len(labels) for row in images):
        raise ValueError('Expected one column per paper surface')
    if len(images) != len(nominal_heights) or len(images) != len(sampled_heights):
        raise ValueError('Expected one nominal and one sampled height per row')
    height = TOP+len(images)*(SIZE[1]+GAP)-GAP+MARGIN
    image, draw, xs = _plate(labels, 'Crossed strokes on paper grain',
                             'Dry ultramarine and lemon yellow   ·   '
                             '0.25× surface mobility   ·   24 × 14 mm detail', height)
    draw.text((MARGIN, TOP-19), 'Nominal RMS tooth', font=_font('DejaVuSans.ttf', 21),
              fill=MUTED, anchor='ls')
    _bar(draw, xs[-1]+SIZE[0]-180, 105, 5, SIZE[0]/24)
    for row, (panels, nominal, sampled) in enumerate(zip(images, nominal_heights, sampled_heights)):
        y = TOP+row*(SIZE[1]+GAP)
        draw.text((MARGIN, y+SIZE[1]//2-6), f'{nominal:g} µm', font=_font('DejaVuSerif.ttf', 36),
                  fill=INK, anchor='ls')
        draw.text((MARGIN, y+SIZE[1]//2+25), f'{sampled:.3g} µm sampled',
                  font=_font('DejaVuSans.ttf', 19), fill=MUTED, anchor='ls')
        for x, data in zip(xs, panels):
            panel = data if isinstance(data, Image.Image) else Image.fromarray(data)
            if panel.mode != 'RGB' or panel.width != panel.height:
                raise ValueError('Expected square RGB sheets')
            _paste(image, draw, panel.crop(_crop(CROSSING, panel.width/48)), x, y)
    return image


def _ramp(values, limit, stops):
    """Colourise a signed field with a shared linear scale and saturated tails."""
    levels = np.linspace(-limit, limit, len(stops))
    rgb = np.stack([np.interp(values, levels, channel) for channel in zip(*stops)], axis=-1)
    return Image.fromarray(np.rint(rgb).astype(np.uint8))


def _map_key(image, draw, y, title, limit, unit, stops, mm_width, bar_mm):
    # Scale limits and scale bars sit outside the swatches, preserving the data.
    font = _font('DejaVuSans.ttf', 20)
    draw.text((MARGIN, y+65), title, font=_font('DejaVuSerif.ttf', 26), fill=INK, anchor='ls')
    draw.text((MARGIN, y+98), f'{mm_width:g} × {mm_width*7/12:g} mm', font=font, fill=MUTED, anchor='ls')
    width = LEFT-MARGIN-48
    grad = np.linspace(-limit, limit, width)[None, :]
    image.paste(_ramp(grad, limit, stops).resize((width, 12)), (MARGIN, y+126))
    draw.text((MARGIN, y+165), f'−{limit:.2g}', font=font, fill=MUTED, anchor='ls')
    draw.text((MARGIN+width, y+165), f'+{limit:.2g} {unit}', font=font, fill=MUTED, anchor='rs')
    _bar(draw, MARGIN, y+208, bar_mm, SIZE[0]/mm_width)


def paper_grid(unit_beds, labels, ppm, reference_sq_um):
    """Show common-scale height, directional slope and a transect through each surface."""
    if len(unit_beds) != len(labels) or not len(labels) or ppm <= 0 or reference_sq_um <= 0:
        raise ValueError('Expected one unit-RMS sheet per label and positive scales')
    beds = [np.asarray(bed, dtype=float)*reference_sq_um for bed in unit_beds]
    side = round(48*ppm)
    if any(bed.shape != (side, side) or not np.isfinite(bed).all() for bed in beds):
        raise ValueError('Expected finite height maps covering 48 × 48 mm')
    x0, y0, x1, y1 = _crop(CROSSING, ppm)
    sx0, sy0, sx1, sy1 = _crop(DETAIL, ppm)
    centre_row = round(24*ppm)
    slopes, traces = [], []
    for bed in beds:
        # Positive values rise toward the bottom-right (45° in page coordinates).
        dy, dx = np.gradient(bed, 1000/ppm)
        slopes.append((dx+dy)[sy0:sy1, sx0:sx1]*(100/np.sqrt(2.)))
        traces.append(bed[centre_row, x0:x1])
    height_limit = 3*reference_sq_um
    # One display limit per observable, shared across all columns.
    slope_limit = max(.01, float(f'{np.percentile(np.abs(slopes), 99):.2g}'))
    trace_limit = reference_sq_um*max(1, np.ceil(np.max(np.abs(traces))/reference_sq_um))
    relief_colours = ((49, 91, 111), (141, 181, 194), (243, 241, 228),
                      (204, 173, 130), (130, 84, 50))
    slope_colours = ((62, 67, 65), (185, 185, 179), (250, 249, 241))

    detail_y = TOP+SIZE[1]+32
    plot_y = detail_y+SIZE[1]+32
    plot_h = 155
    image, draw, xs = _plate(labels, 'Paper grain and fibre relief',
                             f'All surfaces at {reference_sq_um:.3g} µm sampled RMS height'
                             '   ·   Slope along the upper-left to lower-right diagonal',
                             plot_y+plot_h+96)
    _map_key(image, draw, TOP, 'Height', height_limit, 'µm', relief_colours, 24, 5)
    _map_key(image, draw, detail_y, 'Slope detail', slope_limit, '%', slope_colours, 12, 2)
    draw.text((MARGIN, plot_y+35), 'Cross-section', font=_font('DejaVuSerif.ttf', 26),
              fill=INK, anchor='ls')
    draw.text((MARGIN, plot_y+67), f'y = {(centre_row+.5)/ppm:g} mm',
              font=_font('DejaVuSans.ttf', 19), fill=MUTED, anchor='ls')
    draw.text((MARGIN, plot_y+101), 'Height (µm)', font=_font('DejaVuSans.ttf', 19),
              fill=MUTED, anchor='ls')
    for x, bed, slope, trace in zip(xs, beds, slopes, traces):
        _paste(image, draw, _ramp(bed[y0:y1, x0:x1], height_limit, relief_colours), x, TOP)
        _paste(image, draw, _ramp(slope, slope_limit, slope_colours), x, detail_y)
        # Small marks at either edge locate the section without covering the map.
        mark_y = TOP+round((centre_row+.5-y0)*SIZE[1]/(y1-y0))
        for end in (x, x+SIZE[0]):
            draw.line((end-4, mark_y, end+4, mark_y), fill=INK, width=2)
        draw.rectangle((x, plot_y, x+SIZE[0], plot_y+plot_h), fill='#faf9f5', outline=RULE)
        middle = plot_y+plot_h/2
        draw.line((x, middle, x+SIZE[0], middle), fill=RULE)
        px = x+(np.arange(len(trace))+.5)*SIZE[0]/len(trace)
        py = middle-trace*(plot_h/2)/trace_limit
        draw.line(list(zip(px, py)), fill='#4b5b56', width=3)
        for distance in (0, 6, 12, 18, 24):
            tick = x+distance*SIZE[0]/24
            draw.line((tick, plot_y+plot_h, tick, plot_y+plot_h+5), fill=MUTED)
            anchor = 'ls' if distance == 0 else 'rs' if distance == 24 else 'ms'
            draw.text((tick, plot_y+plot_h+28), str(distance), font=_font('DejaVuSans.ttf', 18),
                      fill=MUTED, anchor=anchor)
    for fraction, value in ((0, trace_limit), (.5, 0.), (1., -trace_limit)):
        draw.text((LEFT-11, plot_y+fraction*plot_h), f'{value:.2g}', font=_font('DejaVuSans.ttf', 17),
                  fill=MUTED, anchor='rm')
    draw.text(((xs[0]+xs[-1]+SIZE[0])/2, plot_y+plot_h+65), 'Distance along cross-section (mm)',
              font=_font('DejaVuSans.ttf', 21), fill=MUTED, anchor='ms')
    return image
