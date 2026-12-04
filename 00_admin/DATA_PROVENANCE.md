# DATA_PROVENANCE — Paper 19 input datasets (SHA-256, provenance)

All inputs are open-access. GEE-served products (CHIRPS, ESA WorldCover, MODIS MOD13Q1 &
MCD12Q1, Copernicus GLO-30 DEM, SoilGrids, MERIT Hydro, ESA ERGo, JRC Global Surface Water,
GPW population) are accessed server-side via Google Earth Engine project (date-pinned in code)
and are not re-hashed here; their asset IDs and filter dates are in 03_code/.

| dataset file | size (MB) | accessed | SHA-256 | source | licence |
|---|---|---|---|---|---|
| `GRCTellus.JPL.200204_202609.GLO.RL06.3M.MSCNv04CRI.nc` | 46.4 | 2026-12-03 | `3522dd579cc10326…f9eafb64` | NASA PO.DAAC — JPL GRACE/GRACE-FO RL06.3 CRI mascons | public domain |
| `CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections.nc` | 114.0 | 2026-12-03 | `93783cbe19200869…a3047d3c` | UT CSR — GRACE/GRACE-FO RL06.3 mascons | public domain |
| `era5land_kp_monthly_2002_2026.nc` | 11.3 | 2026-12-03 | `4366251e962af5ff…09a21ab7` | Copernicus C3S / ECMWF ERA5-Land (CDS) | Copernicus licence |
| `GLHYMPS2.zip` | 2595.6 | 2026-12-04 | `ef28bfaeefcadf35…6714bf58` | Borealis doi:10.5683/SP2/TTJNIU — GLHYMPS 2.0 (Huscroft et al. 2018) | CC-BY 4.0 |
| `rgi7_pergla_5yr_10yr_20yr_rates.csv` | 185.4 | 2026-12-04 | `856ce623d1e0ceae…7dfba857` | OGGM mirror — Hugonnet et al. 2021 per-glacier geodetic rates (RGI v7.0) | CC-BY 4.0 |
| `RGI2000-v7.0-G-global-attributes.csv` | 74.7 | 2026-12-04 | `58846e0bee2e736d…355f1c7c` | RGI Consortium v7.0 global attributes (OGGM mirror) | CC-BY 4.0 |
| `pak_ppp_2020_constrained.tif` | 33.6 | 2026-12-03 | `706547258b124a70…5415ae57` | WorldPop 2020 constrained population, Pakistan | CC-BY 4.0 |
| `KhyberPakhtunkhwa-GroundwaterPotentialZones_10m.zip` | 82.8 | 2026-12-01 | `abf9a48ee6dde29c…f9cb307b` | Published 10-m KP groundwater-potential-zones map (Zenodo benchmark) | see Zenodo record |
| `AdnanSyed2022_Groundwater_Data_Peshawar.xlsx` | 0.1 | 2026-12-01 | `a04deea7982d509a…fe9244c5` | Peshawar tubewell groundwater dataset (Zenodo) | see Zenodo record |

*Full 64-char SHA-256 digests are stored in `00_admin/SHA256SUMS.txt`.*

Environment: Python venv (requirements.txt pins exact versions); analysis CRS EPSG:32642;
random seed 42 throughout. Code: 03_code/ (p2*/p3*/p4*/p5* pipeline).
