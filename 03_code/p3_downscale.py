"""Part C: statistical (Random Forest) downscaling of the GRACE groundwater-storage trend to 0.05 deg.
GRACE truly constrains only the KP-area-mean trend (native ~3 deg); this produces an INDICATIVE
0.05 deg field by learning how the CSR mascon per-cell TWSA trend co-varies with fine groundwater-
stress predictors (rainfall, cropland fraction, population density, elevation) across the Indus-
lowland domain, predicting at 0.05 deg over KP, then RESCALING so the KP-area-weighted mean equals the
glacier-corrected GWSA trend (-3.30 mm/yr). Indicative only (no observation wells; dev D3).
One GEE call -> 0.05 deg predictor stack over the domain; CSR trend + RF are local. Seed fixed.
Output: 04_results/gwsa_downscaled_0p05.tif, 04_results/downscale_report.txt
"""
import numpy as np, pandas as pd, xarray as xr, rasterio, ee, requests, io
from rasterio.transform import from_origin
from sklearn.ensemble import RandomForestRegressor
import pymannkendall as mk
from config import RAW, RESULTS, GEE_PROJECT, SEED
from p3_grace_trend import harmonic_deseason
from p3_gwsa import grace_times

CSR = RAW / "grace_csr" / "CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections.nc"
DOMAIN = (66.0, 26.0, 76.0, 37.0)   # lon0, lat0, lon1, lat1  (Indus plain + KP)
KP_BBOX = (69.0, 31.0, 74.3, 37.0)
RES = 0.05
GWSA_KP_MEAN = -3.30                 # glacier-corrected KP GWSA trend (mm/yr), target mean

def csr_cell_trends():
    ds = xr.open_dataset(CSR, decode_times=False)
    t = pd.to_datetime(grace_times(ds))
    ty = t.year + (t.dayofyear - 1) / 365.25
    lon = ds.lon.values.copy(); lon = np.where(lon > 180, lon - 360, lon)
    la, lo = ds.lat.values, lon
    jx = np.where((lo >= DOMAIN[0]) & (lo <= DOMAIN[2]))[0]
    iy = np.where((la >= DOMAIN[1]) & (la <= DOMAIN[3]))[0]
    arr = ds["lwe_thickness"].isel(lat=iy, lon=jx).values * 10.0  # cm->mm
    rows = []
    for a, yy in enumerate(iy):
        for b, xx in enumerate(jx):
            y = arr[:, a, b]
            if np.isfinite(y).sum() < 60:
                continue
            des = harmonic_deseason(ty.values, np.nan_to_num(y, nan=np.nanmean(y)))
            s = mk.sens_slope(des).slope / np.median(np.diff(ty.values))
            rows.append((lo[xx], la[yy], s))
    return pd.DataFrame(rows, columns=["lon", "lat", "trend"])

def gee_predictor_stack():
    ee.Initialize(project=GEE_PROJECT)
    region = ee.Geometry.Rectangle(list(DOMAIN))
    chirps = (ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate("2002-01-01", "2021-01-01")
              .select("precipitation").sum().divide(19).rename("rain"))          # mm/yr mean
    # cropland fraction from MODIS MCD12Q1 (500 m) IGBP classes 12 (cropland) & 14 (crop mosaic)
    lc = ee.ImageCollection("MODIS/061/MCD12Q1").filterDate("2015-01-01", "2016-01-01").first().select("LC_Type1")
    crop = (lc.eq(12).Or(lc.eq(14)).reduceResolution(ee.Reducer.mean(), maxPixels=1024)
            .reproject(crs="EPSG:4326", scale=5000).rename("crop"))
    pop = (ee.ImageCollection("CIESIN/GPWv411/GPW_Population_Density")
           .filter(ee.Filter.stringContains("system:index", "2015")).first().rename("pop"))
    elev = ee.Image("USGS/SRTMGL1_003").rename("elev")
    stack = chirps.addBands(crop).addBands(pop).addBands(elev).toFloat()
    url = stack.getDownloadURL({"region": region, "scale": 5000, "crs": "EPSG:4326",
                                "format": "GEO_TIFF", "maxPixels": 1e10})
    r = requests.get(url, timeout=300); r.raise_for_status()
    return io.BytesIO(r.content)

