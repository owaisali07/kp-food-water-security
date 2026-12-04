"""Part C (2/3): build KP-area-mean monthly storage series from GLDAS-2.1 Noah.
Streams each monthly nc4 (bearer), subsets to KP polygon, computes area-weighted mean of
soil moisture (4 layers) + SWE + canopy (all kg/m2 = mm), then discards the file.
Output: 04_results/gldas_noah_kp_series.csv  (SMSA/SWEA/CWSA source for eq 8).
"""
import os, numpy as np, pandas as pd, xarray as xr, geopandas as gpd
from shapely.geometry import Point
import edl
from config import RESULTS, BOUNDARY_ADMIN1

KP_NAMES = {"Khyber Pakhtunkhwa", "N.W.F.P.", "NWFP"}
VARS = ["SoilMoi0_10cm_inst", "SoilMoi10_40cm_inst", "SoilMoi40_100cm_inst",
        "SoilMoi100_200cm_inst", "SWE_inst", "CanopInt_inst"]
TMP = RESULTS.parent / "02_data_processed" / "_gldas_tmp.nc4"

def kp_poly():
    g = gpd.read_file(BOUNDARY_ADMIN1).to_crs(4326)
    col = next(c for c in g.columns if g[c].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower()).any())
    return g[g[col].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower())].union_all()

def build_mask(ds, poly):
    la = ds.lat.values; lo = ds.lon.values
    minx, miny, maxx, maxy = poly.bounds
    iy = np.where((la >= miny) & (la <= maxy))[0]
    ix = np.where((lo >= minx) & (lo <= maxx))[0]
    m = np.array([[poly.contains(Point(lo[j], la[i])) for j in ix] for i in iy])
    w = np.cos(np.deg2rad(la[iy]))[:, None] * m
    return iy, ix, w

def main():
    poly = kp_poly()
    s = edl.session()
    g = edl.cmr_granules("GLDAS_NOAH025_M", version="2.1",
                         temporal="2002-04-01T00:00:00Z,2026-12-31T23:59:59Z")
    urls = sorted(u for _, us in g for u in us if u.endswith(".nc4"))
    print(f"{len(urls)} GLDAS months to process", flush=True)
    iy = ix = w = None
    rows = []
    for k, url in enumerate(urls):
        name = url.split("/")[-1]
        try:
            with s.get(url, stream=True, timeout=300) as r:
                r.raise_for_status()
                with open(TMP, "wb") as f:
                    for c in r.iter_content(1 << 20):
                        f.write(c)
            ds = xr.open_dataset(TMP)
            if iy is None:
                iy, ix, w = build_mask(ds, poly); wsum = w.sum()
            rec = {"file": name}
            # date from filename AYYYYMM
            ym = name.split(".A")[1][:6]; rec["date"] = f"{ym[:4]}-{ym[4:6]}-01"
            total = 0.0
            for v in VARS:
                arr = ds[v].isel(time=0, lat=iy, lon=ix).values
                val = float(np.nansum(arr * w) / wsum)
                rec[v] = val; total += val
            rec["total_mm"] = total
            rows.append(rec)
            ds.close()
            if k % 24 == 0:
                print(f"  {k}/{len(urls)} {rec['date']} total={total:.1f} mm", flush=True)
        except Exception as e:
            print(f"  SKIP {name}: {type(e).__name__} {str(e)[:60]}", flush=True)
    df = pd.DataFrame(rows).sort_values("date")
    df.to_csv(RESULTS / "gldas_noah_kp_series.csv", index=False)
    if os.path.exists(TMP):
        os.remove(TMP)
    print(f"DONE: {len(df)} months -> gldas_noah_kp_series.csv", flush=True)

if __name__ == "__main__":
    main()
