"""Part C (1/3): KP-scale GRACE TWSA trend from JPL mascon RL06.3 CRI.
Area-weighted mean over the KP polygon (native mascon resolution ~3 deg; reported at KP scale ONLY,
per METHOD_SPEC). Harmonic deseasonalisation -> modified Mann-Kendall + Sen's slope + Pettitt.
NOTE: this is TWSA, not yet GWSA. GWSA (eq 8) subtracts SM+SWE+canopy (GLDAS/ERA5), glacier, reservoir.
Gaps (incl. 2017-2018) are simply the months GRACE did not observe; NOT interpolated.
"""
import numpy as np, pandas as pd, xarray as xr, geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pymannkendall as mk
from config import RAW, RESULTS, FIGURES, BOUNDARY_ADMIN1

KP_NAMES = {"Khyber Pakhtunkhwa", "N.W.F.P.", "NWFP"}
NC = RAW / "grace_jpl" / "GRCTellus.JPL.200204_202609.GLO.RL06.3M.MSCNv04CRI.nc"

def kp_geom():
    g = gpd.read_file(BOUNDARY_ADMIN1).to_crs(4326)
    col = next(c for c in g.columns if g[c].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower()).any())
    return g[g[col].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower())].union_all()

def kp_weighted_series(ds, var, poly):
    lon = ds.lon.values.copy()
    lon180 = np.where(lon > 180, lon - 360, lon)
    minx, miny, maxx, maxy = poly.bounds
    ix = np.where((lon180 >= minx - 0.5) & (lon180 <= maxx + 0.5))[0]
    iy = np.where((ds.lat.values >= miny - 0.5) & (ds.lat.values <= maxy + 0.5))[0]
    sub = ds[var].isel(lat=iy, lon=ix)
    la = ds.lat.values[iy]; lo = lon180[ix]
    from shapely.geometry import Point
    mask = np.array([[poly.contains(Point(x, y)) for x in lo] for y in la])
    w = np.cos(np.deg2rad(la))[:, None] * mask
    if w.sum() == 0:  # fallback: nearest cell to centroid
        cy, cx = poly.centroid.y, poly.centroid.x
        mask[np.argmin(np.abs(la - cy)), np.argmin(np.abs(lo - cx))] = True
        w = np.cos(np.deg2rad(la))[:, None] * mask
    arr = sub.values  # (time, lat, lon)
    wsum = w.sum()
    ts = np.nansum(arr * w[None, :, :], axis=(1, 2)) / wsum
    ncells = int(mask.sum())
    return ts, ncells

def pettitt(x):
    """Pettitt change-point test. Returns (change_index, p_value)."""
    x = np.asarray(x, float); n = len(x)
    r = pd.Series(x).rank().values
    U = np.array([2 * r[:t].sum() - t * (n + 1) for t in range(1, n + 1)])
    k = int(np.argmax(np.abs(U)))
    K = np.abs(U[k])
    p = 2.0 * np.exp(-6.0 * K**2 / (n**3 + n**2))
    return k, min(p, 1.0)

def harmonic_deseason(t_years, y):
    t = t_years - t_years[0]
    X = np.column_stack([np.ones_like(t), t,
                         np.cos(2*np.pi*t), np.sin(2*np.pi*t),
                         np.cos(4*np.pi*t), np.sin(4*np.pi*t)])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    seasonal = X[:, 2:] @ beta[2:]
    return y - seasonal

def main():
    ds = xr.open_dataset(NC)
    poly = kp_geom()
    twsa_cm, ncells = kp_weighted_series(ds, "lwe_thickness", poly)
    unc_cm, _ = kp_weighted_series(ds, "uncertainty", poly)
    time = pd.to_datetime(ds.time.values)
    twsa = twsa_cm * 10.0  # cm -> mm w.e.
    unc = unc_cm * 10.0
    tyear = time.year + (time.day_of_year - 1) / 365.25

    df = pd.DataFrame({"date": time, "decimal_year": tyear,
                       "twsa_mm": twsa, "uncertainty_mm": unc})
    df.to_csv(RESULTS / "grace_kp_twsa_series.csv", index=False)

    deseason = harmonic_deseason(tyear.values, twsa)
    sen = mk.sens_slope(deseason)                 # slope per sample (monthly step)
    # convert Sen slope (per index step) to per-year using median spacing
    dt = np.median(np.diff(tyear.values))
    slope_yr = sen.slope / dt
    mmk = mk.hamed_rao_modification_test(deseason)
    slope_mmk_yr = mmk.slope / dt
    pet_cp, pet_p = pettitt(deseason)

    lines = [
        "GRACE TWSA trend over KP (JPL mascon RL06.3 CRI) — TWSA, not yet GWSA",
        f"period: {time[0].date()} .. {time[-1].date()}  (n={len(twsa)} observed months; gaps not interpolated)",
        f"mascon cells averaged over KP: {ncells} (native ~3deg; KP-scale report only)",
        f"mean uncertainty (area-wtd mascon): +/- {np.nanmean(unc):.1f} mm",
        f"Sen's slope: {slope_yr:.2f} mm/yr",
        f"modified MK (Hamed-Rao): slope={slope_mmk_yr:.2f} mm/yr, p={mmk.p:.2e}, trend={mmk.trend}",
        f"Pettitt change point: index {pet_cp} ~ {time[pet_cp].date()}, p={pet_p:.3f}",
    ]
    (RESULTS / "grace_kp_twsa_trend.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
    ax.plot(time, twsa, ".", ms=3, color="#3b6", label="TWSA (observed months)")
    tt = tyear.values - tyear.values[0]
    ax.plot(time, twsa.mean() + slope_mmk_yr * tt, "-", color="#b33",
            label=f"trend {slope_mmk_yr:.1f} mm/yr (p={mmk.p:.1e})")
    ax.set_ylabel("TWSA (mm w.e.)"); ax.set_title("GRACE TWSA over KP (JPL mascon RL06.3)")
    ax.legend(fontsize=7); ax.grid(alpha=.3); fig.tight_layout()
    fig.savefig(FIGURES / "grace_kp_twsa.png", dpi=150)
    print("wrote results + figure")

if __name__ == "__main__":
    main()
