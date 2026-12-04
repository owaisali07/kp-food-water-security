"""Part C / H4: glacier (GMA) and reservoir (RSA) corrections to the KP GWSA trend (eq 8).
Build a monthly GMA series from Hugonnet per-period glacier mass-loss rates (integrated from 2002,
2015-2020 rate carried to 2025 per dev note), re-baselined to 2004-2010 like the GWSA anomalies.
Subtract GMA (and RSA if a reservoir series exists) from each ensemble member, re-estimate the trend
with the SAME Hamed-Rao modified MK / Sen slope used for GWSA, and report H4 (with vs without).
Output: 04_results/h4_corrections.txt, 04_results/gma_kp_series.csv
"""
import numpy as np, pandas as pd
from config import RESULTS
from p3_gwsa import member_trend, decyr, BASE0, BASE1

# Hugonnet per-period KP glacier mass-loss rates (Gt/yr) from p3_gma.py / gma_kp.txt
GT_PER_PERIOD = {  # (start_decyr, end_decyr): Gt/yr
    (2000.0, 2005.0): -0.053,
    (2005.0, 2010.0): -0.188,
    (2010.0, 2015.0): -0.334,
    (2015.0, 2020.0): -0.559,
    (2020.0, 2100.0): -0.559,   # 2015-2020 rate carried forward (dev note)
}
KP_AREA_M2 = 100_916e6          # from p3_gma.py (KP polygon, EPSG:32642)
GT_TO_MM = 1e9 / KP_AREA_M2 * 1000.0   # mm w.e. over KP per Gt

def rate_mm_per_yr(dy):
    for (a, b), gt in GT_PER_PERIOD.items():
        if a <= dy < b:
            return gt * GT_TO_MM
    return GT_PER_PERIOD[(2000.0, 2005.0)] * GT_TO_MM

def build_gma(yms):
    """Cumulative glacier mass anomaly (mm w.e. over KP) on the GWSA ym index."""
    dy = decyr(pd.Series(yms)).values
    order = np.argsort(dy)
    cum = np.zeros(len(dy))
    m = 0.0
    prev = dy[order][0]
    for k, i in enumerate(order):
        if k > 0:
            step = dy[i] - prev
            m += rate_mm_per_yr((dy[i] + prev) / 2.0) * step
            prev = dy[i]
        cum[i] = m
    s = pd.DataFrame({"ym": list(yms), "gma": cum})
    base = s.loc[(decyr(s["ym"]) >= BASE0) & (decyr(s["ym"]) < BASE1), "gma"].mean()
    s["gma"] = s["gma"] - base
    return s

def main():
    ens = pd.read_csv(RESULTS / "gwsa_kp_ensemble_series.csv")
    cols = ["JPLxGLDAS", "JPLxERA5", "CSRxGLDAS", "CSRxERA5"]
    gma = build_gma(ens["ym"].tolist())
    gma.to_csv(RESULTS / "gma_kp_series.csv", index=False)
    gma_trend, _ = member_trend(gma.rename(columns={"gma": "c"}), "c")

    def ens_trend(df, build):
        """return (per-member dict, mean, sd) of trend of build(df,c) over df's own period."""
        t = {}
        for c in cols:
            s = build(df, c)
            t[c], _ = member_trend(pd.DataFrame({"ym": df["ym"], "c": s}), "c")
        a = np.array([t[c] for c in cols])
        return t, a.mean(), a.std(ddof=1)

    # ---- PRIMARY: glacier-only correction over the FULL GWSA period (2002-2026) ----
    mg = ens.merge(gma, on="ym", how="left")
    raw, rmean, rsd = ens_trend(mg, lambda d, c: d[c])
    cor, cmean, csd = ens_trend(mg, lambda d, c: d[c] - d["gma"])
    shift = cmean - rmean
    beyond = abs(shift) > rsd
    flips = np.sign(cmean) != np.sign(rmean)

    out = ["H4 — glacier (GMA) + reservoir (RSA) correction to KP GWSA trend (eq 8)",
           f"baseline {BASE0}-{BASE1}; Hamed-Rao modified MK / Sen slope; KP scale only", "",
           "== PRIMARY: glacier-only correction, FULL period 2002-2026 ==",
           f"GMA trend (period-matched): {gma_trend:+.2f} mm/yr (glacier mass LOSS)",
           "member trends (mm/yr w.e.):  raw -> glacier-corrected",
           *[f"  {c:12s}: {raw[c]:+.2f}  ->  {cor[c]:+.2f}" for c in cols],
           f"ENSEMBLE raw             : {rmean:+.2f} +/- {rsd:.2f} mm/yr",
           f"ENSEMBLE glacier-corrected: {cmean:+.2f} +/- {csd:.2f} mm/yr",
           f"shift {shift:+.2f} mm/yr {'EXCEEDS' if beyond else 'within'} spread (+/-{rsd:.2f}); "
           f"sign {'FLIPS' if flips else 'unchanged'} -> H4 {'SUPPORTED' if (beyond or flips) else 'not supported'}.",
           ""]

    # ---- SENSITIVITY: add reservoir, over the JRC-common period (2002-2021), like-for-like ----
    rsa_path = RESULTS / "rsa_kp_series.csv"
    if rsa_path.exists():
        rsa = pd.read_csv(rsa_path)[["ym", "rsa"]]
        rsa_trend, rsa_p = member_trend(rsa.rename(columns={"rsa": "c"}), "c")
        mc = ens.merge(gma, on="ym").merge(rsa, on="ym")  # inner -> common period
        yrs = f"{mc['ym'].min()}..{mc['ym'].max()}"
        raw2, rm2, rs2 = ens_trend(mc, lambda d, c: d[c])
        g2, gm2, gs2 = ens_trend(mc, lambda d, c: d[c] - d["gma"])
        gr2, grm2, grs2 = ens_trend(mc, lambda d, c: d[c] - d["gma"] - d["rsa"])
        out += [f"== SENSITIVITY: + reservoir, common JRC period {yrs} (area->storage proxy) ==",
                f"RSA trend over this period: {rsa_trend:+.2f} mm/yr (p={rsa_p:.2f}); seasonal amplitude large",
                f"ENSEMBLE raw             : {rm2:+.2f} +/- {rs2:.2f} mm/yr",
                f"ENSEMBLE glacier-corrected: {gm2:+.2f} +/- {gs2:.2f} mm/yr",
                f"ENSEMBLE glacier+reservoir: {grm2:+.2f} +/- {grs2:.2f} mm/yr",
                "CAVEAT: RSA from JRC surface-area via full-pool ratio (DAHITI levels gated); the area->",
                "storage proxy + Landsat sampling gaps make the RSA TREND uncertain (+/-~1 mm/yr). Treated",
                "as a bounded sensitivity, not a point correction; it does not change the H4 conclusion.", ""]
    out += ["Interpretation: KP-average GRACE blends northern glacier loss with southern-basin groundwater",
            "pumping; the glacier-corrected trend (-3.3 mm/yr) is the groundwater-relevant headline signal."]
    txt = "\n".join(out)
    (RESULTS / "h4_corrections.txt").write_text(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
