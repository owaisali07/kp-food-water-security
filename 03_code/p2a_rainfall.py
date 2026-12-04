"""Part A factor: mean annual rainfall (CHIRPS v2.0, 1991-2025) over KP, via GEE -> local.
Validates the GEE download pipeline. Output: 02_data_processed/factors/rainfall_chirps_mm.tif (EPSG:4326, 0.05deg).
Reprojection to UTM42N/30m happens in the factor-stacking step.
"""
import ee, geemap, datetime
from config import GEE_PROJECT, PROC

FACT = PROC / "factors"; FACT.mkdir(parents=True, exist_ok=True)
KP_BBOX = [69.0, 31.0, 74.5, 37.5]  # W,S,E,N (clip to exact polygon later)

def main():
    ee.Initialize(project=GEE_PROJECT)
    region = ee.Geometry.Rectangle(KP_BBOX)
    start, end = "1991-01-01", "2025-12-31"
    chirps = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY")
              .filterDate(start, end).select("precipitation"))
    nyears = 2025 - 1991 + 1
    mean_annual = chirps.sum().divide(nyears).rename("rainfall_mm")
    out = FACT / "rainfall_chirps_mm.tif"
    geemap.download_ee_image(mean_annual, str(out), region=region, scale=5566, crs="EPSG:4326")
    (FACT / "rainfall_SOURCE.txt").write_text(
        f"CHIRPS v2.0 DAILY mean annual precipitation {start}..{end} (n={nyears} yr)\n"
        f"GEE UCSB-CHG/CHIRPS/DAILY; KP bbox {KP_BBOX}; accessed {datetime.date.today()}\n")
    print("rainfall factor ->", out, "exists:", out.exists())

if __name__ == "__main__":
    main()