def main():
    rng = SEED
    cells = csr_cell_trends()
    print(f"CSR domain cells with trend: {len(cells)}", flush=True)

    with rasterio.open(gee_predictor_stack()) as src:
        P = src.read().astype("float64")      # (4, H, W): rain, crop, pop, elev
        tr = src.transform; H, W = src.height, src.width
        names = ["rain", "crop", "pop", "elev"]
    def px(lon, lat):
        c, r = ~tr * (lon, lat); return int(r), int(c)

    # training features at CSR cell centers (0.25deg): mean of fine predictors in the cell
    X, y = [], []
    for _, row in cells.iterrows():
        r0, c0 = px(row.lon - 0.125, row.lat + 0.125); r1, c1 = px(row.lon + 0.125, row.lat - 0.125)
        r0, r1 = sorted((r0, r1)); c0, c1 = sorted((c0, c1))
        r0, c0 = max(r0, 0), max(c0, 0); r1, c1 = min(r1, H - 1), min(c1, W - 1)
        block = P[:, r0:r1 + 1, c0:c1 + 1].reshape(4, -1)
        feat = np.nanmean(block, axis=1)
        if np.all(np.isfinite(feat)):
            X.append(feat); y.append(row.trend)
    X = np.array(X); y = np.array(y)
    # train on lowland pattern (elev<1500) where TWSA~GWSA; drop implausible/noisy mascon cells
    print(f"CSR lowland-y percentiles [1,5,50,95,99]: "
          f"{np.round(np.percentile(y[X[:,3]<1500],[1,5,50,95,99]),2)}", flush=True)
    low = (X[:, 3] < 1500) & (y > -50) & (y < 10)
    rf = RandomForestRegressor(n_estimators=400, min_samples_leaf=3, random_state=rng, n_jobs=-1)
    rf.fit(X[low], y[low])
    r2 = rf.score(X[low], y[low])
    imp = dict(zip(names, np.round(rf.feature_importances_, 3)))

    # predict at every 0.05 deg pixel, clip to KP bbox window
    rr0, cc0 = px(KP_BBOX[0], KP_BBOX[3]); rr1, cc1 = px(KP_BBOX[2], KP_BBOX[1])
    rr0, rr1 = sorted((rr0, rr1)); cc0, cc1 = sorted((cc0, cc1))
    rr0, cc0 = max(rr0, 0), max(cc0, 0); rr1, cc1 = min(rr1, H - 1), min(cc1, W - 1)
    win = P[:, rr0:rr1 + 1, cc0:cc1 + 1]
    hh, ww = win.shape[1], win.shape[2]
    flat = win.reshape(4, -1).T
    ok = np.all(np.isfinite(flat), axis=1)
    pred = np.full(flat.shape[0], np.nan)
    pred[ok] = rf.predict(flat[ok])
    # robust clip to the 2-98th pct of training trends (reject noisy mascon edge cells)
    ylo, yhi = np.percentile(y[low], [2, 98])
    pred = np.clip(pred, ylo, yhi).reshape(hh, ww)

    # mask to KP polygon & rescale area-mean to the GRACE-constrained glacier-corrected trend
    from p3_grace_trend import kp_geom
    from shapely.geometry import Point
    poly = kp_geom()
    x0 = tr.c + cc0 * tr.a; y0 = tr.f + rr0 * tr.e
    wtr = from_origin(x0, y0, RES, RES)
    lons = x0 + (np.arange(ww) + 0.5) * RES
    lats = y0 - (np.arange(hh) + 0.5) * RES
    inkp = np.array([[poly.contains(Point(lo, la)) for lo in lons] for la in lats])
    pred[~inkp] = np.nan
    w = np.cos(np.deg2rad(lats))[:, None] * np.isfinite(pred)
    cur = np.nansum(pred * w) / np.nansum(w)

    # (1) PRIMARY: relative depletion-pressure quintiles 1 (least) .. 5 (most depleting) -- for Part D
    fin = np.isfinite(pred)
    qs = np.nanpercentile(pred[fin], [20, 40, 60, 80])
    rel = np.full(pred.shape, np.nan, "float32")
    rel[fin] = 5 - np.digitize(pred[fin], qs)      # most-negative trend -> class 5 (most depleting)
    # (2) ILLUSTRATIVE absolute: preserve pattern, set KP area-mean to -3.3, bound to plausible range
    absf = np.clip(pred - cur + GWSA_KP_MEAN, -25.0, 2.0).astype("float32")
    absf[~fin] = np.nan

    for name, arr in [("gwsa_downscaled_rel_0p05.tif", rel), ("gwsa_downscaled_0p05.tif", absf)]:
        with rasterio.open(RESULTS / name, "w", driver="GTiff", height=hh, width=ww, count=1,
                           dtype="float32", crs="EPSG:4326", transform=wtr, nodata=np.nan,
                           compress="deflate") as d:
            d.write(arr, 1)

    v = absf[np.isfinite(absf)]
    rep = ["INDICATIVE RF downscaling of GRACE groundwater-storage trend to 0.05 deg over KP",
           f"training: {int(low.sum())} CSR lowland cells (elev<1500 m), RF 400 trees, seed {rng}",
           f"in-sample R2 (lowland pattern): {r2:.2f}; feature importance: {imp}",
           f"robust clip bounds (CSR 2-98 pct): {ylo:.2f} .. {yhi:.2f} mm/yr",
           f"PRIMARY output = relative depletion-pressure quintiles (gwsa_downscaled_rel_0p05.tif)",
           f"ILLUSTRATIVE absolute field: {v.min():.2f} .. {v.max():.2f} mm/yr, KP-mean set to {GWSA_KP_MEAN}",
           "INDICATIVE ONLY: GRACE (~3 deg) cannot resolve sub-KP structure. The field redistributes the",
           "GRACE-constrained KP-mean (-3.3 mm/yr, glacier-corrected) by groundwater-stress predictors;",
           "per-pixel absolute magnitudes are illustrative, not observed. No well validation (dev D3)."]
    (RESULTS / "downscale_report.txt").write_text("\n".join(rep) + "\n")
    print("\n".join(rep))

if __name__ == "__main__":
    main()
