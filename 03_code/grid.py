"""Canonical KP analysis grid (EPSG:32642 UTM 42N, 90 m) + warp-to-grid helper.
KP-wide screening grid is 90 m (deviation D6; single-machine tractability; AHP reclassifies to 5
classes). Peshawar Basin deep-dive uses 30 m separately. All Part A/B factors are warped to this grid.
"""
import numpy as np, geopandas as gpd, rasterio
from rasterio.warp import reproject, Resampling, calculate_default_transform, transform_bounds
from rasterio.vrt import WarpedVRT
from rasterio.features import geometry_mask
from affine import Affine
from config import BOUNDARY_ADMIN1, CRS_ANALYSIS, PROC

KP_NAMES = {"Khyber Pakhtunkhwa", "N.W.F.P.", "NWFP"}
RES = 90.0

def kp_utm():
    g = gpd.read_file(BOUNDARY_ADMIN1).to_crs(4326)
    col = next(c for c in g.columns if g[c].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower()).any())
    kp = g[g[col].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower())]
    return kp.to_crs(CRS_ANALYSIS)

def target_grid():
    kp = kp_utm()
    minx, miny, maxx, maxy = kp.total_bounds
    minx = np.floor(minx/RES)*RES; miny = np.floor(miny/RES)*RES
    maxx = np.ceil(maxx/RES)*RES;  maxy = np.ceil(maxy/RES)*RES
    width = int((maxx-minx)/RES); height = int((maxy-miny)/RES)
    transform = Affine(RES, 0, minx, 0, -RES, maxy)
    return transform, width, height, kp

def kp_mask(transform, width, height, kp):
    shapes = [geom for geom in kp.geometry]
    return geometry_mask(shapes, out_shape=(height, width), transform=transform, invert=True)

def warp_to_grid(src_path, transform, width, height, resampling=Resampling.bilinear, src_band=1):
    with rasterio.open(src_path) as src:
        dst = np.full((height, width), np.nan, dtype="float32")
        reproject(source=rasterio.band(src, src_band), destination=dst,
                  src_transform=src.transform, src_crs=src.crs,
                  dst_transform=transform, dst_crs=CRS_ANALYSIS,
                  resampling=resampling, dst_nodata=np.nan)
    return dst

def save(arr, transform, path, dtype="float32", nodata=np.nan):
    arr = arr.astype(dtype)
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1],
                       count=1, dtype=dtype, crs=CRS_ANALYSIS, transform=transform,
                       nodata=nodata, compress="deflate", tiled=True) as d:
        d.write(arr, 1)
