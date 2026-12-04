"""Part A factors from MERIT Hydro + ERGo landforms (GEE) on the 90 m KP grid:
  TWI (eq 1), drainage density (eq 2), distance to rivers, geomorphology (landform classes).
MERIT 'upa' (upstream drainage area, km2) drives TWI, stream network, and distance.
"""
import ee, numpy as np, rasterio, datetime
from scipy.ndimage import uniform_filter, distance_transform_edt
import gee_download as gd
from grid import target_grid, kp_mask, warp_to_grid, save, RES
from config import GEE_PROJECT, PROC
from rasterio.enums import Resampling

FACT = PROC/"factors"; RAWF = FACT/"_raw"; RAWF.mkdir(parents=True, exist_ok=True)
KP_BBOX = [69.0, 31.0, 74.5, 37.5]
STREAM_THRESH_KM2 = 1.0   # MERIT upa threshold defining the stream network

def download():
    ee.Initialize(project=GEE_PROJECT)
    upa = ee.Image("MERIT/Hydro/v1_0_1").select("upa")
    gd.download_image(upa, KP_BBOX, 90, str(RAWF/"merit_upa.tif"), nx=4, ny=4)
    lf = ee.Image("CSP/ERGo/1_0/Global/SRTM_landforms").select("constant")
    gd.download_image(lf, KP_BBOX, 90, str(RAWF/"landforms.tif"), nx=2, ny=2)

def main():
    download()
    transform, width, height, kp = target_grid()
    mask = kp_mask(transform, width, height, kp)
    slope = warp_to_grid(FACT/"slope.tif", transform, width, height)       # degrees
    upa = warp_to_grid(RAWF/"merit_upa.tif", transform, width, height)     # km2
    land = warp_to_grid(RAWF/"landforms.tif", transform, width, height, resampling=Resampling.nearest)

    # TWI = ln(a / tan beta); a = specific catchment area (m2 per m) ~ upa_m2 / cellsize
    beta = np.radians(np.clip(slope, 0.1, None))
    a = np.clip(upa, 0, None) * 1e6 / RES          # m2/m
    twi = np.log((a + RES) / np.tan(beta))

    # stream network + drainage density (eq 2): stream length in moving window / window area
    streams = (upa > STREAM_THRESH_KM2).astype("float32")
    win = 11  # ~1 km window at 90 m
    strm_len = uniform_filter(streams, size=win) * (win*win) * RES   # total stream length (m) in window
    dd = strm_len / ((win*RES)**2) * 1e6   # km/km2
    # distance to rivers (m)
    dist = distance_transform_edt(streams == 0) * RES

    for arr in (twi, dd, dist, land):
        arr[~mask] = np.nan
    save(twi, transform, FACT/"twi.tif")
    save(dd, transform, FACT/"drainage_density.tif")
    save(dist, transform, FACT/"distance_to_rivers.tif")
    save(land, transform, FACT/"geomorphology.tif")
    for nm, a_ in [("twi", twi), ("drainage_density", dd), ("distance_to_rivers", dist), ("geomorphology", land)]:
        print(f"  {nm}: min {np.nanmin(a_):.2f} mean {np.nanmean(a_):.2f} max {np.nanmax(a_):.2f}")
    (FACT/"merit_SOURCE.txt").write_text(
        f"MERIT Hydro v1.0.1 (upa); ERGo SRTM landforms. GEE, KP {KP_BBOX}, 90 m. "
        f"stream threshold upa>{STREAM_THRESH_KM2} km2. accessed {datetime.date.today()}\n")
    print("DONE merit+landforms")

if __name__ == "__main__":
    main()
