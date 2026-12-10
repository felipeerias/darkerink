# SPDX-License-Identifier: MPL-2.0
"""Moving-brush exchange experiment, isolated from lateral flow and binding."""
from math import expm1

import numpy as np

from reference.brush.contact import _contacts, _contact_weights, _path_knots
from reference.transport.sheet import Colourant, PaintSheet, Paper


def crossing(spacing=.25, *, pickup_per_s=1., film_scale_um=10., bound=False, subdivisions=1):
    """Move an initially red brush across a blue stripe and onto clear paper."""
    shape = (round(12 / spacing), round(48 / spacing))
    sheet = PaintSheet(shape, spacing_mm=spacing, paper=Paper(),
                       colourants=(Colourant(), Colourant()))
    x = (np.arange(shape[1]) + .5) * spacing
    stripe = np.broadcast_to((x >= 8.) & (x < 16.), shape)
    initial_blue = 2. * stripe
    sheet.add(water=20. * stripe)
    sheet.add(pigment=np.stack([initial_blue, np.zeros_like(initial_blue)]),
              layer="deposit" if bound else "surface")
    capacity = 200.
    water = 60.
    pigment = np.array([0., 3.])
    initial_water = sheet.supplied_water_ug + water
    initial_mass = sheet.supplied_pigment_ug + pigment
    area = spacing**2
    path = _path_knots([[0., 4., 6., 3.], [4., 44., 6., 3.]])
    max_fill = water / capacity
    for contact in _contacts(path, spacing, transfer_length=14., dwell_speed=0.):
        active = _contact_weights(contact, shape, spacing, None, None, 1.)
        if active is None:
            continue
        region, weights = active
        share = weights.sum()
        density = weights / (area * share)
        dt = (contact.end - contact.start) / subdivisions
        for _ in range(subdivisions):
            # Simultaneous exchange: both demands use the old reservoirs. A
            # species taken up here can enter the sheet at a later substep.
            out_fraction = -expm1(-contact.release_per_s * share * dt)
            water_out, mass_out = water * out_fraction, pigment * out_fraction
            demand = np.zeros(shape)
            film = sheet.surface_water[region]
            # Finite access to a thinning film at an assumed depth scale.
            available = film / (film + film_scale_um)
            demand[region] = (capacity-water) * -expm1(-pickup_per_s * share * dt) * density * available
            picked_water, picked_mass = sheet.lift(demand)
            deposit = np.zeros(shape)
            deposit[region] = density
            sheet.add(water=water_out * deposit, pigment=mass_out[:, None, None] * deposit)
            water += area * picked_water.sum() - water_out
            pigment += area * picked_mass.sum(axis=(1, 2)) - mass_out
            max_fill = max(max_fill, water / capacity)
    blue = sheet.surface_pigment[0]
    final_mass = (sheet.surface_pigment + sheet.deposited).sum(axis=(1, 2)) * area + pigment
    return {"blue_beyond_20mm_ug": float(blue[:, x >= 20.].sum() * area),
            "blue_left_in_brush_ug": float(pigment[0]), "max_fill_fraction": float(max_fill),
            "water_error_ug": float(sheet.surface_water.sum() * area + water - initial_water),
            "max_pigment_error_ug": float(max(abs(final_mass-initial_mass)))}


if __name__ == "__main__":
    for label, options in (("wet", {}), ("no pickup", {"pickup_per_s": 0.}),
                           ("bound", {"bound": True}), ("half cell", {"spacing": .125}),
                           ("half interval", {"subdivisions": 2}),
                           ("half pickup rate", {"pickup_per_s": .5}),
                           ("double pickup rate", {"pickup_per_s": 2.}),
                           ("half film scale", {"film_scale_um": 5.}),
                           ("double film scale", {"film_scale_um": 20.})):
        print(label, crossing(**options))
