"""Publication-quality figures for Paper 19 (professional cartography).
Map figures get: clean km coordinates (no 1e6 offset), a scale bar, a north arrow,
district boundaries, a Pakistan locator inset, and framed discrete/continuous colorbars.
Charts get clean typography and spines. Outputs -> 05_figures/fig*.png at 600 dpi.
Reads the SAME result rasters/tables as p5_figures.py (incl. the de-seamed GWPZ).
"""
import numpy as np, pandas as pd, geopandas as gpd, rasterio
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, TwoSlopeNorm
from matplotlib.patches import Rectangle, FancyArrow
from matplotlib.lines import Line2D
import matplotlib.font_manager as fm
from rasterio.plot import plotting_extent
from pathlib import Path
from config import RESULTS, FIGURES, BOUNDARY_ADMIN1, BOUNDARY_ADMIN2
from grid import kp_utm

# ---------- typography: prefer Arial, else DejaVu Sans ----------
def _pick_font():
    for name in ("Times New Roman", "DejaVu Serif", "Liberation Serif"):
        try:
            if fm.findfont(name, fallback_to_default=False):
                return name
        except Exception:
            pass
    return "DejaVu Sans"
FONT = _pick_font()
mpl.rcParams.update({
    "font.family": FONT, "font.size": 9, "axes.linewidth": 0.8,
    "axes.edgecolor": "#222222", "savefig.dpi": 600, "figure.dpi": 150,
    "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.labelsize": 9.5,
    "xtick.direction": "out", "ytick.direction": "out",
    "xtick.major.size": 3.5, "ytick.major.size": 3.5, "xtick.major.width": 0.8,
    "ytick.major.width": 0.8, "legend.frameon": False,
})
UTM = "EPSG:32642"

# ---------- shared geometry ----------
_KP = kp_utm().to_crs(UTM)
def _districts():
    try:
        d = gpd.read_file(BOUNDARY_ADMIN2).to_crs(UTM)
        kpg = _KP.union_all() if hasattr(_KP, "union_all") else _KP.unary_union
        d = gpd.clip(d, kpg)
        # drop point/line slivers that clip can leave at the boundary (they render as dots)
        d = d[d.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
        return d
    except Exception:
        return None
_DIST = _districts()
def _pak():
    try:
        return gpd.read_file(BOUNDARY_ADMIN1).to_crs(UTM)
    except Exception:
        return None
_PAK = _pak()

def read(path):
    with rasterio.open(path) as s:
        return s.read(1), plotting_extent(s)

from rasterio.warp import reproject, Resampling
from affine import Affine
def read_utm(path, resampling=Resampling.nearest, res=500.0):
    """Read a raster and return it warped to UTM 42N on the KP bounds (so 0.05-deg
    products share the same professional UTM furniture as the 90 m maps)."""
    with rasterio.open(path) as s:
        if s.crs and s.crs.to_epsg() == 32642:
            return s.read(1), plotting_extent(s)
        src = s.read(1).astype("float32")
        if s.nodata is not None:
            src[src == s.nodata] = np.nan
        kb = _KP.total_bounds
        W = int(round((kb[2]-kb[0])/res)); H = int(round((kb[3]-kb[1])/res))
        dst_t = Affine(res, 0, kb[0], 0, -res, kb[3])
        dst = np.full((H, W), np.nan, "float32")
        reproject(src, dst, src_transform=s.transform, src_crs=s.crs,
                  dst_transform=dst_t, dst_crs="EPSG:32642",
                  src_nodata=np.nan, dst_nodata=np.nan, resampling=resampling)
        return dst, (kb[0], kb[2], kb[1], kb[3])

# ---------- professional map furniture ----------
def _km_axes(ax):
    ax.xaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}"))
    ax.set_xlabel("Easting (km, UTM zone 42N)")
    ax.set_ylabel("Northing (km)")
    ax.tick_params(labelsize=8)

