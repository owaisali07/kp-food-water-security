"""Part C: download ERA5-Land monthly means over KP (2nd land model for GWSA ensemble, deviation D4).
Variables: volumetric soil water L1-4, snow depth water equivalent, skin reservoir content (canopy).
Saved raw to 01_data_raw/era5_land/. Conversion to mm (layer depths) happens in the GWSA step.
"""
import cdsapi, datetime
from config import RAW

OUT = RAW / "era5_land"; OUT.mkdir(parents=True, exist_ok=True)
dst = OUT / "era5land_kp_monthly_2002_2026.nc"

def main():
    years = [str(y) for y in range(2002, 2027)]
    c = cdsapi.Client()
    c.retrieve(
        "reanalysis-era5-land-monthly-means",
        {
            "product_type": "monthly_averaged_reanalysis",
            "variable": [
                "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2",
                "volumetric_soil_water_layer_3", "volumetric_soil_water_layer_4",
                "snow_depth_water_equivalent", "skin_reservoir_content",
            ],
            "year": years,
            "month": [f"{m:02d}" for m in range(1, 13)],
            "time": "00:00",
            "area": [37.5, 69.0, 31.0, 74.5],  # N, W, S, E (KP)
            "data_format": "netcdf",
            "download_format": "unarchived",
        },
        str(dst),
    )
    (OUT / "SOURCE.txt").write_text(
        "ERA5-Land monthly means (ECMWF, Copernicus CDS)\n"
        "reanalysis-era5-land-monthly-means; vars: swvl1-4, sd (SWE), src (canopy)\n"
        f"KP area [37.5,69,31,74.5]; 2002-2026; accessed {datetime.date.today()}\nLicence: CC BY 4.0\n")
    print("ERA5-Land downloaded ->", dst)

if __name__ == "__main__":
    main()
