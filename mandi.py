"""Live mandi prices from data.gov.in (Agmarknet). Set DATA_GOV_API_KEY (free key from data.gov.in).
Returns average modal price in ₹/quintal. Falls back silently to the defaults in data.py."""
import os, json, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
_cache = {}
def _one(a):
    name, state = a
    hit = _cache.get(a)
    if hit and time.time() - hit[1] < 6 * 3600: return name, hit[0]
    p = None
    for st in ([state, None] if state else [None]):
        try:
            q = {"api-key": os.environ["DATA_GOV_API_KEY"], "format": "json", "limit": 50, "filters[commodity]": name}
            if st: q["filters[state]"] = st
            d = json.load(urllib.request.urlopen(URL + "?" + urllib.parse.urlencode(q), timeout=6))
            v = [float(r["modal_price"]) for r in d.get("records", []) if r.get("modal_price")]
            if v: p = sum(v) / len(v); break
        except Exception: pass
    _cache[a] = (p, time.time()); return name, p
def live_prices(names, state=None):
    if not os.environ.get("DATA_GOV_API_KEY"): return {}
    with ThreadPoolExecutor(5) as ex: res = list(ex.map(_one, [(n, state) for n in names]))
    return {n: p for n, p in res if p}
