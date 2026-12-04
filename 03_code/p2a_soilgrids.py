"""Part A factor: soil texture -> permeability, from SoilGrids 2.0 (ISRIC) via GEE.
Downloads sand/silt/clay mean (averaged over 0-200 cm depth bands) at 250 m over KP.
Output: factors/soil_sand_pct.tif, soil_silt_pct.tif, soil_clay_pct.tif (percent).
Permeability rating derived at the AHP step (sandy -> high permeability -> high GW potential).
"""
import ee, numpy as np, rasterio, datetime
import gee_download as gd
from config import GEE_PROJECT, PROC

FACT = PROC/"factors"; FACT.mkdir(parents=True, exist_ok=True)
KP_BBOX = [69.0, 31.0, 74.5, 37.5]

def depth_mean(asset):
    img = ee.Image(asset)
    bands = img.bandNames().filter(ee.Filter.stringContains("item", "mean"))
    return img.select(bands).reduce(ee.Reducer.mean()).divide(10.0)  # g/kg -> %

def main():
    ee.Initialize(project=GEE_PROJECT)
    for frac in ["sand", "silt", "clay"]:
        img = depth_mean(f"projects/soilgrids-isric/{frac}_mean").rename(frac)
        out = FACT/f"soil_{frac}_pct.tif"
        gd.download_image(img, KP_BBOX, 250, str(out), nx=2, ny=2)
        with rasterio.open(out) as s:
            a = s.read(1).astype(float)
            print(f"{frac}%: min {np.nanmin(a):.1f} mean {np.nanmean(a):.1f} max {np.nanmax(a):.1f}")
    (FACT/"soil_SOURCE.txt").write_text(
        f"SoilGrids 2.0 (ISRIC) sand/silt/clay mean over 0-200 cm depths, 250 m, via GEE\n"
        f"KP bbox {KP_BBOX}; accessed {datetime.date.today()}; CC BY 4.0\n")
    print("DONE soilgrids")

if __name__ == "__main__":
    main()
