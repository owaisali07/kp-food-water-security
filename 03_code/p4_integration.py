"""Part D: integrate potential (GWPI) and depletion (downscaled GWSA) over KP.
 (1) Bivariate 3x3 potential x depletion map ("paradox" map) + area table.
 (2) Getis-Ord Gi* hotspot analysis of the depletion field (manual, fixed 0.25 deg window).
 (3) Management zones: managed-aquifer-recharge (MAR) priority and abstraction-control priority.
 (4) District (admin2) zonal summary of potential, depletion and dominant bivariate class.
Integration grid = the 0.05 deg depletion grid (EPSG:4326); GWPI warped in by area-average.
Outputs: 04_results/bivariate_pot_dep.tif, gi_star_depletion.tif, mgmt_zones.tif,
         district_summary.csv, integration_report.txt
"""
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.warp import reproject, Resampling
from rasterio.features import geometry_mask
from scipy.ndimage import uniform_filter
from config import RESULTS, BOUNDARY_ADMIN2, CRS_ANALYSIS

KP = {"Khyber Pakhtunkhwa", "N.W.F.P.", "NWFP"}
DEP_ABS = RESULTS / "gwsa_downscaled_0p05.tif"

def tercile(v, mask):
    q = np.nanpercentile(v[mask], [33.333, 66.667])
    c = np.digitize(v, q).astype("float32") + 1   # 1,2,3
    c[~mask] = np.nan
    return c, q

def gi_star(x, mask, k=5):
    """Getis-Ord Gi* z-scores on a regular grid, box window size k (odd), self included."""
    x0 = np.where(mask, x, 0.0)
    m = mask.astype("float32")
    kk = k * k
    Wsum = uniform_filter(m, size=k, mode="constant") * kk          # # valid neighbours
    Lsum = uniform_filter(x0, size=k, mode="constant") * kk         # sum of x in window
    n = int(mask.sum())
    xb = x[mask].mean()
    S = np.sqrt((x[mask] ** 2).mean() - xb ** 2)
    denom = S * np.sqrt(np.maximum((n * Wsum - Wsum ** 2) / (n - 1), 1e-9))
    z = (Lsum - xb * Wsum) / denom
    z[~mask] = np.nan
    return z

