"""Part D.5 (permitted addition): water-security exposure over KP.
 E_DW(c): population in each bivariate potential x depletion class (g_d drinking-water-dependence
          proxy = 1; per-district GW-dependence not open -> upper bound, caveated/dev-logged).
 Food:    cropland area (MODIS) by class & in the depletion hotspot.
 CR:      concentration ratio = (exposure share in Gi* depletion hotspots)/(hotspot area share),
          1000x bootstrap 95% CI over cells -> tests H6 (CR>1 and CI excludes 1).
 Time-to-threshold: scenario T=(z_thr-DTW0-v(t_now-2012))/v from Peshawar well baseline DTW, labelled.
 DW quality: % Peshawar tubewells exceeding WHO guideline values (context).
Outputs: 04_results/exposure_by_class.csv, exposure_CR.txt, time_to_threshold.txt, dw_quality.txt
"""
import numpy as np, pandas as pd, rasterio, ee, requests, io
from rasterio.warp import reproject, Resampling
from config import RESULTS, RAW, PESHAWAR_WELLS_XLSX, GEE_PROJECT, SEED

GRID = RESULTS / "bivariate_pot_dep.tif"
WORLDPOP = RAW / "worldpop" / "pak_ppp_2020_constrained.tif"
LAB = {1:"LowPot-LowDep",2:"LowPot-MedDep",3:"LowPot-HighDep",4:"MedPot-LowDep",5:"MedPot-MedDep",
       6:"MedPot-HighDep",7:"HighPot-LowDep",8:"HighPot-MedDep",9:"HighPot-HighDep"}

def load_grid():
    with rasterio.open(GRID) as s:
        biv = s.read(1); tr = s.transform; H,W = s.height, s.width; crs = s.crs
    with rasterio.open(RESULTS/"gi_star_depletion.tif") as s:
        z = s.read(1)
    with rasterio.open(RESULTS/"gwsa_downscaled_0p05.tif") as s:
        dep = s.read(1)
    return biv, z, dep, tr, H, W, crs

def pop_on_grid(tr, H, W, crs):
    dst = np.zeros((H,W), "float32")
    with rasterio.open(WORLDPOP) as src:
        reproject(rasterio.band(src,1), dst, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=tr, dst_crs=crs, resampling=Resampling.sum,
                  src_nodata=src.nodata, dst_nodata=0.0)
    dst[dst < 0] = 0
    return dst

def cropland_ha(tr, H, W, crs, bounds):
    ee.Initialize(project=GEE_PROJECT)
    region = ee.Geometry.Rectangle(list(bounds))
    lc = ee.ImageCollection("MODIS/061/MCD12Q1").filterDate("2015-01-01","2016-01-01").first().select("LC_Type1")
    crop = (lc.eq(12).Or(lc.eq(14)).reduceResolution(ee.Reducer.mean(), maxPixels=1024)
            .reproject(crs="EPSG:4326", scale=5000).rename("crop").toFloat())
    url = crop.getDownloadURL({"region":region,"scale":5000,"crs":"EPSG:4326","format":"GEO_TIFF","maxPixels":1e10})
    r = requests.get(url, timeout=300); r.raise_for_status()
    frac = np.full((H,W), np.nan, "float32")
    with rasterio.open(io.BytesIO(r.content)) as src:
        reproject(rasterio.band(src,1), frac, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=tr, dst_crs=crs, resampling=Resampling.bilinear, dst_nodata=np.nan)
    return frac   # fraction 0..1 of each 0.05 cell that is cropland

