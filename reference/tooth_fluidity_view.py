# SPDX-License-Identifier: MPL-2.0
"""Matched full sheets and magnified crossings for the tooth and surface flow trial."""
from PIL import Image, ImageDraw, ImageFont

from .crossed_strokes_view import GROUND, INK, MUTED, RULE


def grid_view(images, heights, factors, *, detail=False, highlight=(6.5, 1.)):
    """Compose dry RGB swatches. Each source spans the same 48 × 48 mm sheet."""
    if not len(images) or not len(factors) or len(images) != len(heights):
        raise ValueError('Expected one swatch row per height and one column per mobility')
    panels = [[item if isinstance(item, Image.Image) else Image.fromarray(item)
               for item in row] for row in images]
    if any(len(row) != len(factors) for row in panels):
        raise ValueError('Swatch count must match the number of mobility factors')
    side = panels[0][0].width
    if any(im.size != (side, side) or im.mode != 'RGB' for row in panels for im in row):
        raise ValueError('Expected equally sized square RGB swatches')
    ppm = side/48
    scale = side/480

    def px(value):
        return round(value*scale)

    def font(family, size):
        return ImageFont.truetype(family, px(size))

    title_font = font('DejaVuSerif.ttf', 55)
    number_font = font('DejaVuSerif.ttf', 36)
    label_font = font('DejaVuSans.ttf', 24)
    small_font = font('DejaVuSans.ttf', 20)

    # The same 24 × 14 mm detail includes the blue measurement strip, the
    # crossing and both edges of the yellow stroke. Enlarge each cell exactly 2×.
    crop = tuple(round(mm*ppm) for mm in (11, 17, 35, 31))
    panel_size = (2*(crop[2]-crop[0]), 2*(crop[3]-crop[1])) if detail else (side, side)
    pw, ph = panel_size
    margin, left, top = px(46), px(224), px(246)
    gap_x, gap_y = px(22), px(20)
    grid_w = len(factors)*pw + (len(factors)-1)*gap_x
    grid_h = len(heights)*ph + (len(heights)-1)*gap_y
    right = left + grid_w
    image = Image.new('RGB', (right+margin, top+grid_h+px(40)), GROUND)
    draw = ImageDraw.Draw(image)
    title = 'Paper tooth and paint flow' if not detail else 'Paper tooth and paint flow · crossing detail'
    draw.text((margin, px(80)), title, font=title_font, fill=INK, anchor='ls')
    subtitle = 'Dry ultramarine and lemon yellow'
    if highlight[0] in heights and highlight[1] in factors:
        note = ('Outline marks the earlier textured setting' if highlight == (6.5, 1.) else
                f'Outline marks {highlight[0]:g} µm at {highlight[1]:g}× flow')
        subtitle += '   ·   ' + note
    draw.text((margin, px(124)), subtitle, font=label_font, fill=MUTED, anchor='ls')

    bar_mm = 5 if detail else 10
    bar_length = round(bar_mm*ppm*(2 if detail else 1))
    bar_y = px(114)
    draw.text((right-bar_length-px(13), bar_y), f'{bar_mm} mm',
              font=small_font, fill=INK, anchor='rm')
    draw.line((right-bar_length, bar_y, right, bar_y), fill=INK, width=px(3))
    for x in (right-bar_length, right):
        draw.line((x, bar_y-px(5), x, bar_y+px(5)), fill=INK, width=px(2))

    label = 'Relative surface mobility'
    cx, cy = left+grid_w//2, px(163)
    half_label = round(draw.textlength(label, font=label_font)/2) + px(21)
    draw.line((left, cy, cx-half_label, cy), fill=RULE, width=px(2))
    draw.line((cx+half_label, cy, right, cy), fill=RULE, width=px(2))
    draw.text((cx, cy), label, font=label_font, fill=MUTED, anchor='mm')
    draw.text((margin, top-px(42)), 'Tooth height', font=label_font, fill=INK, anchor='ls')
    draw.text((margin, top-px(13)), 'nominal RMS', font=small_font, fill=MUTED, anchor='ls')
    for col, factor in enumerate(factors):
        x = left+col*(pw+gap_x)
        draw.text((x+pw//2, top-px(24)), f'{factor:g}×', font=number_font, fill=INK, anchor='ms')

    for row, (height, sources) in enumerate(zip(heights, panels)):
        y = top+row*(ph+gap_y)
        draw.text((margin, y+ph//2), f'{height:g} µm', font=number_font, fill=INK, anchor='lm')
        for col, (factor, source) in enumerate(zip(factors, sources)):
            x = left+col*(pw+gap_x)
            if (height, factor) == highlight:
                edge, line_colour = px(4), '#526869'
            else:
                edge, line_colour = max(1, px(1)), RULE
            draw.rectangle((x-edge, y-edge, x+pw+edge-1, y+ph+edge-1),
                           outline=line_colour, width=edge)
            if detail:
                source = source.crop(crop).resize(panel_size, Image.Resampling.NEAREST)
            image.paste(source, (x, y))
    return image
