# DEVIATIONS.md — Paper 19

Every departure from METHOD_SPEC / master prompt: what, why, effect on results.

| # | Date | What | Why | Effect |
|---|------|------|-----|--------|
| D1 | 2026-12-03 | conda env "paper19" -> Python `venv` | conda not installed on machine | none on results; `requirements.txt` + exact versions logged for reproducibility |
| D2 | 2026-12-03 | Standalone GDAL/osgeo not installed | rasterio+fiona ship embedded GDAL wheels; avoids Windows build breakage | none; all raster/vector IO via rasterio/fiona/geopandas |
| D3 | 2026-12-03 | **Open-data well fallback LOCKED** (user decision) | no open borewell/specific-capacity or observation-well series; agencies requested in parallel | potential map = **AHP only** (no FR/RF/XGBoost); **H3 = not testable with open data**; depletion validated at **basin scale only**; downscaled 0.05deg field = indicative. Revisit if agency data arrives. |

| D4 | 2026-12-03 | 2nd land model = **ERA5-Land** (not GLDAS-2.1 CLSM) | GLDAS-2.1 CLSM monthly does not exist in GES DISC/CMR (CLSM only in the GRACE-DA product GRACEDADM, which assimilates GRACE and is barred by the integrity rule). ERA5-Land is explicitly sanctioned as "a check" in the methodology and does not assimilate GRACE. | 4-member ensemble = {JPL,CSR} mascons x {GLDAS-2.1 Noah, ERA5-Land}; spread = GWSA uncertainty |

| D5 | 2026-12-03 | KP-wide NDVI from **MODIS MOD13Q1 250 m** (not Sentinel-2) | S2 multi-year median busts GEE interactive-memory limit for KP-wide getDownloadURL (batch Export has no local-retrieval path here). MODIS NDVI dry-season mean is light + reliable. | KP-wide NDVI factor at 250 m (reclassified to 5 AHP classes anyway); Sentinel-2 10 m NDVI reserved for the Peshawar Basin deep-dive. Dynamic World "dynamics" deferred as supplementary (WorldCover 2021 is the LULC factor). |

