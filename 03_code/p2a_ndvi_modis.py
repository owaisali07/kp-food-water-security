"""Part A factor: NDVI (dry-season mean, 2017-2025) over KP from MODIS MOD13Q1 (250 m).
Deviation D5: Sentinel-2 median busts GEE interactive-memory limit for KP-wide download;
MODIS used for the KP-wide NDVI factor, S2 reserved for the Peshawar Basin deep-dive.
Output: 02_data_processed/factors/ndvi_modis.tif (EPSG:4326, 250 m).
"""
import ee, numpy as np, rasterio, datetime
import gee_download as gd
from config import GEE_PROJECT, PROC

FACT = PROC / "factors"; FACT.mkdir(parents=True, exist_ok=True)
KP_BBOX = [69.0, 31.0, 74.5, 37.5]

def main():
    ee.Initialize(project=GEE_PROJECT)
    col = (ee.ImageCollection("MODIS/061/MOD13Q1")
           .filterDate("2017-01-01", "2025-12-31")
           .filter(ee.Filter.calendarRange(10, 11, "month"))  # dry season Oct-Nov
           .select("NDVI"))
    ndvi = col.mean().multiply(0.0001).rename("ndvi")   # MODIS NDVI scale
    out = FACT / "ndvi_modis.tif"
    gd.download_image(ndvi, KP_BBOX, 250, str(out), nx=2, ny=2)
    with rasterio.open(out) as s:
        a = s.read(1).astype(float)
        print(f"NDVI {a.shape} min {np.nanmin(a):.2f} mean {np.nanmean(a):.2f} max {np.nanmax(a):.2f}")
    (FACT / "ndvi_SOURCE.txt").write_text(
        f"MODIS MOD13Q1 v061 NDVI dry-season (Oct-Nov) mean 2017-2025, 250 m\n"
        f"GEE; KP bbox {KP_BBOX}; accessed {datetime.date.today()} (deviation D5)\n")

if __name__ == "__main__":
    main()
