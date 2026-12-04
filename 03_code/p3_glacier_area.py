"""Part C (GMA input): glacierized area within KP from RGI v7.0 global attributes.
Glaciers whose RGI centroid (cenlon/cenlat, WGS84) falls inside the KP polygon are counted;
area_km2 summed overall and by RGI O2 subregion (so a subregional geodetic mass-balance rate
[Hugonnet et al. 2021] can be applied per subregion for the GMA correction, eq 8).
Output: 04_results/glacier_kp_area.txt, 04_results/glacier_kp.csv
"""
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point
from grid import kp_utm
from config import RESULTS, RAW

CSV = RAW / "rgi7" / "RGI2000-v7.0-G-global-attributes.csv"

def main():
    kp = kp_utm().to_crs(4326)
    kp_geom = kp.union_all() if hasattr(kp, "union_all") else kp.unary_union
    minx, miny, maxx, maxy = kp.total_bounds
    print(f"KP bbox WGS84: lon [{minx:.3f},{maxx:.3f}] lat [{miny:.3f},{maxy:.3f}]", flush=True)

    keep = []
    cols = ["rgi_id", "o1region", "o2region", "cenlon", "cenlat", "area_km2", "glac_name", "zmin_m", "zmax_m", "zmed_m"]
    for chunk in pd.read_csv(CSV, usecols=cols, chunksize=200_000,
                             dtype={"o1region": str, "o2region": str}):
        # RGI region 14 = South Asia West (Hindu Kush, Karakoram, W Himalaya)
        c = chunk[chunk["o1region"] == "14"]
        # fast bbox prefilter
        c = c[(c.cenlon >= minx) & (c.cenlon <= maxx) & (c.cenlat >= miny) & (c.cenlat <= maxy)]
        if len(c):
            keep.append(c)
    df = pd.concat(keep, ignore_index=True) if keep else pd.DataFrame(columns=cols)
    print(f"region-14 glaciers in KP bbox: {len(df)}", flush=True)

    # exact point-in-polygon on the KP boundary
    gdf = gpd.GeoDataFrame(df, geometry=[Point(xy) for xy in zip(df.cenlon, df.cenlat)], crs=4326)
    inside = gdf[gdf.within(kp_geom)].copy()
    inside.drop(columns="geometry").to_csv(RESULTS / "glacier_kp.csv", index=False)

    tot = inside.area_km2.sum()
    lines = ["Glacierized area within KP (RGI v7.0, centroid-in-polygon)",
             f"glaciers: {len(inside)}",
             f"total area: {tot:.1f} km2",
             f"elevation range of KP glaciers: zmin {inside.zmin_m.min():.0f} m .. zmax {inside.zmax_m.max():.0f} m",
             "area by RGI O2 subregion:"]
    for o2, g in inside.groupby("o2region"):
        lines.append(f"  {o2}: {g.area_km2.sum():8.1f} km2  ({len(g)} glaciers)")
    txt = "\n".join(lines)
    (RESULTS / "glacier_kp_area.txt").write_text(txt + "\n")
    print(txt, flush=True)

if __name__ == "__main__":
    main()