def _scalebar(ax, length_km=100):
    # top-left corner (white space for the KP outline) so it never overlaps the province
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    L = length_km*1000
    x = x0 + (x1-x0)*0.04; y = y0 + (y1-y0)*0.955
    ax.add_line(Line2D([x, x+L], [y, y], color="k", lw=2.2, solid_capstyle="butt", zorder=6))
    for xx in (x, x+L/2, x+L):
        ax.add_line(Line2D([xx, xx], [y, y-(y1-y0)*0.012], color="k", lw=1.2, zorder=6))
    ax.text(x+L/2, y-(y1-y0)*0.020, f"{length_km} km", ha="center", va="top",
            fontsize=7.5, zorder=6)

def _north(ax):
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    x = x1 - (x1-x0)*0.07; y = y1 - (y1-y0)*0.14
    dy = (y1-y0)*0.07
    ax.add_patch(FancyArrow(x, y, 0, dy, width=(x1-x0)*0.006, head_width=(x1-x0)*0.022,
                 head_length=dy*0.5, length_includes_head=True, color="k", zorder=6))
    ax.text(x, y+dy+ (y1-y0)*0.012, "N", ha="center", va="bottom", fontsize=9,
            fontweight="bold", zorder=6)

def _locator(ax):
    if _PAK is None:
        return
    iax = ax.inset_axes([0.655, 0.015, 0.33, 0.33])
    _PAK.plot(ax=iax, color="#e9ecef", edgecolor="#9aa0a6", linewidth=0.3)
    _KP.plot(ax=iax, color="#d7301f", edgecolor="k", linewidth=0.4)
    iax.set_xticks([]); iax.set_yticks([])
    iax.set_xlabel(""); iax.set_ylabel("")       # geopandas auto-adds these for projected CRS
    for s in iax.spines.values():
        s.set_linewidth(0.6); s.set_color("#555555")
    iax.set_title("KP in Pakistan", fontsize=6.3, pad=1.5)

def _base(ax, districts=True):
    if districts and _DIST is not None:
        _DIST.boundary.plot(ax=ax, color="#4d4d4d", linewidth=0.25, alpha=0.6, zorder=4)
    _KP.boundary.plot(ax=ax, color="k", linewidth=1.0, zorder=5)
    _km_axes(ax)
    ax.set_aspect("equal")

def _finish(ax, add_inset=True):
    _scalebar(ax); _north(ax)
    if add_inset:
        _locator(ax)

# ================= FIGURES =================
def fig_gwpz():
    arr, ext = read(RESULTS/"gwpi_classes_smooth.tif")
    cmap = ListedColormap(["#d73027", "#fc8d59", "#fee08b", "#91cf60", "#1a9850"])
    cmap = cmap.copy(); cmap.set_bad(alpha=0.0)
    norm = BoundaryNorm([.5,1.5,2.5,3.5,4.5,5.5], cmap.N)
    fig, ax = plt.subplots(figsize=(6.3, 7.0))
    im = ax.imshow(np.ma.masked_invalid(arr), extent=ext, cmap=cmap, norm=norm,
                   interpolation="bilinear", interpolation_stage="data", zorder=2)
    _base(ax); _finish(ax)
    ax.set_title("Groundwater potential zones (AHP, 12 conditioning factors)")
    cb = fig.colorbar(im, ax=ax, shrink=0.62, pad=0.02, ticks=[1,2,3,4,5])
    cb.ax.set_yticklabels(["Very low","Low","Moderate","High","Very high"])
    cb.ax.tick_params(labelsize=8); cb.outline.set_linewidth(0.6)
    cb.set_label("Groundwater potential class", fontsize=8.5)
    fig.tight_layout(); fig.savefig(FIGURES/"fig1_gwpz.png", bbox_inches="tight"); plt.close(fig)

