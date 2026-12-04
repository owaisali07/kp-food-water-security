"""Phase 1: clean + QC the 105 Peshawar public tubewells [23] (Zenodo 7225184).
Merges depth/discharge with water-quality; validates coords; writes CSV + GeoPackage + QC report.
These wells are INDEPENDENT validation only — never used for training (METHOD_SPEC).
"""
import pandas as pd
import geopandas as gpd
from config import PESHAWAR_WELLS_XLSX, PROC, RESULTS, CRS_ANALYSIS

def main():
    dtw = pd.read_excel(PESHAWAR_WELLS_XLSX, sheet_name="DepthToGroundwaterLevel")
    q = pd.read_excel(PESHAWAR_WELLS_XLSX, sheet_name="All Parameter locationinfo")
    dtw = dtw.rename(columns={
        "Tubewell ID": "code", "Tubewell Name": "name", "Union Council": "uc",
        "Union Council No": "uc_no", "Town No": "town_no", "X": "lon", "Y": "lat",
        "Water Level (meter)": "dtw_m_2012", "Discharge (GPH)": "discharge_gph"})
    qcols = {"Tubewellcode": "code", "PH": "ph", "Conductivity": "ec_uscm", "TDS": "tds_mgl",
             "bicorbonate alkalinity": "alkalinity_mgl", "Total Hardness": "hardness_mgl",
             "Calcium Hardness": "ca_hardness_mgl", "Magnesium Hardness": "mg_hardness_mgl",
             "Turbidity": "turbidity_ntu", "Nitrate in mg/L": "nitrate_mgl",
             "Amount of Cloride (mg/L)": "chloride_mgl"}
    q = q.rename(columns={k: v for k, v in qcols.items() if k in q.columns})
    keep_q = ["code"] + [v for v in qcols.values() if v in q.columns and v != "code"]
    df = dtw.merge(q[keep_q], on="code", how="left")

    # Discharge GPH -> m3/day (1 US gallon = 0.00378541 m3) for reporting
    df["discharge_m3d"] = df["discharge_gph"] * 0.00378541 * 24

    # QC flags
    df["flag_coord"] = ~(df.lon.between(69, 74) & df.lat.between(31, 37))
    df["flag_dtw"] = ~df.dtw_m_2012.between(0, 200)
    df["flag_discharge"] = ~(df.discharge_gph > 0)
    # Productive label per methodology: discharge above the district median (all Peshawar district here)
    med = df["discharge_gph"].median()
    df["productive"] = (df["discharge_gph"] > med).astype(int)
    df["district"] = "Peshawar"

    PROC.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROC / "peshawar_wells_clean.csv", index=False)
    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")
    gdf.to_file(PROC / "peshawar_wells.gpkg", layer="wells", driver="GPKG")
    gdf.to_crs(CRS_ANALYSIS).to_file(PROC / "peshawar_wells_utm42n.gpkg", layer="wells", driver="GPKG")

    rep = []
    rep.append(f"n_wells = {len(df)}")
    rep.append(f"coord_flags = {int(df.flag_coord.sum())}, dtw_flags = {int(df.flag_dtw.sum())}, discharge_flags = {int(df.flag_discharge.sum())}")
    rep.append(f"discharge_gph: min={df.discharge_gph.min():.0f} med={med:.0f} max={df.discharge_gph.max():.0f}")
    rep.append(f"dtw_m_2012: min={df.dtw_m_2012.min():.1f} med={df.dtw_m_2012.median():.1f} max={df.dtw_m_2012.max():.1f}")
    rep.append(f"productive (discharge>median): {int(df.productive.sum())} of {len(df)}")
    rep.append(f"unique union councils = {df.uc.nunique()}")
    for col, nsdwq, who in [("tds_mgl", 1000, 1000), ("nitrate_mgl", 50, 50), ("chloride_mgl", 250, 250), ("turbidity_ntu", 5, 5)]:
        if col in df:
            v = pd.to_numeric(df[col], errors="coerce")
            rep.append(f"{col}: median={v.median():.2f} | > limit({nsdwq}): {(v>nsdwq).sum()} wells")
    txt = "Peshawar tubewells [23] QC summary\n" + "\n".join(rep) + "\n"
    (RESULTS / "peshawar_wells_qc.txt").write_text(txt)
    print(txt)
    print("wrote:", PROC / "peshawar_wells_clean.csv", "+ .gpkg (WGS84 & UTM42N)")

if __name__ == "__main__":
    main()