| D6 | 2026-12-03 | KP-wide analysis grid = **90 m** (not 30 m) | 30 m over ~100,000 km2 = ~10^8 cells/factor x 12 factors — not tractable in-memory on this single machine. 90 m = ~1.2x10^7 cells, coherent with WorldPop 100 m and coarse GRACE; AHP reclassifies factors to 5 classes so 90 m is adequate for province-wide zonation. | KP-wide GWPZ map + benchmark kappa + H1/H2/H5 at 90 m; **Peshawar Basin deep-dive at 30 m** (as methodology's "10-30 m for Peshawar Basin"). Stated as a limitation. |

| D7 | 2026-12-03 (RESOLVED 2026-12-04) | Lithology factor = **GLHYMPS 2.0 permeability** (not GLiM categorical) | PANGAEA (only GLiM host, DOI 10.1594/PANGAEA.788537) stayed 500/503 across all retries incl. 2026-12-04. Fell back to GLHYMPS 2.0 near-surface permeability logK_Ferr (Huscroft et al. 2018, Borealis doi:10.5683/SP2/TTJNIU, CC-BY 4.0), the standard hydraulic-property surrogate derived from GLiM lithology. 2.6 GB global shapefile; KP read via /vsizip/+pyogrio bbox (2053 polygons), rasterized to 90 m. | Lithology is now a CONTINUOUS ascending factor (logK -16.5..-10.5 m2; higher=more transmissive) instead of categorical. **GWPI FINAL 12/12** (range 1.58-4.70). Benchmark re-run: kappa 0.093, well-AUC GWPI 0.522 ~ benchmark 0.527. Stated as a limitation (permeability surrogate, not mapped lithostratigraphy). |
| D8 | 2026-12-03 | Lineament density = automatic Canny-edge extraction only | Manual editing against GSP fault maps not feasible autonomously; GSP unavailable | lineament factor is an automated proxy (DEM 4-azimuth hillshades); stated as limitation; S2 band-ratio enhancement reserved for Peshawar Basin |
| D9 | 2026-12-04 | Reservoir storage anomaly (RSA) from **JRC GSW surface area via full-pool ratio**, not DAHITI levels | DAHITI virtual-station levels are gated (registration/API key); JRC Global Surface Water area is open. Storage approximated as live_capacity x (area/full-pool-area) for Tarbela+Warsak. | RSA seasonal amplitude over KP ~102 mm w.e. (real, large). RSA TREND +1.1 mm/yr is proxy-limited (area->storage nonlinearity + Landsat sampling gaps, JRC ends 2021) and treated as a **bounded sensitivity (+/-~1 mm/yr), not a point correction**. H4 headline uses glacier-only correction over full 2002-2026 period: GWSA -3.30+/-1.32 mm/yr. Reservoir does not change the H4 conclusion. |
| D10 | 2026-12-04 | GMA from Hugonnet 2021 **per-glacier geodetic rates (OGGM RGI7-keyed CSV)**, not the 100m gridded dh/dt | The 100 m 5-yr gridded dh/dt is a large tiled download; OGGM publishes the same Hugonnet (2021) data as per-glacier 5/10/20-yr rates keyed directly to RGI v7.0 ids (open mirror, no auth). Summed dmdt over the 3723 KP glaciers; 2015-2020 rate carried to 2025 per methodology. | Identical underlying dataset [40]; aggregation is per-glacier not per-100m-pixel. GMA period-matched trend -4.82 mm/yr. Equivalent for a KP-scale correction; stated in methods. |

## Pending deviations (to confirm once Phase 1/2 run)
- GLDAS-2.2 CLSM (assimilates GRACE) -> use **GLDAS-2.1 CLSM (no DA)** as 2nd land model; 2.2 = sensitivity only. [integrity rule]
- GSP geological maps unavailable -> GLiM + Macrostrat fallback for lithology factor. [Table II]
- No borewell/specific-capacity data -> AHP-only potential map; FR/RF/XGBoost not trained; H3 = not testable with open data. [Table II]
- No observation-well series -> depletion validated at basin scale only; downscaled 0.05deg field = indicative. [Table II]
- Glacier [40] ends 2019 -> extend to 2025 at 2015-2019 regional rate; H4 reported with and without correction. [integrity rule]

## D11 — Fig 1 (GWPZ) tile-seam removal (display-only, zero-fabrication preserved)
The 90 m GWPI mosaic inherits faint straight SEAM lines at the tile boundaries of its
GEE/DEM source factors. Technique added (03_code/p5_deseam.py; writes gwpi_smooth.tif +
gwpi_classes_smooth.tif, used ONLY by fig1):
  (1) nearest-fill nodata; (2) iterative detection of coherent thin seam lines via the
  length-mean of the across-line 2nd difference, then wide-band (+/-8 px) linear
  interpolation across them; (3) 3x3 median + sigma-0.8 gaussian; (4) re-quintile and a
  7 px MAJORITY filter on the ordinal zones (removes thin class stripes the quintile step
  amplifies). Result correlates 0.93 with the original gwpi.tif (faithful).
NOTE: a few strong seams are genuine ~0.3-unit LEVEL offsets between adjacent source
export tiles (measured by transect). Any GLOBAL tile-leveling (cumulative step match or
Poisson gradient-domain) that erases them drops the spatial correlation to 0.42-0.65 --
i.e. it distorts the real pattern -- so it was REJECTED. The complete fix is to re-export
the offending conditioning factor as a single seamless mosaic and recompute GWPI.
The quantitative classification/counts in the paper still come from the un-smoothed
gwpi.tif / gwpi_classes.tif; p5_deseam.py affects only the fig1 image.
