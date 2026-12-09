# SPDX-License-Identifier: MPL-2.0
"""Matched native-resolution and magnified views of the two crossing strokes."""
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont


FRAME = (1920, 1080)
PANEL = (720, 720)
PAPER_X = (180, 1020)
PAPER_Y = 70
DETAIL_Y = 803
DETAIL_BOX = (120, 280, 600, 440)  # 32 × 10⅔ mm at 15 cells/mm.
DETAIL_SIZE = (720, 240)
CONTROL_BOX = (195, 261, 525, 459)  # 22 × 13.2 mm.
CONTROL_SIZE = (660, 396)
GROUND = '#f2f2ef'
INK = '#242724'
MUTED = '#515650'
RULE = '#c9cbc5'


@lru_cache(maxsize=None)
def _font(face, size):
    return ImageFont.truetype(face, size)


def _panel(source):
    image = source if isinstance(source, Image.Image) else Image.fromarray(source)
    if image.size != PANEL or image.mode != 'RGB':
        raise ValueError('Expected a 720 × 720 RGB paper panel')
    return image


def _border(draw, x, y, size):
    width, height = size
    draw.rectangle((x-1, y-1, x+width, y+height), outline=RULE)


@lru_cache(maxsize=1)
def _comparison_template():
    image = Image.new('RGB', FRAME, GROUND)
    draw = ImageDraw.Draw(image)
    for x, heading in zip(PAPER_X, ('Flat white paper', 'Textured white paper')):
        draw.text((x, 51), heading, font=_font('DejaVuSerif.ttf', 37), fill=INK, anchor='ls')
        _border(draw, x, PAPER_Y, PANEL)
        _border(draw, x, DETAIL_Y, DETAIL_SIZE)
    draw.text((PAPER_X[0], 1069), 'Crossing detail · 1.5×', font=_font('DejaVuSans.ttf', 21),
              fill=MUTED, anchor='ls')
    return image


def comparison_view(left, right, phase, time_s, *, clean=None):
    """Compose the frame. Optional clean panels keep brush overlays out of the detail."""
    image = _comparison_template().copy()
    panels = (_panel(left), _panel(right))
    details = panels if clean is None else tuple(_panel(item) for item in clean)
    for x, full, detail in zip(PAPER_X, panels, details, strict=True):
        image.paste(full, (x, PAPER_Y))
        # Preserve the sampled colours when enlarging. The main view is pasted 1:1.
        closeup = detail.crop(DETAIL_BOX).resize(DETAIL_SIZE, Image.Resampling.NEAREST)
        image.paste(closeup, (x, DETAIL_Y))
    status = phase if time_s is None else f'{phase}   ·   {time_s:.1f} s'
    ImageDraw.Draw(image).text((PAPER_X[1]+PANEL[0], 1069), status, anchor='rs',
                               fill=INK, font=_font('DejaVuSans.ttf', 21))
    return image


def control_view(flat_on_flat, flat_on_grain, relief_on_flat, relief_on_grain):
    """Show the same central crop for each transport field and optical backing."""
    image = Image.new('RGB', FRAME, GROUND)
    draw = ImageDraw.Draw(image)
    xs = (390, 1110)
    ys = (156, 589)
    draw.text((80, 68), 'Dry crossing', font=_font('DejaVuSerif.ttf', 43), fill=INK, anchor='ls')
    draw.text((xs[0], 68), 'Visible paper', font=_font('DejaVuSans.ttf', 23), fill=MUTED, anchor='ls')
    for x, title in zip(xs, ('Uniform white', 'Paper grain')):
        draw.text((x, 127), title, font=_font('DejaVuSerif.ttf', 34), fill=INK, anchor='ls')
    draw.text((80, ys[0]+10), 'Water transport', font=_font('DejaVuSans.ttf', 23),
              fill=MUTED, anchor='ls')
    rows = ((flat_on_flat, flat_on_grain), (relief_on_flat, relief_on_grain))
    for y, title, sources in zip(ys, ('Level surface', 'Surface relief'), rows):
        draw.text((80, y+CONTROL_SIZE[1]//2), title, font=_font('DejaVuSerif.ttf', 31),
                  fill=INK, anchor='lm')
        for x, source in zip(xs, sources):
            _border(draw, x, y, CONTROL_SIZE)
            detail = _panel(source).crop(CONTROL_BOX).resize(CONTROL_SIZE, Image.Resampling.NEAREST)
            image.paste(detail, (x,y))
    draw.text((xs[0], 1036), 'Same 22 × 13.2 mm area in every view', fill=MUTED,
              font=_font('DejaVuSans.ttf', 21), anchor='ls')
    x, y = xs[1]+CONTROL_SIZE[0], 1028
    # The 2× detail has 30 output pixels per millimetre.
    draw.line((x-150, y, x, y), fill=INK, width=3)
    for end in (x-150, x):
        draw.line((end, y-5, end, y+5), fill=INK, width=2)
    draw.text((x-165, y), '5 mm', fill=INK, font=_font('DejaVuSans.ttf', 21), anchor='rm')
    return image
