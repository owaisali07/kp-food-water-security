"""Supplementary figures for Paper 19 (real data content for the ESM):
  figS1_factors.png  - the 12 AHP conditioning factors (multi-panel)
  figS2_components.png - GRACE/GRACE-FO mass-balance components (time series)
  figS3_downscaled.png - downscaled relative depletion-pressure (0.05 deg)
Outputs -> 05_figures/
"""
import numpy as np, pandas as pd, rasterio, rasterio.features
from scipy.ndimage import distance_transform_edt
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from rasterio.plot import plotting_extent
from rasterio.warp import reproject, Resampling
from affine import Affine
from config import RESULTS, FIGURES
from p5_figures_pro import _KP, read_utm, FONT

_KB = _KP.total_bounds
def panel_read(fn, res=300, categorical=False):
    """Warp any factor raster to a common UTM 300 m grid on KP bounds and mask to the
    KP polygon, so every panel is clipped identically to the province."""
    with rasterio.open(fn) as s:
        src = s.read(1).astype("float32")
        if s.nodata is not None:
            src[src == s.nodata] = np.nan
        W = int(round((_KB[2]-_KB[0])/res)); H = int(round((_KB[3]-_KB[1])/res))
        dst_t = Affine(res, 0, _KB[0], 0, -res, _KB[3]); dst = np.full((H, W), np.nan, "float32")
        reproject(src, dst, src_transform=s.transform, src_crs=s.crs,
                  dst_transform=dst_t, dst_crs="EPSG:32642", src_nodata=np.nan, dst_nodata=np.nan,
                  resampling=Resampling.mode if categorical else Resampling.bilinear)
    if categorical and np.isnan(dst).any():   # fill source export-gap stripes by nearest class
        bad = np.isnan(dst)
        if bad.any() and (~bad).any():
            idx = distance_transform_edt(bad, return_distances=False, return_indices=True)
            dst = dst[tuple(idx)]
    m = rasterio.features.geometry_mask(list(_KP.geometry), (H, W), dst_t, invert=True)
    dst[~m] = np.nan
    return dst, (_KB[0], _KB[2], _KB[1], _KB[3])
mpl.rcParams.update({"font.family": FONT, "font.size": 8, "savefig.dpi": 400,
                     "axes.linewidth": 0.6, "axes.titlesize": 9, "axes.titleweight": "bold"})
FAC = "../02_data_processed/factors"

# (file, title, cmap, categorical)
FACTORS = [
 ("lithology_logk.tif",   "Lithology / log-permeability", "viridis", False),
 ("geomorphology.tif",    "Geomorphology / landforms",    "tab10",   True),
 ("rainfall_chirps_mm.tif","Rainfall (CHIRPS, mm yr$^{-1}$)","YlGnBu", False),
 ("lineament_density.tif","Lineament density",            "magma",   False),
 ("drainage_density.tif", "Drainage density",             "magma",   False),
 ("slope.tif",            "Slope",                        "YlOrBr",  False),
 ("porosity.tif",         "Soil permeability / porosity", "BrBG",    False),
 ("worldcover_2021.tif",  "Land use / land cover",        "tab20",   True),
 ("twi.tif",              "Topographic wetness index",    "viridis", False),
 ("distance_to_rivers.tif","Distance to rivers",          "viridis_r",False),
 ("elevation.tif",        "Elevation",                    "terrain", False),
 ("ndvi_modis.tif",       "NDVI (MODIS)",                 "YlGn",    False),
]

