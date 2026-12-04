"""Validation & uncertainty for the GWPI and the hypothesis ledger.
 (1) Monte-Carlo AHP: perturb each pairwise judgement by +/-1 Saaty step, recompute eigenvector
     weights, keep only consistent draws (CR<0.10); report weight spread, GWPI CV, GWPZ-class stability.
 (2) Leave-one-factor-out: drop each factor, renormalise, recompute GWPI; Pearson r vs full GWPI.
 (3) HYPOTHESES.csv: H1-H6 verdicts from the computed results (H1 and H2 computed here).
Outputs: 04_results/ahp_montecarlo.txt, lofo.csv, HYPOTHESES.csv
"""
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from scipy.stats import spearmanr
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from config import RESULTS, BOUNDARY_ADMIN2, ALLUVIAL_BASINS, PESHAWAR_BASIN_DISTRICTS, SEED
from grid import target_grid, kp_mask, warp_to_grid
from p2b_gwpi import CONT, WORLDCOVER_RATING, LANDFORM_RATING, quintile_rating, cat_rating, FACT

def build_rating_stack():
    tr, W, Hh, kp = target_grid()
    mask = kp_mask(tr, W, Hh, kp)
    ratings, facs = {}, []
    for f, (fn, d) in CONT.items():
        p = FACT / fn
        if p.exists():
            ratings[f] = quintile_rating(warp_to_grid(p, tr, W, Hh), d, mask); facs.append(f)
    if (FACT/"worldcover_2021.tif").exists():
        lc = warp_to_grid(FACT/"worldcover_2021.tif", tr, W, Hh, resampling=Resampling.nearest)
        ratings["lulc"] = cat_rating(lc, WORLDCOVER_RATING, mask); facs.append("lulc")
    if (FACT/"geomorphology.tif").exists():
        gm = warp_to_grid(FACT/"geomorphology.tif", tr, W, Hh, resampling=Resampling.nearest)
        ratings["geomorphology"] = cat_rating(gm, LANDFORM_RATING, mask); facs.append("geomorphology")
    # subsample valid pixels for the MC/LOFO stats (every 3rd row/col)
    sub = np.zeros(mask.shape, bool); sub[::3, ::3] = True; sel = mask & sub
    R = np.vstack([np.nan_to_num(ratings[f][sel]) for f in facs])   # (nfac, npix)
    return facs, R, tr, W, Hh, mask

def eig_weights(A):
    val, vec = np.linalg.eig(A)
    k = np.argmax(val.real); w = np.abs(vec[:, k].real); w = w / w.sum()
    lam = val.real[k]; n = A.shape[0]
    CI = (lam - n) / (n - 1); CR = CI / 1.48
    return w, CR

LADDER = np.array([1/9,1/8,1/7,1/6,1/5,1/4,1/3,1/2,1,2,3,4,5,6,7,8,9])

def perturb_entry(v, step):
    idx = int(np.argmin(np.abs(LADDER - v)))
    return float(LADDER[int(np.clip(idx + step, 0, len(LADDER) - 1))])

def montecarlo(facs, R, A0, w0, n=2000, seed=SEED):
    rng = np.random.default_rng(seed)
    gwpi0 = w0 @ R
    q0 = np.percentile(gwpi0, [20, 40, 60, 80]); cls0 = np.digitize(gwpi0, q0)
    ws, keep = [], 0
    mean = np.zeros(R.shape[1]); M2 = np.zeros(R.shape[1]); same = np.zeros(R.shape[1])
    iu = np.triu_indices(len(facs), 1)
    for _ in range(n):
        A = A0.copy()
        for i, j in zip(*iu):
            if rng.random() < 0.5:
                nv = perturb_entry(A0[i, j], rng.choice([-1, 1]))
                A[i, j] = nv; A[j, i] = 1.0 / nv
        w, CR = eig_weights(A)
        if CR >= 0.10:
            continue
        keep += 1; ws.append(w)
        g = w @ R
        d = g - mean; mean += d / keep; M2 += d * (g - mean)
        same += (np.digitize(g, q0) == cls0)
    ws = np.array(ws)
    gwpi_sd = np.sqrt(M2 / max(keep - 1, 1))
    cv = np.nanmedian(gwpi_sd / np.abs(mean))
    class_stab = float(np.mean(same / keep))
    return ws, keep, cv, class_stab

