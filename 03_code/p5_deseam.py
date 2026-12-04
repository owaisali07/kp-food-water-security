"""De-seam + smooth the continuous GWPI raster for publication figures.

The 90 m GWPI mosaic inherits thin straight seam lines at the tile boundaries of its
source conditioning factors (GEE/DEM export tiles with ~1-2 px edge offsets). Once the
index is cut into quintile zones these seams show up as a faint regular grid of lines.

Technique (display-only; originals in 04_results/gwpi.tif are left untouched):
  1. fill nodata outside KP by nearest-neighbour so the filters don't bleed the border;
  2. MEDIAN filter (size 5 = 450 m) -> removes thin 1-2 px seam lines (a line is a
     minority inside the window, so the median rejects it) while keeping broad structure;
  3. light GAUSSIAN (sigma 1.0) -> the smooth, continuous-looking surface;
  4. re-apply the KP mask and re-derive the SAME [20,40,60,80] quintile zones.

Outputs: 04_results/gwpi_smooth.tif, 04_results/gwpi_classes_smooth.tif
The quantitative classification reported in the paper still comes from the un-smoothed
gwpi.tif; this module only cleans the raster used for the map image.
"""
import numpy as np, pandas as pd, rasterio
from scipy.ndimage import median_filter, gaussian_filter, distance_transform_edt, binary_dilation
from config import RESULTS

MEDIAN_SIZE = 3     # 3 px @ 90 m = 270 m; final despeckle
GAUSS_SIGMA = 0.8   # light smoothing for the "smooth" look
CLASS_MAJORITY = 7  # px window of the majority filter on the ordinal zones (kills seam stripes)
SEAM_Z = 6.0        # flag a line as a seam when its 2nd-diff response exceeds Z*MAD
SEAM_GROW = 8       # WIDE bridge (+/-8 px): turns a tile STEP into a short smooth ramp, not a line
SEAM_PASSES = 3     # re-detect after each fill to catch weaker/adjacent seams

def _seam_lines(W, mask, axis):
    """Return a boolean over columns (axis=1) or rows (axis=0) flagging coherent
    straight seams. A seam deviates from its two across-neighbours in the SAME
    direction along its whole length, so the length-mean of the across-line 2nd
    difference spikes at a seam while real (incoherent) terrain averages to ~0."""
    m = np.where(mask, W, np.nan)
    if axis == 1:
        d = m[:, 1:-1] - 0.5*(m[:, :-2] + m[:, 2:]); prof = np.nanmean(d, axis=0)
    else:
        d = m[1:-1, :] - 0.5*(m[:-2, :] + m[2:, :]); prof = np.nanmean(d, axis=1)
    prof = np.nan_to_num(prof)
    med = np.median(prof); mad = 1.4826*np.median(np.abs(prof-med)) + 1e-9
    flag = np.abs(prof - med) > SEAM_Z * mad
    n = W.shape[1] if axis == 1 else W.shape[0]
    full = np.zeros(n, bool); full[1:-1] = flag
    return full


def _grow_idx(flag):
    """Dilate a 1-D boolean line-flag by +/-SEAM_GROW and return integer indices."""
    g = binary_dilation(flag, iterations=SEAM_GROW) if SEAM_GROW else flag
    return np.where(g)[0]

def _interp_across(W, idxs, axis):
    """Null the flagged columns/rows and linearly interpolate across them
    (perpendicular to the seam). Uses integer indices so the assignment is robust."""
    if len(idxs) == 0:
        return W
    df = pd.DataFrame(W)
    if axis == 1:                              # seam columns -> interp along rows
        df.iloc[:, idxs] = np.nan
        df = df.interpolate(axis=1, limit_direction="both")
    else:                                      # seam rows -> interp down columns
        df.iloc[idxs, :] = np.nan
        df = df.interpolate(axis=0, limit_direction="both")
    return df.to_numpy()

def deseam(gwpi, mask):
    """De-seam (interpolate across tile-boundary seams) + lightly smooth the GWPI."""
    # 1. nearest-neighbour fill of nodata so the detector/interp see a full grid
    idx = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    W = gwpi[tuple(idx)].astype("float64")
    # 2. iterate: detect coherent seam columns/rows and interpolate across them
    for _p in range(SEAM_PASSES):
        ci = _grow_idx(_seam_lines(W, mask, axis=1))
        W = _interp_across(W, ci, axis=1)
        ri = _grow_idx(_seam_lines(W, mask, axis=0))
        W = _interp_across(W, ri, axis=0)
        print(f"  seam pass {_p+1}: cols {len(ci)} | rows {len(ri)}")
    # 3. gentle median + gaussian for the smooth surface
    W = median_filter(W, size=MEDIAN_SIZE, mode="nearest")
    W = gaussian_filter(W, sigma=GAUSS_SIGMA, mode="nearest")
    out = W.astype("float32")
    out[~mask] = np.nan
    return out

def main():
    with rasterio.open(RESULTS/"gwpi.tif") as s:
        gwpi = s.read(1)
        prof = s.profile
        nod = s.nodata
    mask = np.isfinite(gwpi)
    if nod is not None:
        mask &= (gwpi != nod)
    gwpi = np.where(mask, gwpi, np.nan).astype("float32")

    sm = deseam(gwpi, mask)

    # same quintile classification as p2b_gwpi.py
    qs = np.nanpercentile(sm[mask], [20, 40, 60, 80])
    classes = (np.digitize(sm, qs) + 1).astype("float32")

    # MAJORITY (median) filter on the ordinal classes: a thin 1-3 px class stripe is a
    # minority in a 7x7 window, so it is replaced by the surrounding zone -- this erases
    # the residual seam LINES that the quintile step amplifies, without touching broad
    # zones. Fill outside-KP by nearest first so the border classes are not pulled in.
    cidx = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    cfill = classes[tuple(cidx)]
    classes = median_filter(cfill, size=CLASS_MAJORITY, mode="nearest").astype("float32")
    classes[~mask] = np.nan

    prof.update(dtype="float32", nodata=np.nan, count=1)
    with rasterio.open(RESULTS/"gwpi_smooth.tif", "w", **prof) as d:
        d.write(sm, 1)
    with rasterio.open(RESULTS/"gwpi_classes_smooth.tif", "w", **prof) as d:
        d.write(classes, 1)

    print(f"de-seam done | median {MEDIAN_SIZE}px + gaussian sigma {GAUSS_SIGMA}")
    print(f"GWPI range {np.nanmin(sm):.3f}..{np.nanmax(sm):.3f} | quintile breaks {np.round(qs,3)}")
    for c in range(1, 6):
        print(f"  class {c}: {int(np.nansum(classes==c))}")

if __name__ == "__main__":
    main()
