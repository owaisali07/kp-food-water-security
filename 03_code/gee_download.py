"""Robust GEE raster download: split a bbox into a grid and fetch each sub-tile via
getDownloadURL SEQUENTIALLY with retry/backoff, then mosaic with rasterio.
Avoids geedim's concurrency/memory failures on heavy server-side computations (e.g. S2 medians).
"""
import time, zipfile, io, tempfile, os
import numpy as np, requests, ee, rasterio
from rasterio.merge import merge

def _tile_grid(bbox, nx, ny):
    w, s, e, n = bbox
    xs = np.linspace(w, e, nx + 1); ys = np.linspace(s, n, ny + 1)
    for i in range(nx):
        for j in range(ny):
            yield [xs[i], ys[j], xs[i + 1], ys[j + 1]]

def _fetch_tile(image, sub, scale, crs, tries=5):
    region = ee.Geometry.Rectangle(sub)
    params = {"region": region, "scale": scale, "crs": crs, "format": "GEO_TIFF"}
    last = None
    for k in range(tries):
        try:
            url = image.getDownloadURL(params)
            r = requests.get(url, timeout=300)
            if r.status_code == 200 and r.content[:2] in (b"II", b"MM", b"PK"):
                data = r.content
                if data[:2] == b"PK":  # zip
                    z = zipfile.ZipFile(io.BytesIO(data))
                    tn = [n for n in z.namelist() if n.endswith(".tif")][0]
                    return z.read(tn)
                return data
            last = f"HTTP {r.status_code}: {r.text[:100]}"
        except Exception as ex:
            last = f"{type(ex).__name__}: {str(ex)[:100]}"
        time.sleep(2 ** k)  # backoff
    raise RuntimeError(f"tile {sub} failed after {tries}: {last}")

def download_image(image, bbox, scale, out_path, nx=8, ny=8, crs="EPSG:4326", log=print):
    tmpd = tempfile.mkdtemp(prefix="gee_")
    paths = []
    tiles = list(_tile_grid(bbox, nx, ny))
    for idx, sub in enumerate(tiles):
        tif = _fetch_tile(image, sub, scale, crs)
        p = os.path.join(tmpd, f"t{idx:03d}.tif")
        with open(p, "wb") as f:
            f.write(tif)
        paths.append(p)
        if idx % 8 == 0:
            log(f"  tile {idx+1}/{len(tiles)}")
    srcs = [rasterio.open(p) for p in paths]
    mosaic, tr = merge(srcs)
    meta = srcs[0].meta.copy()
    meta.update(height=mosaic.shape[1], width=mosaic.shape[2], transform=tr, count=mosaic.shape[0])
    with rasterio.open(out_path, "w", **meta) as dst:
        dst.write(mosaic)
    for s in srcs:
        s.close()
    for p in paths:
        os.remove(p)
    os.rmdir(tmpd)
    log(f"mosaicked {len(tiles)} tiles -> {out_path}")
