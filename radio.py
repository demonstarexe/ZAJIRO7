# Daftar radio internet per negara dari Radio Browser (basis data terbuka)
import json
import random
import time
import urllib.parse
import urllib.request

KODE = {"Indonesia": "ID", "Amerika Serikat": "US", "Inggris": "GB", "India": "IN", "Australia": "AU",
        "Prancis": "FR", "Jerman": "DE", "Meksiko": "MX", "Brasil": "BR", "Jepang": "JP", "Mesir": "EG",
        "Rusia": "RU", "Tiongkok": "CN", "Korea Utara": "KP", "Korea Selatan": "KR", "Iran": "IR",
        "Ukraina": "UA", "Israel": "IL", "Singapura": "SG", "Malaysia": "MY", "Kanada": "CA", "Belanda": "NL"}
SERVER = ["de1", "nl1", "at1", "de2", "fi1"]
_cache = {}


def jawab(path, kueri):
    if path != "/radio":
        return None
    kode = KODE.get(urllib.parse.parse_qs(kueri).get("negara", [""])[0])
    if not kode:
        return "application/json", "[]"
    if kode in _cache and time.time() - _cache[kode][0] < 3600:
        return "application/json", _cache[kode][1]
    for s in random.sample(SERVER, len(SERVER)):
        url = (f"https://{s}.api.radio-browser.info/json/stations/bycountrycodeexact/{kode}"
               "?hidebroken=true&order=clickcount&reverse=true&limit=60")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ZAJIRO7/1.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.load(r)
        except Exception as e:
            print("radio gagal:", s, type(e).__name__)
            continue
        isi = json.dumps([{"nama": d["name"].strip(), "url": d["url_resolved"]} for d in data
                          if d.get("url_resolved", "").startswith("http") and not d.get("hls")][:30])
        _cache[kode] = (time.time(), isi)
        return "application/json", isi
    return "application/json", "null"
