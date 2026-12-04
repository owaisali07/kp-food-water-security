"""Part A factors from GEE -> local (30 m, KP bbox; clipped to polygon later):
  NDVI (Sentinel-2 dry-season median 2017-2025), WorldCover 2021 LULC, Dynamic World mode 2016-2025.
Each wrapped so one failure doesn't stop the others.
"""
import ee, geemap, datetime, traceback
from config import GEE_PROJECT, PROC

FACT = PROC / "factors"; FACT.mkdir(parents=True, exist_ok=True)
KP_BBOX = [69.0, 31.0, 74.5, 37.5]

def s2_ndvi(region):
    # annual dry-season NDVI medians, then median across years -> light per-pixel reduction
    def maskclouds(img):
        qa = img.select("QA60")
        mask = qa.bitwiseAnd(1 << 10).eq(0).And(qa.bitwiseAnd(1 << 11).eq(0))
        return img.updateMask(mask)
    base = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(region)
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 60)).map(maskclouds))
    def yearly(y):
        y = ee.Number(y)
        c = base.filter(ee.Filter.calendarRange(y, y, "year")).filter(ee.Filter.calendarRange(10, 11, "month"))
        return c.median().normalizedDifference(["B8", "B4"]).rename("ndvi").set("year", y)
    annual = ee.ImageCollection(ee.List.sequence(2017, 2025).map(yearly))
    return annual.median().rename("ndvi")

def worldcover(region):
    return ee.ImageCollection("ESA/WorldCover/v200").first().select("Map").rename("lulc")

def dynworld(region):
    # annual mode, then mode across years -> lighter reduction
    base = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region).select("label"))
    def yearly(y):
        y = ee.Number(y)
        return base.filter(ee.Filter.calendarRange(y, y, "year")).mode().rename("dw_label").set("year", y)
    annual = ee.ImageCollection(ee.List.sequence(2016, 2025).map(yearly))
    return annual.mode().rename("dw_label")

def get(name, img, region, scale):
    out = FACT / f"{name}.tif"
    try:
        geemap.download_ee_image(img, str(out), region=region, scale=scale, crs="EPSG:4326",
                                 max_tile_size=4, max_tile_dim=2000)
        print(f"OK {name} -> exists {out.exists()}", flush=True)
    except Exception as e:
        print(f"FAIL {name}: {type(e).__name__} {str(e)[:120]}", flush=True)
        traceback.print_exc()

def main():
    ee.Initialize(project=GEE_PROJECT)
    region = ee.Geometry.Rectangle(KP_BBOX)
    get("ndvi_s2", s2_ndvi(region), region, 30)
    if not (FACT / "worldcover_2021.tif").exists():
        get("worldcover_2021", worldcover(region), region, 30)
    get("dynamicworld_mode", dynworld(region), region, 30)
    (FACT / "gee_factors_SOURCE.txt").write_text(
        f"Sentinel-2 SR Harmonized NDVI (Oct-Nov median 2017-2025); ESA WorldCover v200 2021; "
        f"Dynamic World V1 mode 2016-2025. GEE, KP bbox {KP_BBOX}, 30 m. accessed {datetime.date.today()}\n")
    print("DONE gee factors", flush=True)

if __name__ == "__main__":
    main()