def fig_factors():
    fig, axes = plt.subplots(4, 3, figsize=(8.0, 10.6))
    for ax, (fn, title, cmap, cat) in zip(axes.ravel(), FACTORS):
        try:
            arr, ext = panel_read(f"{FAC}/{fn}", categorical=cat)
        except Exception as e:
            ax.set_visible(False); print("skip", fn, repr(e)[:80]); continue
        a = np.ma.masked_invalid(arr)
        if cat:
            im = ax.imshow(a, extent=ext, cmap=cmap)
        else:
            lo, hi = np.nanpercentile(a.compressed(), [2, 98])
            im = ax.imshow(a, extent=ext, cmap=cmap, vmin=lo, vmax=hi)
            cb = fig.colorbar(im, ax=ax, shrink=0.62, pad=0.02)
            cb.ax.tick_params(labelsize=6); cb.outline.set_linewidth(0.4)
        _KP.boundary.plot(ax=ax, color="k", linewidth=0.5)
        ax.set_title(title, fontsize=8.2)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel(""); ax.set_aspect("equal")
    fig.suptitle("Fig. S1  Twelve AHP conditioning factors (Khyber Pakhtunkhwa, 90 m)",
                 fontsize=10, fontweight="bold", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(FIGURES/"figS1_factors.png", bbox_inches="tight"); plt.close(fig)
    print("OK figS1_factors")

def fig_components():
    ens = pd.read_csv(RESULTS/"gwsa_kp_ensemble_series.csv")
    x = pd.to_datetime(ens["ym"]+"-15")
    twsa = pd.read_csv(RESULTS/"grace_kp_twsa_series.csv")
    gma = pd.read_csv(RESULTS/"gma_kp_series.csv")
    try: rsa = pd.read_csv(RESULTS/"rsa_kp_series.csv")
    except Exception: rsa = None
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 6.0), sharex=True)
    # panel a: GRACE TWSA + 4 GWSA members + ensemble
    a1.plot(pd.to_datetime(twsa["date"]), twsa["twsa_mm"], color="#555555", lw=1.3,
            label="TWSA (GRACE/GRACE-FO)")
    for c, col in zip(["JPLxGLDAS","JPLxERA5","CSRxGLDAS","CSRxERA5"],
                      ["#9ecae1","#6baed6","#fdae6b","#e6550d"]):
        a1.plot(x, ens[c], lw=0.7, alpha=0.8, color=col, label=c)
    a1.plot(x, ens["gwsa_ens"], color="#08519c", lw=1.8, label="GWSA ensemble")
    a1.axhline(0, color="#bbbbbb", lw=0.5); a1.set_ylabel("Anomaly (mm w.e.)")
    a1.legend(fontsize=6.5, ncol=3, loc="lower left"); a1.set_title("(a) TWSA and GWSA ensemble members", fontsize=9)
    a1.grid(axis="y", color="#eeeeee", lw=0.5)
    for s in ("top","right"): a1.spines[s].set_visible(False)
    # panel b: correction terms
    a2.plot(pd.to_datetime(gma["ym"]+"-15"), gma["gma"], color="#006d2c", lw=1.4,
            label="Glacier mass anomaly (GMA)")
    if rsa is not None:
        a2.plot(pd.to_datetime(rsa["ym"]+"-15"), rsa["rsa"], color="#2171b5", lw=1.0,
                label="Reservoir storage anomaly (RSA)")
    a2.axhline(0, color="#bbbbbb", lw=0.5); a2.set_ylabel("Anomaly (mm w.e.)"); a2.set_xlabel("Year")
    a2.legend(fontsize=7, loc="lower left"); a2.set_title("(b) Glacier and reservoir correction terms", fontsize=9)
    a2.grid(axis="y", color="#eeeeee", lw=0.5)
    for s in ("top","right"): a2.spines[s].set_visible(False)
    fig.suptitle("Fig. S2  GRACE mass-balance components (Eq. 8)", fontsize=10, fontweight="bold")
    fig.tight_layout(rect=(0,0,1,0.97))
    fig.savefig(FIGURES/"figS2_components.png", bbox_inches="tight"); plt.close(fig)
    print("OK figS2_components")

def fig_downscaled():
    for name in ("gwsa_downscaled_rel_0p05.tif", "gwsa_downscaled_0p05.tif"):
        p = RESULTS/name
        if p.exists(): break
    arr, ext = read_utm(p)
    fig, ax = plt.subplots(figsize=(6.0, 6.6))
    a = np.ma.masked_invalid(arr)
    im = ax.imshow(a, extent=ext, cmap="YlOrRd")
    _KP.boundary.plot(ax=ax, color="k", linewidth=0.9)
    ax.set_title("Fig. S3  Downscaled relative depletion-pressure (0.05°, indicative)", fontsize=9)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
    cb = fig.colorbar(im, ax=ax, shrink=0.6, pad=0.02)
    cb.set_label("Relative depletion pressure (higher = faster decline)", fontsize=7.5)
    cb.ax.tick_params(labelsize=7); cb.outline.set_linewidth(0.5)
    fig.tight_layout(); fig.savefig(FIGURES/"figS3_downscaled.png", bbox_inches="tight"); plt.close(fig)
    print("OK figS3_downscaled")

if __name__ == "__main__":
    fig_factors(); fig_components(); fig_downscaled()