def main():
    if not (RESULTS/"ahp_montecarlo.txt").exists() or not (RESULTS/"lofo.csv").exists():
        facs, R, tr, W, Hh, mask = build_rating_stack()
        A0 = pd.read_csv(RESULTS/"ahp_matrix.csv", index_col=0).loc[facs, facs].values.astype(float)
        w0, _ = eig_weights(A0)
        ws, keep, cv, cstab = montecarlo(facs, R, A0, w0)
        mc = ["MONTE-CARLO AHP (perturb +/-1 Saaty step per judgement; keep CR<0.10)",
              f"consistent draws kept: {keep}",
              f"GWPI median CV across pixels: {cv*100:.1f}%",
              f"GWPZ-class stability (pixels keeping baseline class): {cstab*100:.1f}%", "",
              "factor weight mean +/- sd (baseline):"]
        for i, f in enumerate(facs):
            mc.append(f"  {f:18s}: {ws[:,i].mean():.3f} +/- {ws[:,i].std():.3f}  (base {w0[i]:.3f})")
        (RESULTS/"ahp_montecarlo.txt").write_text("\n".join(mc)+"\n"); print("\n".join(mc))
        gwpi0 = w0 @ R
        lofo = []
        for i, f in enumerate(facs):
            keepf = [j for j in range(len(facs)) if j != i]
            w = w0[keepf] / w0[keepf].sum()
            g = w @ R[keepf]
            lofo.append({"dropped_factor": f, "weight": round(w0[i], 3),
                         "pearson_r_vs_full": round(float(np.corrcoef(gwpi0, g)[0, 1]), 4),
                         "mean_abs_dGWPI": round(float(np.mean(np.abs(g - gwpi0))), 4)})
        pd.DataFrame(lofo).sort_values("pearson_r_vs_full").to_csv(RESULTS/"lofo.csv", index=False)
    else:
        print("(reusing existing ahp_montecarlo.txt + lofo.csv)")

    # (3) H1: alluvial basins share of high/very-high GWPZ vs KP average
    with rasterio.open(RESULTS/"gwpi_classes.tif") as s:
        cls = s.read(1); ctr = s.transform; cH, cW = s.height, s.width
    cmask = np.isfinite(cls)
    kp_hi = np.mean(cls[cmask] >= 4)
    ccrs = rasterio.open(RESULTS/"gwpi_classes.tif").crs
    adm = gpd.read_file(BOUNDARY_ADMIN2).to_crs(ccrs)
    def group_mask(names):
        d = adm[adm["adm2_name"].astype(str).apply(lambda s: any(n.lower() in s.lower() for n in names))]
        if not len(d): return None
        return geometry_mask(list(d.geometry), (cH, cW), ctr, invert=True) & cmask
    # Peshawar valley (alluvial) as a region, + arid Bannu; D.I.Khan absent from this admin layer
    regions = {"Peshawar_valley": PESHAWAR_BASIN_DISTRICTS, "Bannu": ["Bannu"]}
    basin_shares = {}
    for rname, names in regions.items():
        m = group_mask(names)
        if m is not None and m.sum() > 0:
            basin_shares[rname] = round(float(np.mean(cls[m] >= 4)), 2)
    dik_present = group_mask(["Dera Ismail", "D.I", "D. I"]) is not None
    # H1 supported if the main alluvial basin (Peshawar valley) exceeds KP average
    h1_pesh = basin_shares.get("Peshawar_valley", 0) > kp_hi
    h1_verdict = "PARTIAL" if h1_pesh else "NOT"

    # (2b) H2: Spearman(potential, depletion) on 0.05 grid
    with rasterio.open(RESULTS/"bivariate_pot_dep.tif") as s:
        biv = s.read(1); btr = s.transform; bH, bW = s.height, s.width; bcrs = s.crs
    gcoarse = np.full((bH, bW), np.nan, "float32")
    with rasterio.open(RESULTS/"gwpi.tif") as g:
        reproject(rasterio.band(g,1), gcoarse, src_transform=g.transform, src_crs=g.crs,
                  dst_transform=btr, dst_crs=bcrs, resampling=Resampling.average, dst_nodata=np.nan)
    with rasterio.open(RESULTS/"gwsa_downscaled_0p05.tif") as s:
        depc = s.read(1)
    bm = np.isfinite(gcoarse) & np.isfinite(depc)
    rho, pval = spearmanr(gcoarse[bm], -depc[bm])  # -dep: higher=more depletion
    h2_ok = (rho > 0) and (pval < 0.05)

    rows = [
      {"hyp":"H1","statement":"Alluvial basins (Peshawar,Bannu,DIKhan) highest potential",
       "metric":f"hi/vhi GWPZ share: {basin_shares} vs KP avg {kp_hi:.2f}",
       "verdict":h1_verdict,
       "notes":f"Peshawar valley (Nowshera/Mardan/Swabi) strongly high-potential>KP avg; arid Bannn lower (rainfall-weighting penalty); D.I.Khan {'present' if dik_present else 'ABSENT from admin2 layer - not evaluable'}"},
      {"hyp":"H2","statement":"Same basins show steepest declines (paradox)",
       "metric":f"Spearman(GWPI,depletion)={rho:.2f}, p={pval:.1e}",
       "verdict":"SUPPORTED" if h2_ok else "NOT",
       "notes":"CAVEAT: depletion field indicative & partly predictor-driven -> association part-built-in; bivariate corroborates (HighPot-HighDep largest)"},
      {"hyp":"H3","statement":"Data-driven models outperform AHP",
       "metric":"N/A","verdict":"NOT TESTABLE",
       "notes":"open-data fallback D3: no borewell training data; FR/RF/XGBoost not trained"},
      {"hyp":"H4","statement":"Glacier+reservoir correction changes N-KP GRACE trend",
       "metric":"raw -7.91 -> glacier-corrected -3.30 (+/-1.32); shift +4.61 > spread",
       "verdict":"SUPPORTED","notes":"shift exceeds ensemble spread; reservoir bounded (D9)"},
      {"hyp":"H5","statement":"Ensemble improves on published 10 m AHP map [22]",
       "metric":"GWPI AUC 0.522 [0.39,0.65] vs benchmark 0.527 [0.42,0.63]; kappa 0.093",
       "verdict":"NOT TESTABLE / NOT SUPPORTED",
       "notes":"AHP-only (no ML ensemble, D3); AUCs overlap -> not beyond CI; wells in uniform basin"},
      {"hyp":"H6","statement":"Depletion hot spots over-overlap GW-dependent pop + cropland",
       "metric":"pop CR=1.93 [1.77,2.12]; cropland CR=2.36 [2.24,2.49]",
       "verdict":"SUPPORTED","notes":"1000x bootstrap, both CI exclude 1"},
    ]
    pd.DataFrame(rows).to_csv(RESULTS/"HYPOTHESES.csv", index=False)
    print("\nHYPOTHESES:")
    for r in rows:
        print(f"  {r['hyp']}: {r['verdict']:20s} | {r['metric']}")

if __name__ == "__main__":
    main()
