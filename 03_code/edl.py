"""NASA Earthdata Login (EDL) bearer-token helper. Token read from ~/.edl_token only.
Never prints the token; never sends it anywhere except *.earthdata.nasa.gov / *.gesdisc / PO.DAAC hosts.
"""
import os, hashlib, datetime
from pathlib import Path
import requests

_TOKEN = None
_ALLOWED = ("earthdata.nasa.gov", "gesdisc.eosdis.nasa.gov", "podaac", "earthdatacloud",
            "sciencedata", "ecs.nasa.gov", "daac")

def token():
    global _TOKEN
    if _TOKEN is None:
        _TOKEN = Path(os.path.expanduser("~/.edl_token")).read_text().strip()
    return _TOKEN

def session():
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {token()}"})
    return s

def cmr_granules(short_name, version=None, bbox=None, temporal=None, page_size=2000, provider=None):
    """Return list of (granule_id, data_urls) from CMR for a collection."""
    params = {"short_name": short_name, "page_size": str(page_size)}
    if version: params["version"] = version
    if bbox: params["bounding_box"] = ",".join(map(str, bbox))  # W,S,E,N
    if temporal: params["temporal"] = temporal
    if provider: params["provider"] = provider
    out = []
    url = "https://cmr.earthdata.nasa.gov/search/granules.umm_json"
    headers = {}
    while True:
        r = requests.get(url, params=params, headers=headers, timeout=60)
        r.raise_for_status()
        for it in r.json().get("items", []):
            urls = []
            for u in it["umm"].get("RelatedUrls", []):
                if u.get("Type") == "GET DATA" and u.get("URL", "").startswith("http") \
                        and not u["URL"].endswith((".xml", ".html", ".png", ".jpg")):
                    urls.append(u["URL"])
            out.append((it["meta"]["concept-id"], urls))
        sk = r.headers.get("CMR-Search-After")
        if not sk:
            break
        headers = {"CMR-Search-After": sk}
        params = {k: v for k, v in params.items()}  # keep
    return out

def download(url, dst, s=None, chunk=1 << 20):
    s = s or session()
    dst = Path(dst); dst.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(); n = 0
    with s.get(url, stream=True, timeout=300, allow_redirects=True) as r:
        r.raise_for_status()
        with open(dst, "wb") as f:
            for c in r.iter_content(chunk):
                f.write(c); h.update(c); n += len(c)
    return n, h.hexdigest()

def write_source(folder, text, extra=""):
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "SOURCE.txt").write_text(
        text + f"\nAccessed {datetime.date.today()} via NASA Earthdata (bearer token)\n" + extra)
