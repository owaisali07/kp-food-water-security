"""Part A factor: lineament density (eq 2) via automatic extraction from DEM multi-azimuth
hillshades (Canny edges), unioned, then density in a moving window. On the 90 m KP grid.
NOTE: automated extraction only; manual editing against GSP fault maps not performed (limitation,
logged). Sentinel-2 band-ratio enhancement reserved for the Peshawar Basin deep-dive.
Output: factors/lineament_density.tif (km/km2-equivalent edge density).
"""
import numpy as np, rasterio
from scipy.ndimage import uniform_filter
from skimage.feature import canny
from grid import target_grid, kp_mask, warp_to_grid, save, RES
from config import PROC

FACT = PROC/"factors"

def hillshade(dem, az, alt=45.0, res=RES):
    gy, gx = np.gradient(dem, res)
    slope = np.pi/2 - np.arctan(np.sqrt(gx**2 + gy**2))
    aspect = np.arctan2(-gx, gy)
    az_r = np.radians(360.0 - az + 90.0); alt_r = np.radians(alt)
    hs = np.sin(alt_r)*np.sin(slope) + np.cos(alt_r)*np.cos(slope)*np.cos(az_r - aspect)
    return np.clip(hs, 0, 1)

def main():
    transform, width, height, kp = target_grid()
    mask = kp_mask(transform, width, height, kp)
    dem = warp_to_grid(FACT/"elevation.tif", transform, width, height)
    dem = np.where(np.isfinite(dem), dem, np.nanmin(dem[np.isfinite(dem)]))

    edges = np.zeros(dem.shape, bool)
    for az in (315, 45, 135, 225):   # NW, NE, SE, SW illumination
        hs = hillshade(dem, az)
        e = canny(hs, sigma=2.0)
        edges |= e
    edges = edges & mask

    win = 11  # ~1 km at 90 m
    # edge length (m) in window / window area (km2) -> km/km2
    dens = uniform_filter(edges.astype("float32"), size=win) * (win*win) * RES
    dens = dens / ((win*RES/1000.0)**2) / 1000.0
    dens[~mask] = np.nan
    save(dens.astype("float32"), transform, FACT/"lineament_density.tif")
    v = dens[mask & np.isfinite(dens)]
    print(f"lineament_density: min {v.min():.2f} mean {v.mean():.2f} max {v.max():.2f} km/km2")
    print(f"edge pixels: {int(edges.sum())} ({100*edges.sum()/mask.sum():.1f}% of KP)")
    (FACT/"lineament_SOURCE.txt").write_text(
        "Lineament density: automatic Canny-edge extraction from Copernicus DEM 4-azimuth hillshades "
        "(315/45/135/225 deg), unioned; density in ~1 km window. Manual fault-editing NOT applied (limitation).\n")
    print("DONE lineaments")

if __name__ == "__main__":
    main()
