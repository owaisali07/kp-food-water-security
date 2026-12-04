"""Part A DEM-derived factors on the canonical 90 m KP grid: elevation, slope (deg), curvature.
DEM = Copernicus GLO-30: 11 tiles reused (Paper 2) + 13 downloaded (01_data_raw/copernicus_dem).
Merges all tiles via WarpedVRT to UTM42N/90m, then derivatives. (TWI/drainage/dist-rivers need MERIT.)
"""
import numpy as np, rasterio
from rasterio.vrt import WarpedVRT
from rasterio.merge import merge
from rasterio.enums import Resampling
from config import REUSE, RAW, PROC, CRS_ANALYSIS
from grid import target_grid, kp_mask, save, RES

FACT = PROC/"factors"; FACT.mkdir(parents=True, exist_ok=True)

def dem_tiles():
    tiles = list(REUSE["dem_north"].glob("Copernicus_DSM_COG_10_*.tif"))
    tiles += list((RAW/"copernicus_dem").glob("Copernicus_DSM_COG_10_*.tif"))
    return tiles

def build_elevation(transform, width, height):
    tiles = dem_tiles()
    minx = transform.c; maxy = transform.f
    maxx = minx + width*RES; miny = maxy - height*RES
    vrts = []
    srcs = []
    for t in tiles:
        s = rasterio.open(t)
        srcs.append(s)
        vrts.append(WarpedVRT(s, crs=CRS_ANALYSIS, resampling=Resampling.bilinear))
    mosaic, _ = merge(vrts, bounds=(minx, miny, maxx, maxy), res=(RES, RES), nodata=np.nan)
    for v in vrts: v.close()
    for s in srcs: s.close()
    dem = mosaic[0].astype("float32")
    # ensure exact grid size
    dem = dem[:height, :width]
    if dem.shape != (height, width):
        out = np.full((height, width), np.nan, "float32")
        out[:dem.shape[0], :dem.shape[1]] = dem; dem = out
    return dem

def slope_curvature(dem, res):
    dem = np.where(np.isfinite(dem), dem, np.nan)
    gy, gx = np.gradient(dem, res)
    slope = np.degrees(np.arctan(np.sqrt(gx**2 + gy**2)))
    # profile curvature ~ laplacian of elevation
    gyy, _ = np.gradient(gy, res); _, gxx = np.gradient(gx, res)
    curv = gxx + gyy
    return slope.astype("float32"), curv.astype("float32")

def main():
    transform, width, height, kp = target_grid()
    print(f"grid: {width} x {height} @ {RES} m, EPSG:32642")
    mask = kp_mask(transform, width, height, kp)
    dem = build_elevation(transform, width, height)
    dem[~mask] = np.nan
    slope, curv = slope_curvature(dem, RES)
    slope[~mask] = np.nan; curv[~mask] = np.nan
    save(dem, transform, FACT/"elevation.tif")
    save(slope, transform, FACT/"slope.tif")
    save(curv, transform, FACT/"curvature.tif")
    for nm, a in [("elevation", dem), ("slope", slope), ("curvature", curv)]:
        print(f"  {nm}: min {np.nanmin(a):.2f} mean {np.nanmean(a):.2f} max {np.nanmax(a):.2f} validpx {int(np.isfinite(a).sum())}")
    print("DONE dem factors")

if __name__ == "__main__":
    main()
