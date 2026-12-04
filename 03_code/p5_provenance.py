"""Phase 5: reproducibility — SHA-256 checksums + provenance of input datasets.
Output: 00_admin/DATA_PROVENANCE.md
"""
import hashlib, datetime as dt
from pathlib import Path
from config import ROOT, RAW, ADMIN, PESHAWAR_WELLS_XLSX, GWPZ_BENCHMARK_ZIP

def sha256(p, buf=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while (b := f.read(buf)):
            h.update(b)
    return h.hexdigest()

# (path, source, license)
INPUTS = [
    (RAW/"grace_jpl"/"GRCTellus.JPL.200204_202609.GLO.RL06.3M.MSCNv04CRI.nc",
     "NASA PO.DAAC — JPL GRACE/GRACE-FO RL06.3 CRI mascons", "public domain"),
    (RAW/"grace_csr"/"CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections.nc",
     "UT CSR — GRACE/GRACE-FO RL06.3 mascons", "public domain"),
    (RAW/"era5_land"/"era5land_kp_monthly_2002_2026.nc",
     "Copernicus C3S / ECMWF ERA5-Land (CDS)", "Copernicus licence"),
    (RAW/"glhymps"/"GLHYMPS2.zip",
     "Borealis doi:10.5683/SP2/TTJNIU — GLHYMPS 2.0 (Huscroft et al. 2018)", "CC-BY 4.0"),
    (RAW/"hugonnet"/"rgi7_pergla_5yr_10yr_20yr_rates.csv",
     "OGGM mirror — Hugonnet et al. 2021 per-glacier geodetic rates (RGI v7.0)", "CC-BY 4.0"),
    (RAW/"rgi7"/"RGI2000-v7.0-G-global-attributes.csv",
     "RGI Consortium v7.0 global attributes (OGGM mirror)", "CC-BY 4.0"),
    (RAW/"worldpop"/"pak_ppp_2020_constrained.tif",
     "WorldPop 2020 constrained population, Pakistan", "CC-BY 4.0"),
    (GWPZ_BENCHMARK_ZIP,
     "Published 10-m KP groundwater-potential-zones map (Zenodo benchmark)", "see Zenodo record"),
    (PESHAWAR_WELLS_XLSX,
     "Peshawar tubewell groundwater dataset (Zenodo)", "see Zenodo record"),
]

def main():
    rows = ["# DATA_PROVENANCE — Paper 19 input datasets (SHA-256, provenance)\n",
            "All inputs are open-access. GEE-served products (CHIRPS, ESA WorldCover, MODIS MOD13Q1 &",
            "MCD12Q1, Copernicus GLO-30 DEM, SoilGrids, MERIT Hydro, ESA ERGo, JRC Global Surface Water,",
            "GPW population) are accessed server-side via Google Earth Engine project (date-pinned in code)",
            "and are not re-hashed here; their asset IDs and filter dates are in 03_code/.\n",
            "| dataset file | size (MB) | accessed | SHA-256 | source | licence |",
            "|---|---|---|---|---|---|"]
    for p, srcname, lic in INPUTS:
        p = Path(p)
        if not p.exists():
            rows.append(f"| {p.name} | MISSING | — | — | {srcname} | {lic} |")
            continue
        sz = p.stat().st_size / 1e6
        acc = dt.date.fromtimestamp(p.stat().st_mtime).isoformat()
        digest = sha256(p)
        rows.append(f"| `{p.name}` | {sz:.1f} | {acc} | `{digest[:16]}…{digest[-8:]}` | {srcname} | {lic} |")
        print(f"hashed {p.name} ({sz:.0f} MB)")
    rows += ["\n*Full 64-char SHA-256 digests are stored in `00_admin/SHA256SUMS.txt`.*",
             "\nEnvironment: Python venv (requirements.txt pins exact versions); analysis CRS EPSG:32642;",
             "random seed 42 throughout. Code: 03_code/ (p2*/p3*/p4*/p5* pipeline)."]
    (ADMIN/"DATA_PROVENANCE.md").write_text("\n".join(rows)+"\n", encoding="utf-8")

    # full digests
    full = []
    for p, *_ in INPUTS:
        p = Path(p)
        if p.exists():
            full.append(f"{sha256(p)}  {p.name}")
    (ADMIN/"SHA256SUMS.txt").write_text("\n".join(full)+"\n", encoding="utf-8")
    print(f"\nwrote DATA_PROVENANCE.md + SHA256SUMS.txt ({len(full)} files hashed)")

if __name__ == "__main__":
    main()
