# SPDX-License-Identifier: MPL-2.0
"""Fit the generator to one half of the Terschelling crop and check the other."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label
from scipy.optimize import least_squares
from scipy.signal import fftconvolve
from scipy.special import ndtr, ndtri
from scipy.stats import rankdata

from reference.coldpress_paper import coldpress_surface
from reference.grain_grid import SCAN, geometry


def fit(heights):
    heights = (heights-heights.mean())/heights.std()
    scores = ndtri((rankdata(heights).reshape(heights.shape)-.5)/heights.size)
    # Fit the shape of the elevation histogram. Shift and scale disappear
    # when the generated heights are centred and normalised to unit variance.
    q = np.linspace(-2.8, 2.8, 57)
    observed = np.quantile(heights, ndtr(q))

    def height_error(p):
        offset, scale, stretch, asymmetry = p
        return offset+scale*np.sinh(stretch*np.arcsinh(q)+asymmetry)-observed

    marginal = least_squares(height_error, (0., 1., 1., 0.)).x
    dy, dx = np.gradient(scores)
    # The small-eigenvalue axis of the gradient tensor runs along the grain.
    _, vectors = np.linalg.eigh([[np.mean(dx*dx), np.mean(dx*dy)],
                                 [np.mean(dx*dy), np.mean(dy*dy)]])
    angle = np.arctan2(vectors[1,0], vectors[0,0]) % np.pi
    # Unwrapped autocovariance on overlapping samples, at 0.1 mm lag increments.
    ny, nx = scores.shape
    iy, ix = np.mgrid[-54:55:2, -54:55:2]
    cov = fftconvolve(scores, scores[::-1,::-1], mode='full')[ny-1+iy,nx-1+ix]
    cov /= (ny-abs(iy))*(nx-abs(ix))
    x, y = ix/20, iy/20
    along = x*np.cos(angle)+y*np.sin(angle)
    across = y*np.cos(angle)-x*np.sin(angle)

    def covariance_error(p):
        a, b, c, d, frequency, weight = p
        ridge = np.exp(-.5*((along/a)**2+(across/b)**2))*np.cos(2*np.pi*across*frequency)
        background = np.exp(-.5*((along/c)**2+(across/d)**2))
        return ((weight*ridge+(1-weight)*background-cov)/np.sqrt(1+(x*x+y*y)/.7**2)).ravel()

    solution = least_squares(covariance_error, (1.5,.48,.48,.47,.55,.28),
                             bounds=((.12,.12,.12,.12,0.,0.), (5.,4.,5.,4.,1.7,1.)), ftol=1e-13)
    print('Ridge lengths (mm), background lengths (mm), cycles/mm, variance fraction:', solution.x)
    print('Grain angle (deg), height stretch and asymmetry:', np.rad2deg(angle), *marginal[2:])


def describe(name, native):
    # Same extent and sampling for the scan check and each synthetic patch.
    ny, nx = native.shape
    cells = native.reshape(ny//2,2,nx//2,2).mean(axis=(1,3))
    metrics = geometry((cells-cells.mean())*1.91/cells.std(), 10)
    # A check on valley shapes beyond the spatial statistics used in the fit.
    # Four-neighbour pockets truncated by the edge have unknown total areas.
    pockets, _ = label(cells < np.percentile(cells, 25))
    areas = np.bincount(pockets.ravel())*.01  # 100 µm cells, area in mm²
    boundary = np.r_[0, pockets[0], pockets[-1], pockets[:,0], pockets[:,-1]]
    areas = np.delete(areas, np.unique(boundary))
    print(f'{name}: RMS slope {100*metrics["rms_slope"]:.3f}%, '
          f'grain {metrics["ridge_axis_deg"]:.1f}°, '
          f'x/y correlation lengths {metrics["correlation_x_mm"]:.3f}/{metrics["correlation_y_mm"]:.3f} mm, '
          f'{len(areas)} interior low pockets of median area {np.median(areas):.3f} mm²')


def main():
    with Image.open(SCAN) as source:
        top, bottom = np.split(np.asarray(source, dtype=float), 2)
    # Filter each half separately and discard a full filter radius on all
    # sides, including either side of the split. The two footprints are disjoint.
    interior = np.s_[28:-28,28:-28]
    fit(gaussian_filter(top, 7., mode='reflect')[interior])
    describe('Lower half of scan', gaussian_filter(bottom, 7., mode='reflect')[interior])
    for seed in (31,32):
        native = coldpress_surface(48.,48.,seed=seed)
        describe(f'Generated seed {seed}, lower half', native[480:][interior])


if __name__ == '__main__':
    main()
