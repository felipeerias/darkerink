# SPDX-License-Identifier: MPL-2.0
"""Conservative water and pigment transfers between neighbouring grid cells."""
import numpy as np
from scipy.linalg import solve_banded
from scipy.linalg.lapack import dptsv


def implicit_face_flux(values, conductance):
    """Backward-Euler transfers on independent sealed rows, positive toward higher indices."""
    # The backward-Euler cell system's condition number can be large
    # when almost-saturated neighbours have enormous tangent mobility.
    # Eliminate the new cell values in favour of their face transfers:
    # f_i=c_i*(u'_i-u'_{i+1}), u'_i=u_i+f_{i-1}-f_i. For f_i=sqrt(c_i)*g_i
    # the system for g is symmetric positive definite, with zero RHS in
    # a uniform field. The zero off-diagonal between rows seals each end.
    diag = 1.+2.*conductance
    difference = values[:, :-1]-values[:, 1:]
    if conductance.shape[1] == 1:
        flux = conductance*difference/diag
    else:
        root = np.sqrt(conductance)
        off = np.zeros_like(root)
        off[:, :-1] = -root[:, :-1]*root[:, 1:]
        rhs = (root*difference).reshape(-1, 1)
        _, _, solution, info = dptsv(diag.ravel(), off.ravel()[:-1], rhs,
                                     overwrite_d=True, overwrite_e=True, overwrite_b=True)
        if info:
            raise ArithmeticError(f"Hydraulic line solve failed (LAPACK {info})")
        flux = root*solution.reshape(root.shape)
    return flux


def advect_with_water(water, pigments, flux):
    """Move water and each suspended species with the same sealed-row face transfers.

    The implicit upstream concentration uses each donor's starting inventory
    plus all its incoming transfers. Positive flux points to increasing column.
    Water has shape (rows, columns), pigments (species, rows, columns).
    """
    positive = np.maximum(flux, 0.)
    negative = np.maximum(-flux, 0.)
    available = water.copy()
    available[:, 1:] += positive
    available[:, :-1] += negative
    water[:] = available
    water[:, :-1] -= positive
    water[:, 1:] -= negative
    np.maximum(water, 0., out=water)  # round-off in an emptied cell
    if not np.any(pigments):
        return
    bands = np.zeros((3, *water.shape))
    bands[1] = 1.
    np.divide(-negative, available[:, 1:], out=bands[0, :, 1:], where=available[:, 1:] > 0.)
    np.divide(-positive, available[:, :-1], out=bands[2, :, :-1], where=available[:, :-1] > 0.)
    species_count = pigments.shape[0]
    loads = pigments.reshape(species_count, -1).T
    mixed = solve_banded((1, 1), bands.reshape(3, -1), loads, check_finite=False)
    retained = np.divide(water, available, out=np.ones_like(water), where=available > 0.)
    pigments[:] = mixed.T.reshape(pigments.shape) * retained