def fig_bivariate():
    arr, ext = read_utm(RESULTS/"bivariate_pot_dep.tif")
    biv = np.array([["#e8e8e8","#e4acac","#c85a5a"],
                    ["#b0d5df","#ad9ea5","#985356"],
                    ["#64acbe","#627f8c","#574249"]])
    colors = [biv[(c-1)//3][(c-1)%3] for c in range(1,10)]
    cmap = ListedColormap(colors); cmap = cmap.copy(); cmap.set_bad(alpha=0.0)
    norm = BoundaryNorm(np.arange(.5,10.5,1), cmap.N)
    fig, ax = plt.subplots(figsize=(6.3, 7.0))
    ax.imshow(np.ma.masked_invalid(arr), extent=ext, cmap=cmap, norm=norm, zorder=2)
    _base(ax); _finish(ax)
    ax.set_title("Bivariate groundwater potential × depletion")
    lax = ax.inset_axes([0.035, 0.63, 0.20, 0.20])
    for i in range(3):
        for j in range(3):
            lax.add_patch(Rectangle((j,i),1,1,color=biv[i][j], ec="white", lw=0.6))
    lax.set_xlim(0,3); lax.set_ylim(0,3); lax.set_xticks([]); lax.set_yticks([])
    lax.set_xlabel("Depletion →", fontsize=6.5, labelpad=1)
    lax.set_ylabel("Potential →", fontsize=6.5, labelpad=1)
    for s in lax.spines.values(): s.set_visible(False)
    fig.tight_layout(); fig.savefig(FIGURES/"fig2_bivariate.png", bbox_inches="tight"); plt.close(fig)

def fig_gistar():
    arr, ext = read_utm(RESULTS/"gi_star_depletion.tif")
    fig, ax = plt.subplots(figsize=(6.3, 7.0))
    vmax = np.nanpercentile(np.abs(arr), 99)
    im = ax.imshow(np.ma.masked_invalid(arr), extent=ext, cmap="RdBu_r",
                   norm=TwoSlopeNorm(0, -vmax, vmax), zorder=2)
    _base(ax); _finish(ax)
    ax.set_title("Depletion hot spots (Getis–Ord Gi*)")
    cb = fig.colorbar(im, ax=ax, shrink=0.62, pad=0.02)
    cb.set_label("Gi* z-score  (red = depletion hot spot)", fontsize=8.5)
    cb.ax.tick_params(labelsize=8); cb.outline.set_linewidth(0.6)
    fig.tight_layout(); fig.savefig(FIGURES/"fig4_gistar.png", bbox_inches="tight"); plt.close(fig)

def fig_depletion():
    arr, ext = read_utm(RESULTS/"gwsa_downscaled_0p05.tif")
    fig, ax = plt.subplots(figsize=(6.3, 7.0))
    im = ax.imshow(np.ma.masked_invalid(arr), extent=ext, cmap="YlOrRd_r", zorder=2)
    _base(ax, districts=False); _finish(ax)
    ax.set_title("Indicative downscaled groundwater trend (0.05°)")
    cb = fig.colorbar(im, ax=ax, shrink=0.62, pad=0.02)
    cb.set_label("Trend (mm yr$^{-1}$ w.e.; indicative, KP mean −3.3)", fontsize=8.5)
    cb.ax.tick_params(labelsize=8); cb.outline.set_linewidth(0.6)
    fig.tight_layout(); fig.savefig(FIGURES/"fig5_depletion.png", bbox_inches="tight"); plt.close(fig)

def fig_gwsa_ts():
    ens = pd.read_csv(RESULTS/"gwsa_kp_ensemble_series.csv")
    gma = pd.read_csv(RESULTS/"gma_kp_series.csv")
    x = pd.to_datetime(ens["ym"]+"-15")
    m = ens.merge(gma, on="ym", how="left"); corr = m["gwsa_ens"] - m["gma"]
    fig, ax = plt.subplots(figsize=(7.4, 3.5))
    for c, col in zip(["JPLxGLDAS","JPLxERA5","CSRxGLDAS","CSRxERA5"],
                      ["#9ecae1","#9ecae1","#fdbe85","#fdbe85"]):
        ax.plot(x, ens[c], lw=0.6, alpha=0.5, color=col)
    ax.plot(x, ens["gwsa_ens"], color="#08519c", lw=1.8, label="GWSA ensemble (raw): −7.9 mm yr$^{-1}$")
    ax.plot(pd.to_datetime(m["ym"]+"-15"), corr, color="#006d2c", lw=1.8,
            label="Glacier-corrected: −3.3 mm yr$^{-1}$")
    ax.axhline(0, color="#999999", lw=0.6, zorder=1)
    ax.set_ylabel("GWS anomaly (mm w.e.)"); ax.set_xlabel("Year")
    ax.set_title("KP groundwater-storage anomaly (Eq. 8)")
    ax.legend(fontsize=8, loc="lower left"); ax.margins(x=0.01)
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    fig.tight_layout(); fig.savefig(FIGURES/"fig3_gwsa_timeseries.png", bbox_inches="tight"); plt.close(fig)

def fig_exposure():
    d = pd.read_csv(RESULTS/"exposure_by_class.csv")
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    xp = np.arange(len(d)); w = 0.4
    ax.bar(xp-w/2, d["pop_pct"], w, color="#3182bd", label="Population", edgecolor="white", linewidth=0.4)
    ax.bar(xp+w/2, d["crop_pct"], w, color="#de2d26", label="Cropland", edgecolor="white", linewidth=0.4)
    ax.set_xticks(xp); ax.set_xticklabels(d["label"], rotation=35, ha="right", fontsize=7)
    ax.set_ylabel("Share of KP total (%)")
    ax.set_title("Water-security exposure by potential × depletion class")
    ax.legend(fontsize=8)
    for i,(p,c) in enumerate(zip(d["pop_pct"], d["crop_pct"])):
        if int(d["class"][i])==9:
            ax.text(i, max(p,c)+1.2, f"{p:.0f}% / {c:.0f}%", ha="center", fontsize=7, fontweight="bold")
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    fig.tight_layout(); fig.savefig(FIGURES/"fig6_exposure.png", bbox_inches="tight"); plt.close(fig)

def fig_weights():
    mc = (RESULTS/"ahp_montecarlo.txt").read_text().splitlines()
    rows = [l.strip() for l in mc if l.strip().startswith(("rainfall","ndvi","elevation","slope","twi",
            "drainage","distance","soil","lineament","lithology","lulc","geomorph"))]
    fac, mean, sd = [], [], []
    for r in rows:
        fac.append(r.split(":")[0].strip().replace("_"," "))
        v = r.split(":")[1]; mean.append(float(v.split("+/-")[0])); sd.append(float(v.split("+/-")[1].split("(")[0]))
    o = np.argsort(mean); fac=[fac[i] for i in o]; mean=np.array(mean)[o]; sd=np.array(sd)[o]
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.barh(fac, mean, xerr=sd, color="#2b8cbe", edgecolor="white", linewidth=0.4,
            error_kw=dict(lw=0.8, ecolor="#444444", capsize=2))
    ax.set_xlabel("AHP weight (Monte-Carlo mean ± SD, 2000 draws)")
    ax.set_title("Conditioning-factor weights and stability")
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#e6e6e6", lw=0.6); ax.tick_params(labelsize=8)
    fig.tight_layout(); fig.savefig(FIGURES/"fig7_weights.png", bbox_inches="tight"); plt.close(fig)

def main():
    for f in [fig_gwpz, fig_bivariate, fig_gistar, fig_depletion, fig_gwsa_ts, fig_exposure, fig_weights]:
        try:
            f(); print("OK", f.__name__)
        except Exception as e:
            import traceback; print("FAIL", f.__name__, repr(e)[:160]); traceback.print_exc()

if __name__ == "__main__":
    print("font:", FONT)
    main()
