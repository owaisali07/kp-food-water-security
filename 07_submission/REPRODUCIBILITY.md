# Reproducibility appendix — Paper 19

**Manuscript:** *Groundwater potential, GRACE-derived depletion, and drinking-water and
food-security exposure in Khyber Pakhtunkhwa, Pakistan: a reproducible open-data assessment.*

Every quantitative value in the manuscript is produced by the analysis code and written to
`04_results/`; no number is hand-entered. This appendix lists the environment, the input
datasets (with SHA-256 checksums), the processing pipeline, and the fixed-seed settings needed
to reproduce the results.

## 1. Environment
- Python 3.12 (Windows), isolated virtual environment; exact packages pinned in
  `03_code/requirements.txt` (numpy, pandas, scipy, scikit-learn, xgboost, statsmodels,
  pymannkendall, rasterio/rioxarray, xarray/netCDF4, geopandas/shapely/pyproj/fiona,
  scikit-image, matplotlib, earthaccess, earthengine-api, cdsapi).
- Analysis projection: **EPSG:32642** (UTM zone 42N); KP-wide raster grid **90 m**;
  integration/downscaling grid **0.05° (EPSG:4326)**.
- Global random seed **42** (AHP Monte-Carlo, random-forest downscaling, all bootstraps).
- Google Earth Engine is used server-side for GEE-hosted predictors (asset IDs and filter
  dates are pinned in `03_code/`); NASA Earthdata and Copernicus CDS for direct downloads.

## 2. Input datasets
Open-access only. File-level SHA-256 checksums and access dates are in
`00_admin/DATA_PROVENANCE.md` and `00_admin/SHA256SUMS.txt`. Principal sources: GRACE/GRACE-FO
mascons (JPL RL06.3 CRI; CSR RL06.3), GLDAS-2.1 Noah, ERA5-Land, Copernicus GLO-30 DEM, ESA
WorldCover 2021, MODIS MOD13Q1/MCD12Q1, SoilGrids, MERIT Hydro, ESA ERGo, CHIRPS, GLHYMPS 2.0,
Hugonnet et al. (2021) per-glacier geodetic rates (RGI v7.0), JRC Global Surface Water,
WorldPop 2020, a published 10-m KP groundwater-potential benchmark map, and a 105-point
Peshawar tubewell survey.

## 3. Pipeline (run from `03_code/` with the venv interpreter)
1. **Potential (AHP):** `p2a_lithology_glhymps.py` → `p2b_gwpi.py` → `p2b_benchmark.py`
   (12-factor GWPI, Saaty weights, benchmark κ and well AUC).
2. **Depletion (GRACE, Eq. 8):** `p3_glacier_area.py`, `p3_gma.py`, `p3_rsa.py`,
   `p3_h4_corrections.py` (ensemble GWSA trend; glacier/reservoir corrections; H4).
3. **Downscaling (indicative):** `p3_downscale.py` (random-forest, rescaled to the
   glacier-corrected KP mean).
4. **Integration & exposure:** `p4_integration.py`, `p4_exposure.py`, `p4_validation.py`
   (bivariate classes, Getis-Ord Gi\*, management zones, concentration ratios, hypothesis
   ledger, Monte-Carlo / LOFO robustness).
5. **Figures, tables, QA:** `p5_figures.py`, `p5_tables.py`, `p5_qa_ledger.py`,
   `p5_provenance.py` (7 figures at 600 dpi; `04_results/TABLES.md`;
   `00_admin/NUMBERS_LEDGER.csv`; checksums).

## 4. Traceability / QA
- `00_admin/NUMBERS_LEDGER.csv` grounds each headline number to its source result file
  (25/25 verified present in both source and manuscript).
- `04_results/crossref_check.txt` records the Crossref DOI verification of the reference list
  (10/10 sampled DOIs resolved to the correct records).
- `00_admin/DEVIATIONS.md` logs every documented fallback from the binding methodology
  (e.g. AHP-only potential map where open borewell data are unavailable; GLHYMPS 2.0 lithology
  surrogate; ERA5-Land substituting for GLDAS-2.1 CLSM; indicative downscaled depletion field;
  reservoir term treated as a bounded sensitivity).

## 5. Known limits (see manuscript §5)
GRACE resolves only the KP-mean trend (native ~3°); the 0.05° depletion field is indicative,
not well-validated. The potential map is AHP-only. These are stated explicitly and do not
affect the two load-bearing results (glacier-corrected depletion H4; exposure concentration H6),
which rest on independent, well-constrained data.
