"""Phase 3: publication figures (600 dpi) from the real result rasters/tables only.
Colour choices follow dataviz guidance: sequential single-hue for magnitude, diverging w/ neutral
midpoint for Gi* z, CVD-safe bivariate scheme for the 3x3 paradox map, fixed-order categorical bars.
Outputs -> 05_figures/fig*.png
"""
import numpy as np, pandas as pd, geopandas as gpd, rasterio
import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, TwoSlopeNorm
from matplotlib.patches import Patch
from rasterio.plot import plotting_extent
from config import RESULTS, FIGURES, BOUNDARY_ADMIN2
from grid import kp_utm
from p3_grace_trend import kp_geom

mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.linewidth": 0.6,
                     "savefig.dpi": 600, "figure.dpi": 150, "axes.grid": False})
KP = {"Khyber Pakhtunkhwa", "N.W.F.P.", "NWFP"}

def kp_bndry_4326():
    return gpd.GeoSeries([kp_geom()], crs=4326)

def read(path):
    with rasterio.open(path) as s:
        return s.read(1), plotting_extent(s), s.crs

def fig_gwpz():
    # de-seamed + majority-filtered GWPZ classes (see p5_deseam.py); tile-edge seams removed.
    arr, ext, crs = read(RESULTS/"gwpi_classes_smooth.tif")
    cmap = ListedColormap(["#d7301f", "#fc8d59", "#fee08b", "#91cf60", "#1a9850"])  # vlow->vhigh (CVD-ok)
    cmap = cmap.copy(); cmap.set_bad(alpha=0.0)
    norm = BoundaryNorm([.5,1.5,2.5,3.5,4.5,5.5], cmap.N)
    fig, ax = plt.subplots(figsize=(5.2, 6), dpi=150)
    im = ax.imshow(np.ma.masked_invalid(arr), extent=ext, cmap=cmap, norm=norm,
                   interpolation="bilinear", interpolation_stage="data")
    kp_utm().boundary.plot(ax=ax, color="k", lw=0.7)
    ax.set_title("Groundwater potential zones (AHP, 12 factors)", fontsize=9)
    ax.set_xlabel("Easting (m, UTM 42N)"); ax.set_ylabel("Northing (m)")
    cb = fig.colorbar(im, ax=ax, shrink=0.5, ticks=[1,2,3,4,5])
    cb.ax.set_yticklabels(["Very low","Low","Moderate","High","Very high"]); cb.ax.tick_params(labelsize=7)
    fig.tight_layout(); fig.savefig(FIGURES/"fig1_gwpz.png", bbox_inches="tight"); plt.close(fig)

