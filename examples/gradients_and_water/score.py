# SPDX-License-Identifier: MPL-2.0
"""Finite brush loads for three brushed gradients on a 128 × 72 mm page."""

from examples.shared.strokes import stroke


def gradient_strokes():
    """Return one wet group per swatch, ordered from the top of the sheet."""
    blue = [
        stroke('Ultramarine to paper', [
            (20.0, 15.6, 0.), (21.8, 15.3, 4.4), (27.0, 15.1, 9.2),
            (40., 15.5, 9.9), (62., 15.4, 9.6), (82., 15.1, 9.3),
            (98., 15.5, 8.3), (106., 15.9, 6.5), (110., 16.0, 0.)],
            3.8, 4100., {'ultramarine': 172.}, 31.),
    ]
    sunrise = [
        stroke('Ochre wash', [
            (19.6, 35.5, 0.), (22.1, 35.4, 4.9), (26.9, 35.1, 9.5),
            (45., 35.0, 10.3), (65., 35.4, 9.7), (83., 34.8, 9.0),
            (99., 34.6, 8.3), (106., 34.9, 5.3), (110., 35.2, 0.)],
            3.6, 3900., {'yellow_ochre': 185.}, 33.),
        stroke('Carmin into wet ochre', [
            (108.3, 35.3, 0.), (106.7, 35.3, 4.1), (102.4, 35.4, 8.7),
            (88., 35.2, 9.4), (66., 35.6, 9.1), (46., 35.5, 8.7),
            (33., 35.1, 7.6), (26.5, 34.7, 4.2), (23.5, 34.8, 0.)],
            3.4, 2700., {'permanent_carmin': 83.}, 32.),
    ]
    violet = [
        stroke('Rose wash', [
            (19.8, 55.6, 0.), (22.0, 55.3, 5.0), (27.3, 54.8, 9.1),
            (43., 54.9, 10.2), (62., 55.3, 10.1), (83., 54.8, 9.6),
            (100., 54.6, 8.3), (106., 55.1, 5.8), (110., 55.4, 0.)],
            3.5, 3800., {'permanent_carmin': 131.}, 56.),
        stroke('Violet return', [
            (107.9, 54.5, 0.), (106.0, 54.9, 4.7), (101.8, 55.1, 8.7),
            (86., 54.9, 9.4), (65., 55.2, 9.3), (51., 55.4, 8.5),
            (40., 55.6, 7.8), (30.2, 55.6, 5.3), (24.7, 55.1, 0.)],
            3.35, 3000., {'ultramarine': 116., 'permanent_carmin': 31.}, 32.),
    ]
    return [blue, sunrise, violet]
