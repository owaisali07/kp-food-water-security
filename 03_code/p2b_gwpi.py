"""Part B: AHP GWPI map (eq 4) = sum_j w_j * r_ij on the 90 m KP grid.
Each factor reclassified to ratings 1-5 (5 = most favourable for groundwater potential):
 - continuous factors: quintile classes in the favourable direction
 - categorical factors (lithology, geomorphology, LULC): lookup tables
Robust to missing factors: renormalises weights over available factors and logs it (provisional).
Outputs: 04_results/gwpi.tif (index), gwpi_classes.tif (1-5 quantile GWPZ classes), gwpi_report.txt
"""
import numpy as np, pandas as pd, rasterio
from grid import target_grid, kp_mask, warp_to_grid, save
from config import PROC, RESULTS

FACT = PROC/"factors"
# factor file (None if sourced elsewhere), direction for continuous ('asc'=high is favourable)
CONT = {
    "rainfall": ("rainfall_chirps_mm.tif", "asc"),
    "ndvi": ("ndvi_modis.tif", "asc"),
    "elevation": ("elevation.tif", "desc"),
    "slope": ("slope.tif", "desc"),
    "twi": ("twi.tif", "asc"),
    "drainage_density": ("drainage_density.tif", "desc"),
    "distance_to_rivers": ("distance_to_rivers.tif", "desc"),
    "soil_permeability": ("soil_sand_pct.tif", "asc"),  # sand% proxy for permeability
    "lineament_density": ("lineament_density.tif", "asc"),
    "lithology": ("lithology_logk.tif", "asc"),  # GLHYMPS 2.0 logK (m2); higher=more transmissive (dev D7)
}
WORLDCOVER_RATING = {10:4,20:3,30:3,40:5,50:1,60:2,70:1,80:4,90:5,95:5,100:2}
# ERGo SRTM landform classes -> rating (valley/flat/footslope favourable; peak/ridge not)
LANDFORM_RATING = {11:1,12:1,13:2,14:2,15:3,21:4,22:4,23:5,24:4,31:4,32:3,33:2,34:2,41:5,42:4}

def quintile_rating(arr, direction, mask):
    v = arr[mask & np.isfinite(arr)]
    qs = np.nanpercentile(v, [20,40,60,80])
    r = np.digitize(arr, qs).astype("float32") + 1   # 1..5
    if direction == "desc":
        r = 6 - r
    r[~mask] = np.nan
    return r

def cat_rating(arr, table, mask, default=3):
    r = np.full(arr.shape, default, "float32")
    for k, val in table.items():
        r[arr == k] = val
    r[~np.isfinite(arr)] = np.nan; r[~mask] = np.nan
    return r

def main():
    transform, width, height, kp = target_grid()
    mask = kp_mask(transform, width, height, kp)
    weights = pd.read_csv(RESULTS/"ahp_weights.csv").set_index("factor")["weight"].to_dict()

    ratings, used = {}, {}
    for f, (fn, d) in CONT.items():
        p = FACT/fn
        if p.exists():
            ratings[f] = quintile_rating(warp_to_grid(p, transform, width, height), d, mask)
            used[f] = weights[f]
    # categorical
    if (FACT/"worldcover_2021.tif").exists():
        from rasterio.enums import Resampling
        lc = warp_to_grid(FACT/"worldcover_2021.tif", transform, width, height, resampling=Resampling.nearest)
        ratings["lulc"] = cat_rating(lc, WORLDCOVER_RATING, mask); used["lulc"] = weights["lulc"]
    if (FACT/"geomorphology.tif").exists():
        from rasterio.enums import Resampling
        gm = warp_to_grid(FACT/"geomorphology.tif", transform, width, height, resampling=Resampling.nearest)
        ratings["geomorphology"] = cat_rating(gm, LANDFORM_RATING, mask); used["geomorphology"] = weights["geomorphology"]
    if (FACT/"lithology.tif").exists():
        from rasterio.enums import Resampling
        li = warp_to_grid(FACT/"lithology.tif", transform, width, height, resampling=Resampling.nearest)
        # lithology rating table filled when GLiM is in; default mid
        ratings["lithology"] = cat_rating(li, {}, mask); used["lithology"] = weights["lithology"]

    wsum = sum(used.values())
    gwpi = np.zeros((height, width), "float32")
    for f, r in ratings.items():
        gwpi += (used[f]/wsum) * np.nan_to_num(r)
    gwpi[~mask] = np.nan

    qs = np.nanpercentile(gwpi[mask], [20,40,60,80])
    classes = (np.digitize(gwpi, qs) + 1).astype("float32"); classes[~mask] = np.nan
    save(gwpi, transform, RESULTS/"gwpi.tif")
    save(classes, transform, RESULTS/"gwpi_classes.tif")

    missing = [f for f in list(CONT)+["lulc","geomorphology","lithology"] if f not in used]
    rep = [f"GWPI computed from {len(used)}/12 factors (weights renormalised over available).",
           f"missing: {missing if missing else 'none'}",
           f"GWPI range {np.nanmin(gwpi):.3f}..{np.nanmax(gwpi):.3f}",
           "class pixel counts (1=very low .. 5=very high):"]
    for c in range(1,6):
        rep.append(f"  class {c}: {int(np.nansum(classes==c))}")
    status = "FINAL (12/12)" if not missing else "PROVISIONAL"
    rep.insert(0, f"STATUS: {status}")
    (RESULTS/"gwpi_report.txt").write_text("\n".join(rep)+"\n")
    print("\n".join(rep))

if __name__ == "__main__":
    main()
