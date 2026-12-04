"""Paper 19 — shared configuration (paths, CRS, parameters). Single source of truth for code."""
from pathlib import Path

ROOT = Path(r"D:\Papers\Paper 19")
RAW = ROOT / "01_data_raw"
PROC = ROOT / "02_data_processed"
CODE = ROOT / "03_code"
RESULTS = ROOT / "04_results"
FIGURES = ROOT / "05_figures"
ADMIN = ROOT / "00_admin"

# Reuse locations from earlier papers (verified on disk 2026-12-03)
REUSE = {
    "dem_north": Path(r"D:\Papers\Paper 2\data\raw\dem"),
    "soil": Path(r"D:\Papers\Paper 2\data\raw\soil"),
    "climate": Path(r"D:\Papers\Paper 2\data\raw\climate"),
    "glacier": Path(r"D:\Papers\Paper 2\data\raw\glacier"),
    "era5_cache": Path(r"D:\Papers\Paper 7\analysis\cache"),
    "boundaries": Path(r"D:\Papers\Paper 8\data_raw\01_boundaries"),
}
BOUNDARY_ADMIN1 = REUSE["boundaries"] / "pak_admin1_em.shp"   # provinces incl. merged
BOUNDARY_ADMIN2 = REUSE["boundaries"] / "pak_admin2_em.shp"   # districts incl. 2018 merges

# On-disk inputs
GWPZ_BENCHMARK_ZIP = ROOT / "Datasets/raw/zenodo_13931885_KP_GWPZ_10m/KhyberPakhtunkhwa-GroundwaterPotentialZones_10m.zip"
PESHAWAR_WELLS_XLSX = ROOT / "Datasets/raw/zenodo_7225184_Peshawar_wells/AdnanSyed2022_Groundwater_Data_Peshawar.xlsx"

# Analysis parameters (from METHOD_SPEC)
GEE_PROJECT = "eighth-effect-409505"   # account owais.ali.bahria@gmail.com (verified 2026-12-03)
TEHSIL_ASSET = "projects/eighth-effect-409505/assets/Tehsil_Pakistan"  # admin fallback (577 feat)
CRS_ANALYSIS = "EPSG:32642"   # UTM zone 42N (WGS84)
CRS_BENCHMARK = "EPSG:32443"  # WGS72BE / UTM 43N  (datum shift required)
RES_KP_M = 30
RES_PESHAWAR_M = 10
VIF_THRESHOLD = 5
AHP_N_FACTORS = 12
AHP_CR_MAX = 0.10
SEED = 42
PESHAWAR_BASIN_DISTRICTS = ["Peshawar", "Charsadda", "Nowshera", "Mardan", "Swabi"]
ALLUVIAL_BASINS = ["Peshawar", "Bannu", "Dera Ismail Khan"]  # H1/H2

for d in (RAW, PROC, RESULTS, FIGURES):
    d.mkdir(parents=True, exist_ok=True)