def main():
    rng = np.random.default_rng(SEED)
    biv, z, dep, tr, H, W, crs = load_grid()
    mask = np.isfinite(biv)
    lats = tr.f + (np.arange(H)+0.5)*tr.e
    cell_km2 = (0.05*111.32)*(0.05*111.32)*np.cos(np.deg2rad(lats))
    area = np.repeat(cell_km2[:,None], W, axis=1)
    bounds = (tr.c, tr.f + H*tr.e, tr.c + W*tr.a, tr.f)

    pop = pop_on_grid(tr,H,W,crs)
    crop_frac = cropland_ha(tr,H,W,crs,bounds)
    crop_km2 = np.where(np.isfinite(crop_frac), crop_frac*area, 0.0)

    # ---- exposure by bivariate class ----
    rows = []
    totpop, totarea, totcrop = pop[mask].sum(), area[mask].sum(), crop_km2[mask].sum()
    for c in range(1,10):
        m = mask & (biv==c)
        rows.append({"class":c,"label":LAB[c],"area_km2":round(area[m].sum(),0),
                     "population":int(pop[m].sum()),"pop_pct":round(100*pop[m].sum()/totpop,1),
                     "cropland_km2":round(crop_km2[m].sum(),0),
                     "crop_pct":round(100*crop_km2[m].sum()/totcrop,1)})
    ex = pd.DataFrame(rows); ex.to_csv(RESULTS/"exposure_by_class.csv", index=False)

    # ---- concentration ratio CR vs Gi* depletion hotspot (z>=1.96) ----
    hot = mask & (z >= 1.96)
    def CR(vals):
        exp_share = vals[hot].sum()/vals[mask].sum()
        area_share = area[hot].sum()/area[mask].sum()
        return exp_share/area_share, exp_share, area_share
    cr_pop,_,ash = CR(pop); cr_crop,_,_ = CR(crop_km2)
    # bootstrap over cells (resample valid cells with replacement)
    idx = np.flatnonzero(mask); hoti = hot.ravel(); ar = area.ravel()
    pr = pop.ravel(); cr = crop_km2.ravel()
    bp, bc = [], []
    for _ in range(1000):
        s = rng.choice(idx, idx.size, replace=True)
        ash_b = ar[s][hoti[s]].sum()/ar[s].sum()
        if ash_b == 0: continue
        bp.append((pr[s][hoti[s]].sum()/pr[s].sum())/ash_b)
        bc.append((cr[s][hoti[s]].sum()/cr[s].sum())/ash_b)
    pci = np.percentile(bp,[2.5,97.5]); cci = np.percentile(bc,[2.5,97.5])
    h6_pop = (cr_pop>1) and (pci[0]>1); h6_crop = (cr_crop>1) and (cci[0]>1)
    crt = ["H6 — concentration of water-security exposure in depletion hot spots (Gi* z>=1.96)",
           f"hotspot area share of KP: {100*ash:.1f}%",
           f"POPULATION  CR = {cr_pop:.2f}  95% CI [{pci[0]:.2f},{pci[1]:.2f}]  -> H6 {'SUPPORTED' if h6_pop else 'not supported'}",
           f"CROPLAND    CR = {cr_crop:.2f}  95% CI [{cci[0]:.2f},{cci[1]:.2f}]  -> H6 {'SUPPORTED' if h6_crop else 'not supported'}",
           "CR>1 means exposure is over-concentrated in depletion hot spots relative to their area.",
           "E_DW uses g_d=1 (per-district GW-dependence not open; upper bound, dev-logged); CR is",
           "ratio-based so insensitive to a uniform g_d. Depletion field INDICATIVE (dev D3)."]
    (RESULTS/"exposure_CR.txt").write_text("\n".join(crt)+"\n"); print("\n".join(crt))

    # ---- time-to-threshold scenarios (Peshawar wells baseline DTW) ----
    w = pd.read_excel(PESHAWAR_WELLS_XLSX, sheet_name="DepthToGroundwaterLevel")
    dtw0 = pd.to_numeric(w["Water Level (meter)"], errors="coerce").dropna()
    t_now, t0 = 2026, 2012
    tt = [f"TIME-TO-THRESHOLD (SCENARIO, labelled) — Peshawar tubewells (n={len(dtw0)})",
          f"baseline DTW (survey): median {dtw0.median():.1f} m, mean {dtw0.mean():.1f} m, "
          f"range {dtw0.min():.0f}-{dtw0.max():.0f} m",
          "T = (z_thr - DTW0 - v*(t_now-2012))/v ; z_thr = assumed shallow-tubewell/economic limit",
          "median years-to-threshold by decline rate v and threshold z_thr (from 2026):"]
    for zthr in (50, 80):
        line = f"  z_thr={zthr} m: "
        for v in (0.1,0.3,0.5,1.0):
            T = (zthr - dtw0 - v*(t_now-t0))/v
            Tmed = np.median(T[T>0]) if (T>0).any() else np.nan
            frac_past = 100*(dtw0 >= zthr).mean()
            line += f"v={v}: {Tmed:5.1f} yr | "
        tt.append(line + f"(already>= {zthr}m: {frac_past:.0f}% of wells)")
    tt.append("SCENARIO ONLY: v is an assumed head-decline rate (no multi-date well series, dev D3);")
    tt.append("local v may be inferred from indicative GWSA/Sy but is not an observed well trend.")
    (RESULTS/"time_to_threshold.txt").write_text("\n".join(tt)+"\n"); print("\n".join(tt))

    # ---- DW quality context vs WHO ----
    q = pd.read_excel(PESHAWAR_WELLS_XLSX, sheet_name="All Parameters")
    who = {"TDS":(1000,"TDS"),"Nitrate in mg/L":(50,"NO3"),"Total Hardness":(500,"hardness"),
           "PH":((6.5,8.5),"pH")}
    dq = ["DRINKING-WATER QUALITY CONTEXT — Peshawar tubewells vs WHO guidelines"]
    for col,(lim,nm) in who.items():
        if col not in q.columns: continue
        v = pd.to_numeric(q[col], errors="coerce").dropna()
        if nm=="pH":
            ex_pct = 100*((v<lim[0])|(v>lim[1])).mean()
            dq.append(f"  {nm}: {ex_pct:.0f}% outside {lim[0]}-{lim[1]} (median {v.median():.1f})")
        else:
            dq.append(f"  {nm}: {100*(v>lim).mean():.0f}% exceed WHO {lim} (median {v.median():.0f}, max {v.max():.0f})")
    (RESULTS/"dw_quality.txt").write_text("\n".join(dq)+"\n"); print("\n".join(dq))
    print("\nexposure_by_class.csv written")

if __name__ == "__main__":
    main()
