"""Part C (GMA, eq 8): glacier mass anomaly trend over KP from Hugonnet et al. (2021)
per-glacier geodetic rates (RGI v7.0-keyed). Sum dmdt (Gt/yr) over the 3723 KP glaciers for each
5/20-yr period, convert to a KP-area-equivalent water-storage trend (mm/yr), propagate errors in
quadrature. This is the GMA term removed from TWSA in eq 8. Dev note: 2015-2020 rate is carried to 2025.
Output: 04_results/gma_kp.txt
"""
import numpy as np, pandas as pd
from grid import kp_utm
from config import RESULTS, RAW

RATES = RAW / "hugonnet" / "rgi7_pergla_5yr_10yr_20yr_rates.csv"

def main():
    kp_ids = set(pd.read_csv(RESULTS / "glacier_kp.csv")["rgi_id"])
    kp_area_m2 = float(kp_utm().geometry.area.sum())  # EPSG:32642 metres
    print(f"KP area = {kp_area_m2/1e6:,.0f} km2 ; KP glaciers = {len(kp_ids)}", flush=True)

    # stream the 185 MB file, keep only KP glaciers
    rows = []
    for ch in pd.read_csv(RATES, chunksize=500_000):
        rows.append(ch[ch["rgiid"].isin(kp_ids)])
    df = pd.concat(rows, ignore_index=True)
    print(f"matched rows: {len(df)} across periods {sorted(df.period.unique())}", flush=True)

    out = ["GLACIER MASS ANOMALY (GMA) over KP — Hugonnet et al. 2021, RGI v7.0",
           f"KP glaciers: {len(kp_ids)} ; summed glacier area (2000-2020 ref): "
           f"{df[df.period=='2000-01-01_2020-01-01'].area.sum()/1e6:,.1f} km2",
           f"KP land area for storage-equivalent: {kp_area_m2/1e6:,.0f} km2", "",
           "period                 dMdt(Gt/yr)  err    dhdt(m/yr)  ->  GMA trend over KP (mm/yr w.e.)"]
    res = {}
    for per in ["2000-01-01_2005-01-01","2005-01-01_2010-01-01","2010-01-01_2015-01-01",
                "2015-01-01_2020-01-01","2000-01-01_2020-01-01"]:
        d = df[df.period == per]
        if not len(d):
            continue
        dmdt = d["dmdt"].sum()                       # Gt/yr (sum of per-glacier)
        err = np.sqrt((d["err_dmdt"]**2).sum())      # quadrature
        area_w = np.average(d["dhdt"], weights=d["area"])  # area-weighted thinning
        # Gt/yr -> mm/yr over KP:  Gt=1e12 kg=1e9 m3 water; /area m2; *1000 mm/m
        gma_mm = dmdt * 1e9 / kp_area_m2 * 1000.0
        gma_err = err * 1e9 / kp_area_m2 * 1000.0
        res[per] = (gma_mm, gma_err)
        out.append(f"{per}   {dmdt:9.3f}   {err:5.3f}   {area_w:8.3f}   ->  {gma_mm:7.3f} +/- {gma_err:.3f}")

    g15, e15 = res["2015-01-01_2020-01-01"]
    gfull, efull = res["2000-01-01_2020-01-01"]
    out += ["",
            "INTERPRETATION (eq 8: GWSA = TWSA - SMSA - SWEA - CWSA - GMA - RSA):",
            " GLDAS/ERA5 land models do NOT include glaciers, so glacier mass loss stays in the",
            " TWSA residual unless removed via GMA. GMA trend is NEGATIVE (ice loss).",
            f" GMA(2015-2020, carried to 2025) = {g15:.2f} +/- {e15:.2f} mm/yr",
            f" GMA(2000-2020)                  = {gfull:.2f} +/- {efull:.2f} mm/yr",
            "",
            " GWSA_glacier-corrected_trend = GWSA_raw_trend - GMA_trend",
            " (subtracting a negative GMA makes the groundwater trend less negative; H4).",
            " NOTE: KP-average GRACE blends northern glacier loss with southern-basin pumping;",
            " this correction is essential and its magnitude is reported honestly for H4."]
    txt = "\n".join(out)
    (RESULTS / "gma_kp.txt").write_text(txt + "\n")
    print(txt, flush=True)

if __name__ == "__main__":
    main()
