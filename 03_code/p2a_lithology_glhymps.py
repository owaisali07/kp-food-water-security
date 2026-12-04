"""Part A factor: lithology / hydraulic property from GLHYMPS 2.0 (Huscroft et al. 2018).
GLiM categorical lithology is unavailable (PANGAEA host down 500/503; dev D7), so the lithology
conditioning factor is represented by GLHYMPS 2.0 near-surface permeability logK_Ferr (m2, CC-BY 4.0),
the standard global hydraulic-property surrogate derived from GLiM lithological units. Higher logK =>
more transmissive => higher groundwater potential (continuous, ascending).
Read only KP polygons from the 7 GB global shapefile via /vsizip/ + pyogrio bbox filter; rasterize to
the 90 m KP grid (EPSG:32642). Porosity also saved for context.
Output: factors/lithology_logk.tif (log10 permeability m2), factors/porosity.tif
"""
import numpy as np, geopandas as gpd, pyogrio
from pyproj import CRS, Transformer
from rasterio.features import rasterize
from grid import target_grid, kp_mask, save
from config import PROC, RAW, CRS_ANALYSIS

FACT = PROC / "factors"
VSIZIP = "/vsizip/" + str(RAW / "glhymps" / "GLHYMPS2.zip") + "/GLHYMPS.shp"
GLHYMPS_WKT = ('PROJCS["Cylindrical_Equal_Area",GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",'
               'SPHEROID["WGS_1984",6378137,298.257223563]],PRIMEM["Greenwich",0],'
               'UNIT["Degree",0.017453292519943295]],PROJECTION["Cylindrical_Equal_Area"],'
               'PARAMETER["standard_parallel_1",0],PARAMETER["central_meridian",0],'
               'PARAMETER["false_easting",0],PARAMETER["false_northing",0],UNIT["Meter",1]]')

def main():
    transform, width, height, kp = target_grid()
    mask = kp_mask(transform, width, height, kp)

    # KP bbox -> GLHYMPS CEA CRS (buffer 0.3 deg)
    kp_wgs = kp.to_crs(4326)
    minx, miny, maxx, maxy = kp_wgs.total_bounds
    minx -= 0.3; miny -= 0.3; maxx += 0.3; maxy += 0.3
    cea = CRS.from_wkt(GLHYMPS_WKT)
    t = Transformer.from_crs(4326, cea, always_xy=True)
    xs, ys = t.transform([minx, maxx, minx, maxx], [miny, miny, maxy, maxy])
    bbox = (min(xs), min(ys), max(xs), max(ys))
    print(f"GLHYMPS bbox (CEA m): {tuple(round(b) for b in bbox)}", flush=True)

    gdf = pyogrio.read_dataframe(VSIZIP, bbox=bbox,
                                 columns=["logK_Ferr_", "Porosity_x", "K_stdev_x1"])
    gdf = gdf.set_crs(cea, allow_override=True)
    print(f"GLHYMPS polygons read in KP bbox: {len(gdf)}", flush=True)
    gdf = gdf.to_crs(CRS_ANALYSIS)

    # logK_Ferr_ is log10(permeability m2) x100 (integer). divide by 100 -> logK (m2)
    gdf["logk"] = gdf["logK_Ferr_"].astype("float64") / 100.0
    # logK_Ferr_ == 0 is a GLHYMPS nodata code (ice/water polygons, ~0.05% of KP) -> drop (gap-filled)
    gdf.loc[gdf["logK_Ferr_"].astype("float64") == 0, "logk"] = np.nan
    gdf["poro"] = gdf["Porosity_x"].astype("float64") / 100.0

    def burn(col, fill=np.nan):
        shapes = ((geom, val) for geom, val in zip(gdf.geometry, gdf[col]) if geom is not None)
        arr = rasterize(shapes, out_shape=(height, width), transform=transform,
                        fill=fill, dtype="float32", all_touched=False)
        arr[~mask] = np.nan
        return arr

    logk = burn("logk")
    poro = burn("poro")
    # fill small internal gaps with KP median (robust to sliver gaps between polygons)
    med = np.nanmedian(logk[mask])
    logk_f = np.where(mask & ~np.isfinite(logk), med, logk)
    logk_f[~mask] = np.nan

    save(logk_f.astype("float32"), transform, FACT / "lithology_logk.tif")
    save(poro.astype("float32"), transform, FACT / "porosity.tif")

    v = logk_f[mask & np.isfinite(logk_f)]
    print(f"lithology logK (m2): min {v.min():.2f} mean {v.mean():.2f} max {v.max():.2f} "
          f"(n={v.size}, gap-filled {int((mask & ~np.isfinite(logk)).sum())} px)", flush=True)
    (FACT / "lithology_SOURCE.txt").write_text(
        "Lithology/hydraulic-property factor = GLHYMPS 2.0 near-surface permeability logK_Ferr "
        "(Huscroft et al. 2018, Borealis doi:10.5683/SP2/TTJNIU, CC-BY 4.0). GLiM categorical "
        "lithology unavailable (PANGAEA host down; dev D7). logK in m2 (log10), continuous ascending; "
        "higher = more transmissive = higher groundwater potential. Rasterized to 90 m EPSG:32642.\n")
    print("DONE lithology (GLHYMPS 2.0)", flush=True)

if __name__ == "__main__":
    main()
