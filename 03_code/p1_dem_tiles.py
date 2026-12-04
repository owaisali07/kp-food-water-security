"""Phase 1: determine the 1x1 deg Copernicus DEM GLO-30 tiles that intersect KP,
report on-disk vs missing, and (with --download) fetch missing tiles from the open AWS bucket.

Usage:
  python p1_dem_tiles.py            # report only
  python p1_dem_tiles.py --download # download missing tiles to 01_data_raw/copernicus_dem
"""
import sys, re, hashlib, datetime, json
import geopandas as gpd
import requests
from config import BOUNDARY_ADMIN1, REUSE, RAW

KP_NAMES = {"Khyber Pakhtunkhwa", "Khyber Pakhtunkhwa (KP)", "N.W.F.P.", "NWFP", "Khyber-Pakhtunkhwa"}
AWS = "https://copernicus-dem-30m.s3.amazonaws.com"
OUT = RAW / "copernicus_dem"


def tile_name(lat, lon):
    ns = f"N{lat:02d}" if lat >= 0 else f"S{abs(lat):02d}"
    ew = f"E{lon:03d}" if lon >= 0 else f"W{abs(lon):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def load_kp():
    g = gpd.read_file(BOUNDARY_ADMIN1)
    namecol = next((c for c in g.columns if g[c].astype(str).isin(KP_NAMES).any()), None)
    if namecol is None:
        # fall back: print available names for inspection
        print("Province name column not auto-detected. Columns:", list(g.columns))
        for c in g.columns:
            vals = [str(v) for v in g[c].unique()[:40]]
            if any("khyber" in v.lower() or "pakhtun" in v.lower() for v in vals):
                namecol = c
                break
    kp = g[g[namecol].astype(str).apply(lambda s: s in KP_NAMES or "khyber" in s.lower())]
    if kp.empty:
        raise SystemExit(f"KP polygon not found. Values in {namecol}: {sorted(g[namecol].unique())}")
    return kp.to_crs(4326)


def needed_tiles(kp):
    minx, miny, maxx, maxy = kp.total_bounds
    tiles = []
    for lat in range(int(miny // 1), int(maxy // 1) + 1):
        for lon in range(int(minx // 1), int(maxx // 1) + 1):
            # 1-deg cell polygon
            from shapely.geometry import box
            cell = box(lon, lat, lon + 1, lat + 1)
            if kp.intersects(cell).any():
                tiles.append((lat, lon))
    return tiles


def on_disk_tiles():
    have = set()
    for p in REUSE["dem_north"].glob("Copernicus_DSM_COG_10_*.tif"):
        m = re.search(r"_N(\d+)_00_E(\d+)_00_", p.name)
        if m:
            have.add((int(m.group(1)), int(m.group(2))))
    return have


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def download(lat, lon):
    name = tile_name(lat, lon)
    url = f"{AWS}/{name}/{name}.tif"
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{name}.tif"
    r = requests.get(url, stream=True, timeout=120)
    if r.status_code == 404:
        return ("no-tile(ocean/void)", None)  # Copernicus has no tile over pure ocean
    r.raise_for_status()
    with open(dst, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
    return ("downloaded", dst)


def main():
    do_dl = "--download" in sys.argv
    kp = load_kp()
    need = needed_tiles(kp)
    have = on_disk_tiles()
    missing = [t for t in need if t not in have]
    print(f"KP intersects {len(need)} DEM tiles; {len(have & set(need))} on disk (Paper 2); {len(missing)} missing.")
    print("Missing:", [tile_name(*t).split('COG_10_')[1].replace('_00_DEM','') for t in sorted(missing)])
    if not do_dl:
        print("\n(report only; rerun with --download to fetch)")
        return
    log = []
    for lat, lon in sorted(missing):
        status, dst = download(lat, lon)
        rec = {"tile": tile_name(lat, lon), "status": status}
        if dst:
            rec["sha256"] = sha256(dst)
            rec["bytes"] = dst.stat().st_size
        print(f"  {rec['tile']}: {status}" + (f"  {rec.get('bytes',0)/1e6:.1f} MB" if dst else ""))
        log.append(rec)
    (OUT / "SOURCE.txt").write_text(
        "Copernicus DEM GLO-30 (ESA), open AWS bucket s3://copernicus-dem-30m\n"
        f"Accessed {datetime.date.today()} via {AWS}\nLicence: Copernicus DEM licence (free)\n"
    )
    (OUT / "download_manifest.json").write_text(json.dumps(log, indent=2))
    print(f"\nWrote {OUT/'download_manifest.json'} and SOURCE.txt")


if __name__ == "__main__":
    main()
