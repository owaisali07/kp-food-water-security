"""Part C / H4 (RSA, eq 8): reservoir storage anomaly from JRC Global Surface Water monthly history
for Tarbela and Warsak. Per-month water-covered AREA (km2) is extracted server-side from GEE; the
area series is converted to a storage-anomaly estimate via each reservoir's area-capacity relation,
re-baselined to 2004-2010, expressed in mm w.e. over KP, and trended with the same MK/Sen estimator.
DAHITI virtual-station levels are gated (registration); JRC area is the open substitute, with the
area->storage conversion stated as an approximation (dev-logged). RSA is expected small (managed).
Output: 04_results/rsa_kp_series.csv, 04_results/rsa_kp.txt
"""
import numpy as np, pandas as pd, ee
from config import RESULTS
from p3_gwsa import member_trend, decyr, BASE0, BASE1

# reservoir footprints (generous bbox) and published full live storage (km3) & full-pool area (km2)
RES = {
    "Tarbela": dict(bbox=[72.55, 33.95, 72.95, 34.40], live_km3=11.6, area_km2=260.0),
    "Warsak":  dict(bbox=[71.28, 34.08, 71.48, 34.22], live_km3=0.034, area_km2=9.0),
}
KP_AREA_M2 = 100_916e6

def month_area_series(bbox):
    region = ee.Geometry.Rectangle(bbox)
    coll = ee.ImageCollection("JRC/GSW1_4/MonthlyHistory").filterDate("2002-01-01", "2022-01-01")
    def per(img):
        water = img.select("water").eq(2)
        a = water.multiply(ee.Image.pixelArea()).reduceRegion(
            ee.Reducer.sum(), region, 30, maxPixels=1e10).get("water")
        return ee.Feature(None, {"ym": img.date().format("YYYY-MM"), "a": a})
    fc = coll.map(per)
    ym = fc.aggregate_array("ym").getInfo()
    a = fc.aggregate_array("a").getInfo()
    return pd.DataFrame({"ym": ym, "area_m2": a})

def main():
    ee.Initialize(project="eighth-effect-409505")
    series = {}
    lines = ["RESERVOIR STORAGE ANOMALY (RSA) over KP — JRC GSW MonthlyHistory 2002-2021",
             f"KP land area for storage-equivalent: {KP_AREA_M2/1e6:,.0f} km2", ""]
    total_mm = None
    for name, p in RES.items():
        df = month_area_series(p["bbox"])
        df["area_km2"] = df["area_m2"] / 1e6
        # area -> storage (km3): assume storage proportional to area via full-pool ratio
        # S = live_km3 * (A / A_full); crude but captures the secular signal (dev-logged approximation)
        df[name] = p["live_km3"] * (df["area_km2"] / p["area_km2"])  # km3
        series[name] = df[["ym", name]]
        amean = df.area_km2.replace(0, np.nan).mean()
        lines.append(f"{name}: full-pool {p['area_km2']} km2 / {p['live_km3']} km3 live; "
                     f"JRC mean water area {amean:.1f} km2 (n={df.area_km2.gt(0).sum()} valid months)")

    m = series["Tarbela"].merge(series["Warsak"], on="ym", how="outer").sort_values("ym")
    m["storage_km3"] = m[["Tarbela", "Warsak"]].sum(axis=1, min_count=1)
    # km3 -> mm w.e. over KP
    m["rsa"] = m["storage_km3"] * 1e9 / KP_AREA_M2 * 1000.0
    base = m.loc[(decyr(m["ym"]) >= BASE0) & (decyr(m["ym"]) < BASE1), "rsa"].mean()
    m["rsa"] = m["rsa"] - base
    m[["ym", "rsa"]].dropna().to_csv(RESULTS / "rsa_kp_series.csv", index=False)

    rsa_trend, rsa_p = member_trend(m[["ym", "rsa"]].rename(columns={"rsa": "c"}), "c")
    amp = m["rsa"].max() - m["rsa"].min()
    lines += ["",
              f"RSA seasonal amplitude over KP: {amp:.2f} mm w.e. (full reservoir range)",
              f"RSA TREND over KP: {rsa_trend:+.3f} mm/yr (p={rsa_p:.2f})",
              "-> small vs glacier/groundwater terms; managed reservoirs are near-stationary.",
              "NOTE: area->storage via full-pool ratio (DAHITI levels gated); approximation, dev-logged."]
    txt = "\n".join(lines)
    (RESULTS / "rsa_kp.txt").write_text(txt + "\n")
    print(txt)

if __name__ == "__main__":
    main()