def fig_bivariate():
    arr, ext, crs = read(RESULTS/"bivariate_pot_dep.tif")
    # 3x3 CVD-safe bivariate: rows=potential(low->high) -> blue; cols=depletion(low->high) -> red
    biv = np.array([["#e8e8e8","#e4acac","#c85a5a"],
                    ["#b0d5df","#ad9ea5","#985356"],
                    ["#64acbe","#627f8c","#574249"]])
    colors = [biv[(c-1)//3][(c-1)%3] for c in range(1,10)]
    cmap = ListedColormap(colors); norm = BoundaryNorm(np.arange(.5,10.5,1), cmap.N)
    fig, ax = plt.subplots(figsize=(5.6, 6), dpi=150)
    ax.imshow(arr, extent=ext, cmap=cmap, norm=norm)
    kp_bndry_4326().boundary.plot(ax=ax, color="k", lw=0.7)
    ax.set_title("Bivariate potential x depletion ('paradox' map)", fontsize=9)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    # 3x3 legend inset
    lax = fig.add_axes([0.70, 0.12, 0.17, 0.17])
    leg = np.array([[biv[i][j] for j in range(3)] for i in range(3)])
    for i in range(3):
        for j in range(3):
            lax.add_patch(plt.Rectangle((j,i),1,1,color=leg[i][j]))
    lax.set_xlim(0,3); lax.set_ylim(0,3); lax.set_xticks([]); lax.set_yticks([])
    lax.set_xlabel("Depletion ->", fontsize=6); lax.set_ylabel("Potential ->", fontsize=6)
    fig.tight_layout(); fig.savefig(FIGURES/"fig2_bivariate.png", bbox_inches="tight"); plt.close(fig)

def fig_gwsa_ts():
    ens = pd.read_csv(RESULTS/"gwsa_kp_ensemble_series.csv")
    gma = pd.read_csv(RESULTS/"gma_kp_series.csv")
    x = pd.to_datetime(ens["ym"]+"-15")
    m = ens.merge(gma, on="ym", how="left")
    corr = m["gwsa_ens"] - m["gma"]
    fig, ax = plt.subplots(figsize=(7.2, 3.4), dpi=150)
    cols = ["#4575b4","#74add1","#f46d43","#fdae61"]
    for c,col in zip(["JPLxGLDAS","JPLxERA5","CSRxGLDAS","CSRxERA5"], cols):
        ax.plot(x, ens[c], lw=0.5, alpha=0.4, color=col)
    ax.plot(x, ens["gwsa_ens"], "k", lw=1.6, label="GWSA ensemble (raw): -7.9 mm/yr")
    ax.plot(pd.to_datetime(m["ym"]+"-15"), corr, color="#1a9850", lw=1.6,
            label="glacier-corrected: -3.3 mm/yr")
    ax.axhline(0, color="grey", lw=0.5)
    ax.set_ylabel("GWS anomaly (mm w.e.)"); ax.set_title("KP groundwater storage anomaly (eq 8)", fontsize=9)
    ax.legend(fontsize=7, loc="lower left"); ax.margins(x=0.01)
    fig.tight_layout(); fig.savefig(FIGURES/"fig3_gwsa_timeseries.png", bbox_inches="tight"); plt.close(fig)

def fig_gistar():
    arr, ext, crs = read(RESULTS/"gi_star_depletion.tif")
    fig, ax = plt.subplots(figsize=(5.6, 6), dpi=150)
    vmax = np.nanpercentile(np.abs(arr), 99)
    im = ax.imshow(arr, extent=ext, cmap="RdBu_r", norm=TwoSlopeNorm(0, -vmax, vmax))
    kp_bndry_4326().boundary.plot(ax=ax, color="k", lw=0.7)
    ax.set_title("Getis-Ord Gi* depletion hotspots (z-score)", fontsize=9)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    cb = fig.colorbar(im, ax=ax, shrink=0.5); cb.set_label("Gi* z (red = depletion hotspot)", fontsize=7)
    fig.tight_layout(); fig.savefig(FIGURES/"fig4_gistar.png", bbox_inches="tight"); plt.close(fig)

def fig_depletion():
    arr, ext, crs = read(RESULTS/"gwsa_downscaled_0p05.tif")
    fig, ax = plt.subplots(figsize=(5.6, 6), dpi=150)
    im = ax.imshow(arr, extent=ext, cmap="YlOrRd_r")
    kp_bndry_4326().boundary.plot(ax=ax, color="k", lw=0.7)
    ax.set_title("Indicative downscaled groundwater trend (0.05°)", fontsize=9)
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    cb = fig.colorbar(im, ax=ax, shrink=0.5); cb.set_label("mm/yr (indicative; KP mean -3.3)", fontsize=7)
    fig.tight_layout(); fig.savefig(FIGURES/"fig5_depletion.png", bbox_inches="tight"); plt.close(fig)

def fig_exposure():
    d = pd.read_csv(RESULTS/"exposure_by_class.csv")
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=150)
    xp = np.arange(len(d)); w = 0.4
    ax.bar(xp-w/2, d["pop_pct"], w, color="#4575b4", label="Population %")
    ax.bar(xp+w/2, d["crop_pct"], w, color="#d73027", label="Cropland %")
    ax.set_xticks(xp); ax.set_xticklabels(d["label"], rotation=40, ha="right", fontsize=6)
    ax.set_ylabel("% of KP total"); ax.set_title("Water-security exposure by potential x depletion class", fontsize=9)
    ax.legend(fontsize=7)
    for i,(p,c) in enumerate(zip(d["pop_pct"], d["crop_pct"])):
        if d["class"][i]==9:
            ax.text(i, max(p,c)+1, f"{p:.0f}% / {c:.0f}%", ha="center", fontsize=6, fontweight="bold")
    fig.tight_layout(); fig.savefig(FIGURES/"fig6_exposure.png", bbox_inches="tight"); plt.close(fig)

def fig_weights():
    mc = (RESULTS/"ahp_montecarlo.txt").read_text().splitlines()
    rows = [l.strip() for l in mc if l.strip().startswith(("rainfall","ndvi","elevation","slope","twi",
            "drainage","distance","soil","lineament","lithology","lulc","geomorph"))]
    fac, mean, sd = [], [], []
    for r in rows:
        name = r.split(":")[0].strip(); vals = r.split(":")[1]
        fac.append(name); mean.append(float(vals.split("+/-")[0]))
        sd.append(float(vals.split("+/-")[1].split("(")[0]))
    o = np.argsort(mean)
    fac=[fac[i] for i in o]; mean=np.array(mean)[o]; sd=np.array(sd)[o]
    fig, ax = plt.subplots(figsize=(5.6, 4), dpi=150)
    ax.barh(fac, mean, xerr=sd, color="#2c7fb8", error_kw=dict(lw=0.8, ecolor="#333"))
    ax.set_xlabel("AHP weight (Monte-Carlo mean ± SD, 2000 draws)")
    ax.set_title("Factor weights & stability", fontsize=9); ax.tick_params(labelsize=7)
    fig.tight_layout(); fig.savefig(FIGURES/"fig7_weights.png", bbox_inches="tight"); plt.close(fig)

def main():
    figs = [fig_gwpz, fig_bivariate, fig_gwsa_ts, fig_gistar, fig_depletion, fig_exposure, fig_weights]
    for f in figs:
        try:
            f(); print(f"OK {f.__name__}")
        except Exception as e:
            print(f"FAIL {f.__name__}: {repr(e)[:160]}")

if __name__ == "__main__":
    main()