def main():
    with rasterio.open(DEP_ABS) as s:
        dep = s.read(1); tr = s.transform; H, W = s.height, s.width; crs = s.crs
    mask = np.isfinite(dep)

    # warp GWPI (UTM 90 m) -> 0.05 deg grid by area-average
    gwpi = np.full((H, W), np.nan, "float32")
    with rasterio.open(RESULTS / "gwpi.tif") as g:
        reproject(rasterio.band(g, 1), gwpi, src_transform=g.transform, src_crs=g.crs,
                  dst_transform=tr, dst_crs=crs, resampling=Resampling.average, dst_nodata=np.nan)
    mask &= np.isfinite(gwpi)

    # (1) bivariate 3x3: potential tercile (1 low..3 high) x depletion tercile (1 low..3 high depletion)
    pot, pq = tercile(gwpi, mask)                      # high GWPI = high potential
    depl, dq = tercile(-dep, mask)                     # -dep: more negative trend -> higher depletion class
    biv = ((pot - 1) * 3 + depl).astype("float32"); biv[~mask] = np.nan  # 1..9

    # cell area km2 (cos-lat) per row
    lats = tr.f + (np.arange(H) + 0.5) * tr.e
    cell_km2 = (0.05 * 111.32) * (0.05 * 111.32) * np.cos(np.deg2rad(lats))
    area = np.repeat(cell_km2[:, None], W, axis=1)

    LAB = {1: "LowPot-LowDep", 2: "LowPot-MedDep", 3: "LowPot-HighDep",
           4: "MedPot-LowDep", 5: "MedPot-MedDep", 6: "MedPot-HighDep",
           7: "HighPot-LowDep", 8: "HighPot-MedDep", 9: "HighPot-HighDep"}
    rep = ["PART D — bivariate potential x depletion over KP (0.05 deg integration grid)",
           f"GWPI terciles: {np.round(pq,2)} ; depletion(-trend) terciles: {np.round(dq,2)}",
           "bivariate class areas (km2 and % of KP):"]
    tot = area[mask].sum()
    for code in range(1, 10):
        a = area[(biv == code)].sum()
        rep.append(f"  {code} {LAB[code]:16s}: {a:8.0f} km2 ({100*a/tot:4.1f}%)")

    # (2) Gi* hotspot on depletion (use -dep so hot = depleting). k=5 ~ 0.25 deg window
    z = gi_star(-dep, mask, k=5)
    hot = np.full((H, W), np.nan, "float32")
    hot[mask] = 0
    hot[mask & (z >= 1.96)] = 1; hot[mask & (z >= 2.58)] = 2      # hot 95/99%
    hot[mask & (z <= -1.96)] = -1; hot[mask & (z <= -2.58)] = -2  # cold
    ha = {lab: area[(hot == v)].sum() for lab, v in
          [("hot99", 2), ("hot95", 1), ("cold95", -1), ("cold99", -2)]}
    rep += ["", "Getis-Ord Gi* hotspots of depletion (0.25 deg window):",
            f"  significant DEPLETION hotspots: {ha['hot95']+ha['hot99']:.0f} km2 "
            f"(99%: {ha['hot99']:.0f}); recovery/cold spots: {ha['cold95']+ha['cold99']:.0f} km2"]

    # (3) management zones:
    #   3 = MAR priority (high potential & high depletion: transmissive + accommodation space)
    #   2 = abstraction control (high depletion, lower potential: stressed, limited buffer)
    #   1 = resource opportunity (high potential & low depletion)
    #   0 = monitor/other
    zones = np.zeros((H, W), "float32")
    zones[(pot == 3) & (depl == 3)] = 3
    zones[(pot <= 2) & (depl == 3)] = 2
    zones[(pot == 3) & (depl == 1)] = 1
    zones[~mask] = np.nan
    zrep = {3: "MAR priority (HighPot-HighDep)", 2: "Abstraction control (LowerPot-HighDep)",
            1: "Resource opportunity (HighPot-LowDep)"}
    rep += ["", "Management zones (area km2):"]
    for v in (3, 2, 1):
        rep.append(f"  {zrep[v]}: {area[(zones==v)].sum():.0f} km2")

    for name, arr in [("bivariate_pot_dep.tif", biv), ("gi_star_depletion.tif", z.astype("float32")),
                      ("mgmt_zones.tif", zones)]:
        with rasterio.open(RESULTS / name, "w", driver="GTiff", height=H, width=W, count=1,
                           dtype="float32", crs=crs, transform=tr, nodata=np.nan,
                           compress="deflate") as d:
            d.write(arr.astype("float32"), 1)

    # (4) district (admin2) zonal summary for KP
    adm = gpd.read_file(BOUNDARY_ADMIN2).to_crs(4326)
    kp = adm[adm["adm1_name"].astype(str).apply(lambda s: s in KP or "khyber" in s.lower())]
    rows = []
    for _, d in kp.iterrows():
        dm = geometry_mask([d.geometry], (H, W), tr, invert=True) & mask
        if dm.sum() == 0:
            continue
        dominant = int(pd.Series(biv[dm]).mode().iloc[0])
        rows.append({"district": d["adm2_name"],
                     "mean_GWPI": round(float(np.nanmean(gwpi[dm])), 3),
                     "mean_depletion_mm_yr": round(float(np.nanmean(dep[dm])), 2),
                     "pct_depletion_hotspot": round(100 * float((z[dm] >= 1.96).mean()), 1),
                     "dominant_biv_class": f"{dominant} {LAB[dominant]}",
                     "area_km2": round(float(area[dm].sum()), 0)})
    ds = pd.DataFrame(rows).sort_values("mean_depletion_mm_yr")
    ds.to_csv(RESULTS / "district_summary.csv", index=False)
    rep += ["", f"district summary: {len(ds)} KP districts -> district_summary.csv",
            "most-depleting districts (mean indicative GWSA, mm/yr):"]
    for _, r in ds.head(6).iterrows():
        rep.append(f"  {r.district:16s} {r.mean_depletion_mm_yr:+.2f}  GWPI {r.mean_GWPI:.2f}  "
                   f"[{r.dominant_biv_class}]")
    txt = "\n".join(rep)
    (RESULTS / "integration_report.txt").write_text(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
