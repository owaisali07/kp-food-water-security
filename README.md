# From Hotspots to Safe Harvests: A Spatially Targeted Path to Food-Water Security in Khyber Pakhtunkhwa, Pakistan

Owais Ali¹, Laiba Tanvir², Muhammad Shahid Iqbal¹ — ¹Department of Space Science, Institute of
Space Technology, Islamabad; ²Department of Meteorology, COMSATS University Islamabad, Pakistan.

A fully open, reproducible assessment of groundwater **potential**, GRACE-derived
**depletion** (with an explicit glacier-mass correction), and **food-/drinking-water
security exposure** across Khyber Pakhtunkhwa (KP). Every quantitative result is produced
by the code here and written to `04_results/`; no value is hand-entered.

## Key findings
- Raw KP water-storage loss is **−7.9 mm yr⁻¹**, but **~58 % is Himalayan/Hindu-Kush
  glacier melt**; the glacier-corrected groundwater depletion is **−3.3 ± 1.3 mm yr⁻¹**.
- The best aquifers deplete fastest: the high-potential/high-depletion "paradox" class is
  the single largest zone (**18.3 % of KP**).
- Depletion over-concentrates on people and food: population concentration ratio **1.93**,
  cropland **2.36** — so the risk is **spatially targetable** (18,570 km² MAR-priority and
  15,185 km² abstraction-control zones).
- The emerging crisis is one of **quantity, not contamination** (Peshawar tubewells: TDS
  exceedance 1 %, nitrate 0 % of WHO limits).

## Repository structure
| Path | Contents |
|---|---|
| `03_code/` | Analysis pipeline (AHP potential, GRACE Eq. 8 depletion, glacier/reservoir correction, downscaling, integration, exposure, validation, figures, documents) |
| `04_results/` | Derived results: rasters, tables (`TABLES.md`), per-cell/per-district CSVs, verification files |
| `05_figures/` | Publication figures (600 dpi) |
| `06_manuscript/` | Submission set — `Title_Page`, `Manuscript`, `Supplementary_Material`, `Cover_Letter`, `Highlights` (Word + PDF), and `Supplementary_Data/` (CSV data files) |
| `07_submission/` | Packaged submission (manuscript, figures, provenance, checksums, reproducibility) |
| `Manuscript/` | Authoritative manuscript source (`.md`), Springer `sn-jnl` LaTeX (`.tex`) |
| `00_admin/` | `DATA_PROVENANCE.md`, `SHA256SUMS.txt`, `DATA_INVENTORY.csv`, `DEVIATIONS.md`, `METHOD_SPEC.md`, `NUMBERS_LEDGER.csv` |
| `requirements.txt` | Pinned Python environment |

## Data availability
All **input** datasets are open-access and are **referenced by DOI**, not re-hosted here
(they total several GB). Sources, access dates and SHA-256 checksums are in
`00_admin/DATA_PROVENANCE.md` and `00_admin/DATA_INVENTORY.csv`. Principal inputs:
GRACE/GRACE-FO mascons (JPL RL06.3 CRI; CSR RL06.3), GLDAS-2.1 Noah, ERA5-Land, Copernicus
GLO-30 DEM, ESA WorldCover, MODIS MOD13Q1/MCD12Q1, SoilGrids, MERIT Hydro, ESA ERGo, CHIRPS,
GLHYMPS 2.0, Hugonnet et al. (2021) glacier rates (RGI v7.0), JRC Global Surface Water,
WorldPop, a published 10-m KP groundwater-potential benchmark, and a Peshawar tubewell survey.
**Derived** results needed to reproduce the figures/tables are included in `04_results/`.
To archive the large inputs/intermediates with a citable DOI, deposit `02_data_processed/`
on Zenodo and link it from `DATA_PROVENANCE.md`.

## Reproducing
```bash
python -m venv .venv && . .venv/Scripts/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# from 03_code/ : AHP → GRACE/Eq.8 → glacier/reservoir → downscaling → integration →
#                 exposure → validation → figures → documents (see 00_admin/METHOD_SPEC.md)
```
Analysis CRS EPSG:32642 (UTM 42N); fixed random seed 42 throughout. Reference DOIs were
verified against Crossref (`04_results/crossref_check.txt`).

## Licence
Code: MIT (`LICENSE`). Figures, tables and derived data: CC-BY 4.0. Third-party input
datasets retain their own licences (see `DATA_PROVENANCE.md`).
