"""Part C (3/3): eq-8 GWSA = TWSA - (soil moisture + snow + canopy) anomalies.
4-member ensemble = {JPL, CSR} mascons x {GLDAS-2.1 Noah, ERA5-Land}. Spread = GWSA uncertainty.
NOTE: this run is WITHOUT glacier (GMA) and reservoir (RSA) corrections (those datasets pending).
      H4 (with vs without correction) is completed once glacier dh/dt + reservoir are added.
Common baseline for anomalies: 2004.0-2009.999 (GRACE mascon baseline).
Gaps not interpolated. Reported at KP scale only (GRACE native ~3 deg).
"""
import numpy as np, pandas as pd, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import pymannkendall as mk
from config import RAW, RESULTS, FIGURES
from p3_grace_trend import kp_geom, kp_weighted_series, harmonic_deseason, pettitt
from p3_gldas_kp import build_mask

BASE0, BASE1 = 2004.0, 2010.0
JPL = RAW/"grace_jpl"/"GRCTellus.JPL.200204_202609.GLO.RL06.3M.MSCNv04CRI.nc"
CSR = RAW/"grace_csr"/"CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections.nc"
ERA = RAW/"era5_land"/"era5land_kp_monthly_2002_2026.nc"

def to_ym_df(dates, values, col):
    idx = pd.DatetimeIndex(pd.to_datetime(np.asarray(dates)))
    d = pd.DataFrame({"ym": idx.strftime("%Y-%m"), col: np.asarray(values)})
    return d.groupby("ym", as_index=False)[col].mean()

def decyr(ym):  # 'YYYY-MM' -> decimal year (mid-month)
    y = ym.str[:4].astype(int); m = ym.str[5:7].astype(int)
    return y + (m - 0.5) / 12.0

def grace_times(ds):
    t = np.asarray(ds.time.values)
    if np.issubdtype(t.dtype, np.datetime64):
        return t
    # numeric -> decode via units attr (CSR mascon: 'days since 2002-01-01')
    units = ds.time.attrs.get("units", "days since 2002-01-01")
    ref = units.split("since")[-1].strip() if "since" in units else "2002-01-01"
    unit = "D" if "day" in units.lower() else ("h" if "hour" in units.lower() else "D")
    return (pd.to_datetime(ref) + pd.to_timedelta(t, unit=unit)).values

def grace_df(ncpath, poly, col):
    ds = xr.open_dataset(ncpath, decode_times=False)
    ts, _ = kp_weighted_series(ds, "lwe_thickness", poly)
    return to_ym_df(grace_times(ds), ts * 10.0, col)   # cm -> mm (already anomaly)

def era5_df(poly, col):
    ds = xr.open_dataset(ERA).rename({"latitude": "lat", "longitude": "lon"})
    th = {"swvl1": 0.07, "swvl2": 0.21, "swvl3": 0.72, "swvl4": 1.89}
    iy, ix, w = build_mask(ds, poly); wsum = w.sum()
    total = (sum(ds[v] * th[v] for v in th) * 1000.0 + ds["sd"] * 1000.0 + ds["src"] * 1000.0)
    arr = total.isel(lat=iy, lon=ix).values
    vals = np.nansum(arr * w[None], axis=(1, 2)) / wsum
    return to_ym_df(ds["valid_time"].values, vals, col)

def anomify(df, col):
    dy = decyr(df["ym"]); base = df.loc[(dy >= BASE0) & (dy < BASE1), col].mean()
    df[col] = df[col] - base; return df

def member_trend(dfm, col):
    dfm = dfm.dropna(subset=[col]).sort_values("ym")
    dy = decyr(dfm["ym"]).values
    des = harmonic_deseason(dy, dfm[col].values)
    dt = np.median(np.diff(dy))
    m = mk.hamed_rao_modification_test(des)
    return m.slope / dt, m.p

def main():
    poly = kp_geom()
    twsa = {"JPL": grace_df(JPL, poly, "v"), "CSR": grace_df(CSR, poly, "v")}
    gld = pd.read_csv(RESULTS / "gldas_noah_kp_series.csv")
    land = {"GLDAS": anomify(to_ym_df(gld.date, gld.total_mm.values, "v"), "v"),
            "ERA5": anomify(era5_df(poly, "v"), "v")}

    results = {}; members = {}
    for mn, tw in twsa.items():
        for ln, la in land.items():
            m = tw.merge(la, on="ym", suffixes=("_tw", "_la"))
            m["gwsa"] = m["v_tw"] - m["v_la"]
            key = f"{mn}x{ln}"
            members[key] = m[["ym", "gwsa"]].rename(columns={"gwsa": key})
            results[key] = member_trend(m.rename(columns={"gwsa": "c"}), "c")

    ens = members["JPLxGLDAS"][["ym"]].copy()
    for k, d in members.items():
        ens = ens.merge(d, on="ym", how="outer")
    ens = ens.sort_values("ym")
    cols = list(results.keys())
    ens["gwsa_ens"] = ens[cols].mean(axis=1)
    ens.to_csv(RESULTS / "gwsa_kp_ensemble_series.csv", index=False)

    slopes = np.array([results[k][0] for k in cols])
    ens_mean, ens_sd = slopes.mean(), slopes.std(ddof=1)
    e = ens.dropna(subset=["gwsa_ens"])
    cp, pp = pettitt(harmonic_deseason(decyr(e["ym"]).values, e["gwsa_ens"].values))

    lines = ["KP GWSA trend (eq 8) — 4-member ensemble — WITHOUT glacier/reservoir correction",
             f"baseline {BASE0}-{BASE1}; gaps not interpolated; KP-scale only",
             "member trends (mm/yr w.e., modified MK p):"]
    for k in cols:
        lines.append(f"  {k:12s}: {results[k][0]:+.2f} mm/yr  (p={results[k][1]:.1e})")
    lines += [f"ENSEMBLE MEAN: {ens_mean:+.2f} +/- {ens_sd:.2f} mm/yr (spread of 4 members)",
              f"Pettitt change point (ens): {e['ym'].iloc[cp]} (p={pp:.3f})"]
    (RESULTS / "gwsa_kp_trend.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    x = pd.to_datetime(ens["ym"] + "-15")
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
    for k in cols:
        ax.plot(x, ens[k], lw=.7, alpha=.6, label=k)
    ax.plot(x, ens["gwsa_ens"], "k", lw=1.6, label="ensemble mean")
    ax.axhline(0, color="grey", lw=.5); ax.set_ylabel("GWSA (mm w.e.)")
    ax.set_title(f"KP GWSA (no glacier/reservoir corr.): {ens_mean:+.1f}±{ens_sd:.1f} mm/yr")
    ax.legend(fontsize=6, ncol=3); ax.grid(alpha=.3); fig.tight_layout()
    fig.savefig(FIGURES / "gwsa_kp_ensemble.png", dpi=150)
    print("wrote gwsa_kp_trend.txt, series csv, figure")

if __name__ == "__main__":
    main()
