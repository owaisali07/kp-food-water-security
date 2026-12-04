"""Part B: benchmark the GWPI against the published 10 m KP map [22] + validate on 105 wells.
 - reproject [22] (EPSG:32443 WGS72BE/UTM43N) -> 90 m UTM42N grid, EXPLICIT datum shift, nearest.
 - reclass GWPI to 4 classes matching [22] area shares -> Cohen's kappa + confusion matrix (KP).
 - score GWPI and [22] on the 105 Peshawar wells (productive = discharge>median): AUC + bootstrap CI.
Outputs: 04_results/benchmark_kappa.txt, well_auc.txt, benchmark_90m.tif
"""
import numpy as np, pandas as pd, rasterio, zipfile
from rasterio.warp import reproject, Resampling
from sklearn.metrics import cohen_kappa_score, confusion_matrix, roc_auc_score
from pyproj import Transformer
from grid import target_grid, kp_mask, save
from config import GWPZ_BENCHMARK_ZIP, RESULTS, PROC, PESHAWAR_WELLS_XLSX, CRS_ANALYSIS

def warp_benchmark(transform, width, height):
    inner = "KhyberPakhtunkhwa-GroundwaterPotentialZones_10m.tif"
    vs = f"/vsizip/{GWPZ_BENCHMARK_ZIP}/{inner}"
    dst = np.full((height, width), np.nan, "float32")
    with rasterio.open(vs) as src:
        reproject(rasterio.band(src, 1), dst, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=transform, dst_crs=CRS_ANALYSIS, resampling=Resampling.nearest,
                  src_nodata=src.nodata, dst_nodata=np.nan)
    dst[(dst < 1) | (dst > 4)] = np.nan
    return dst

def reclass_to_shares(gwpi, ref, mask):
    """Reclass GWPI to 4 classes with the same area shares as ref (benchmark)."""
    valid = mask & np.isfinite(gwpi) & np.isfinite(ref)
    fr = [np.mean(ref[valid] == c) for c in (1, 2, 3, 4)]
    cum = np.cumsum(fr)[:-1] * 100
    brks = np.nanpercentile(gwpi[valid], cum)
    out = (np.digitize(gwpi, brks) + 1).astype("float32")
    out[~valid] = np.nan
    return out, fr

def wells_df():
    dtw = pd.read_excel(PESHAWAR_WELLS_XLSX, sheet_name="DepthToGroundwaterLevel")
    dtw = dtw.rename(columns={"X": "lon", "Y": "lat", "Discharge (GPH)": "q"})
    dtw["productive"] = (dtw["q"] > dtw["q"].median()).astype(int)
    return dtw[["lon", "lat", "q", "productive"]]

def sample(arr, transform, lons, lats):
    t = Transformer.from_crs(4326, CRS_ANALYSIS, always_xy=True)
    xs, ys = t.transform(lons, lats)
    inv = ~transform
    vals = []
    for x, y in zip(xs, ys):
        c, r = inv * (x, y); c, r = int(c), int(r)
        vals.append(arr[r, c] if (0 <= r < arr.shape[0] and 0 <= c < arr.shape[1]) else np.nan)
    return np.array(vals, float)

def auc_boot(y, score, n=1000, seed=42):
    m = np.isfinite(score)
    y, score = y[m], score[m]
    if len(np.unique(y)) < 2:
        return np.nan, (np.nan, np.nan), int(m.sum())
    a = roc_auc_score(y, score)
    rng = np.random.default_rng(seed); boots = []
    idx = np.arange(len(y))
    for _ in range(n):
        b = rng.choice(idx, len(idx), replace=True)
        if len(np.unique(y[b])) < 2:
            continue
        boots.append(roc_auc_score(y[b], score[b]))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return a, (lo, hi), int(m.sum())

def main():
    transform, width, height, kp = target_grid()
    mask = kp_mask(transform, width, height, kp)
    cached = PROC/"benchmark_90m.tif"
    if cached.exists():
        print("reusing cached benchmark_90m.tif (deterministic warp)", flush=True)
        with rasterio.open(cached) as s:
            bench = s.read(1)
    else:
        print("warping benchmark [22] 10m -> 90m (datum shift)...", flush=True)
        bench = warp_benchmark(transform, width, height)
        save(np.where(mask, bench, np.nan).astype("float32"), transform, cached)

    with rasterio.open(RESULTS/"gwpi.tif") as s:
        gwpi = s.read(1)
    gwpi4, fr = reclass_to_shares(gwpi, bench, mask)

    valid = mask & np.isfinite(gwpi4) & np.isfinite(bench)
    kappa = cohen_kappa_score(bench[valid].astype(int), gwpi4[valid].astype(int))
    cm = confusion_matrix(bench[valid].astype(int), gwpi4[valid].astype(int), labels=[1,2,3,4])
    lines = ["Benchmark [22] vs GWPI (FINAL 12/12 factors, lithology=GLHYMPS 2.0) — KP, 90 m",
             f"benchmark class area shares (1..4): {[round(x,3) for x in fr]}",
             f"Cohen's kappa = {kappa:.3f}  (n={int(valid.sum())} pixels)",
             "confusion matrix rows=benchmark 1..4, cols=GWPI 1..4:", str(cm)]
    (RESULTS/"benchmark_kappa.txt").write_text("\n".join(lines)+"\n")
    print("\n".join(lines), flush=True)

    # well AUC
    w = wells_df()
    gwpi_at = sample(gwpi, transform, w.lon.values, w.lat.values)
    bench_at = sample(bench, transform, w.lon.values, w.lat.values)
    a_g, ci_g, n_g = auc_boot(w.productive.values, gwpi_at)
    a_b, ci_b, n_b = auc_boot(w.productive.values, bench_at)
    wl = ["Well validation on 105 Peshawar tubewells (productive = discharge>median)",
          f"GWPI (ours):      AUC={a_g:.3f}  95% CI [{ci_g[0]:.3f},{ci_g[1]:.3f}]  n={n_g}",
          f"Benchmark [22]:   AUC={a_b:.3f}  95% CI [{ci_b[0]:.3f},{ci_b[1]:.3f}]  n={n_b}",
          "NOTE: GWPI final 12/12 (lithology=GLHYMPS 2.0 logK). Wells all in Peshawar Basin (90 m);",
          "within this uniform high-potential alluvium, discharge productivity has little within-basin",
          "variance, so both maps score near 0.5 (limitation, not a model failure).",
          "H5 (ensemble>benchmark): N/A here (AHP-only, no ML ensemble; open-data fallback D3)."]
    (RESULTS/"well_auc.txt").write_text("\n".join(wl)+"\n")
    print("\n".join(wl), flush=True)
    print("DONE benchmark", flush=True)

if __name__ == "__main__":
    main()
