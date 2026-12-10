# SPDX-License-Identifier: MPL-2.0
"""A well-mixed column with simultaneous infiltration, filtration and evaporation."""
from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from reference.transport.sheet import Colourant, PaintSheet, Paper


@dataclass(frozen=True)
class Column:
    capacity: float = 20.
    film: float = 8.
    pore: float = 4.
    infiltration: float = .35
    evaporation: float = .7
    # The tracer travels with water; the second species is filtered and binds.
    loads: tuple = (.8, .5)
    passage: tuple = (1., .25)
    capture: tuple = (0., .12)


FIELDS = ('film', 'pore', 'tracer_surface', 'colour_surface', 'tracer_pore', 'colour_pore',
          'tracer_deposited', 'colour_deposited', 'tracer_bound_from_pore', 'colour_bound_from_pore')
TIMES = (0., 2., 4., 6., 8., 14., 30., 60.)


def continuous(column, times=TIMES):
    """Integrate the simultaneous local equations until the film vanishes."""
    load = np.array(column.loads)
    passage = np.array(column.passage)
    capture = np.array(column.capture)

    def rate(t, state):
        h, w = state[:2]
        ms, mp = state[2:4], state[4:6]
        exchange = column.infiltration * (1. - w / column.capacity)
        return np.r_[-exchange*h-column.evaporation, exchange*h,
                     -(exchange+capture)*ms, passage*exchange*ms-capture*mp, capture*mp]

    def empty_film(t, state):
        return state[0]

    empty_film.terminal = True
    initial = np.r_[column.film, column.pore, load, np.zeros(4)]
    sol = solve_ivp(rate, (0., (column.film+1.)/column.evaporation), initial,
                    events=empty_film, dense_output=True, rtol=2.e-12, atol=1.e-14, method='DOP853')
    if not sol.success or not len(sol.t_events[0]):
        raise ArithmeticError('Surface drying event missing from independent column solve')
    surface_end = sol.t_events[0][0]
    at_end = sol.y_events[0][0]
    pore_duration = 2*np.sqrt(at_end[1]*column.capacity)/column.evaporation
    result = []
    for t in times:
        if t < surface_end:
            state = sol.sol(t)
            h, w = state[:2]
            ms, mp, bp = state[2:4], state[4:6], state[6:8]
        else:
            elapsed = t-surface_end
            h = 0.
            ms = np.zeros_like(load)
            w = at_end[1]*max(0., 1.-elapsed/pore_duration)**2
            mp = at_end[4:6]*np.exp(-capture*elapsed) if w > 0. else np.zeros_like(load)
            bp = at_end[6:8]+at_end[4:6]-mp
        result.append(np.r_[h, w, ms, mp, load-ms-mp, bp])
    return np.array(result), surface_end, surface_end+pore_duration


def replay(column, step, times=TIMES):
    paper = Paper(capacity_ug_mm2=column.capacity, pore_diffusivity_mm2_s=0., surface_diffusivity_mm2_s=0.,
                  infiltration_per_s=column.infiltration, evaporation_ug_mm2_s=column.evaporation)
    colours = [Colourant(passage=p, capture_per_s=a) for p, a in zip(column.passage, column.capture, strict=True)]
    sheet = PaintSheet((2, 3), spacing_mm=1., paper=paper, colourants=colours)
    sheet.add(water=column.film, pigment=column.loads)
    sheet.add(water=column.pore, layer='pore')
    rows = []
    largest_budget_error = 0.
    for target in times:
        while sheet.time_s < target:
            sheet.step(min(step, target-sheet.time_s))
        rows.append(np.r_[sheet.surface_water[0,0], sheet.pore_water[0,0], sheet.surface_pigment[:,0,0],
                          sheet.pore_pigment[:,0,0], sheet.deposited[:,0,0], sheet.pore_deposit[:,0,0]])
        budget = sheet.balance()
        largest_budget_error = max(largest_budget_error, abs(budget['water_error_ug']),
                                   np.max(abs(budget['pigment_error_ug'])))
    return np.array(rows), largest_budget_error


if __name__ == '__main__':
    for label, rate in [('wetting', .35), ('slow wetting', .035)]:
        column = Column(infiltration=rate)
        expected, surface_end, pore_end = continuous(column)
        print(f'\n{label}: continuum surface dry {surface_end:.4f} s, pores dry {pore_end:.4f} s')
        print('dt_s  max_water_error  max_pigment_error  final_pore_origin_tracer_error  max_budget_error_ug')
        for step in (2., 1., .5, .25, .125, .0625, .03125, .015625):
            actual, balance = replay(column, step)
            err = abs(actual-expected)
            print(f'{step:5.3f} {err[:,:2].max():16.7f} {err[:,2:].max():18.7f}'
                  f' {err[-1,8]:29.7f} {balance:20.2g}')
