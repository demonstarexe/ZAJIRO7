# ANALIS BERITA SERANGAN SIBER GLOBAL
# Hanya memakai library bawaan Python 3.8+ (tanpa pip install)

import csv
import html
import os
import re
import socket
import time
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

BANNER = r"""
                              /\                 /\
                             /  \'._   (\_/)   _.'/  \
        _.-------------------|.''._'--(o.o)--'_.''.|-------------------._
      .'                      \_ / `;=/ " \=;` \ _/                      '.
     /                          `\__| \___/ |__/`                          \
    |                                \(_|_)/                                |
    |                        R E N J I R O 7 7 7                            |
    |                                                                       |
    |    _.._       _.._       _.._               _.._       _.._    _.._   |
     \ .'    '.   .'    '.   .'    '.           .'    '.   .'    '..'    '. /
      V        '.'        '.'       '.         .'      '.'       '.'      V
                                      '.     .'
                                        \   /
                                         \_/

                    Analis Berita Serangan Siber Global
"""

# Media keamanan siber internasional
FEED_SIBER = [
    "https://feeds.feedburner.com/TheHackersNews",
    "https://www.bleepingcomputer.com/feed/",
    "https://www.securityweek.com/feed/",
    "https://krebsonsecurity.com/feed/",
    "https://therecord.media/feed",
    "https://www.darkreading.com/rss.xml",
]

# Google News per wilayah: (bahasa, negara, ceid, kata kunci)
WILAYAH = [
    ("en-US", "US", "US:en", "cyberattack OR ransomware OR data breach"),
    ("en-GB", "GB", "GB:en", "cyber attack"),
    ("en-IN", "IN", "IN:en", "cyber attack"),
    ("en-AU", "AU", "AU:en", "cyber attack"),
    ("id", "ID", "ID:id", "serangan siber OR peretasan OR kebocoran data"),
    ("fr", "FR", "FR:fr", "cyberattaque"),
    ("de", "DE", "DE:de", "Cyberangriff"),
    ("es-419", "MX", "MX:es-419", "ciberataque"),
    ("pt-BR", "BR", "BR:pt-419", "ataque hacker"),
    ("ja", "JP", "JP:ja", "サイバー攻撃"),
    ("ar", "EG", "EG:ar", "هجوم إلكتروني"),
]

# Awalan kata (dicocokkan dari awal kata)
KATEGORI = {
    "Ransomware": ["ransomware", "ransom", "extortion", "pemerasan", "rançongiciel"],
    "Kebocoran Data": ["breach", "leak", "stolen data", "data theft", "kebocoran", "bocor", "fuite de données", "datenleck", "filtración"],
    "Phishing/Penipuan": ["phishing", "scam", "smishing", "penipuan"],
    "DDoS": ["ddos", "denial-of-service", "denial of service"],
    "Malware": ["malware", "trojan", "spyware", "botnet", "backdoor", "infostealer", "wiper"],
    "Celah/Zero-day": ["zero-day", "0-day", "vulnerabilit", "exploit", "cve-", "kerentanan", "celah"],
    "APT/Negara": ["apt", "espionage", "state-sponsored", "nation-state", "spionase"],
    "Defacement": ["deface", "website hacked", "situs diretas"],
}

NEGARA = {
    "Amerika Serikat": ["united states", "u.s.", "american"],
    "Indonesia": ["indonesia"],
    "Rusia": ["russia", "rusia"],
    "Tiongkok": ["china", "chinese", "tiongkok"],
    "Korea Utara": ["north korea", "korea utara"],
    "Iran": ["iran"],
    "Inggris": ["united kingdom", "u.k.", "british", "britain"],
    "Ukraina": ["ukrain"],
    "India": ["india", "indian"],
    "Jepang": ["japan", "jepang"],
    "Australia": ["australia"],
    "Jerman": ["germany", "german", "jerman"],
    "Prancis": ["france", "french", "prancis"],
    "Israel": ["israel"],
    "Brasil": ["brazil", "brasil"],
}

# Bobot tingkat keparahan
BOBOT = {
    "zero-day": 3, "actively exploited": 3, "critical": 3, "critical infrastructure": 3,
    "ransomware": 3, "millions": 2, "hospital": 2, "government": 2, "bank": 2,
    "breach": 2, "stolen": 2, "kebocoran": 2, "diretas": 2, "attack": 1, "serangan": 1,
}


def cocok(teks, kata):
    akhir = r"\b" if kata in ("apt", "iran", "india", "bank") else ""
    return re.search(r"\b" + re.escape(kata) + akhir, teks) is not None


def bersihkan(teks):
    teks = re.sub(r"<[^>]+>", " ", html.unescape(teks or ""))
    return re.sub(r"\s+", " ", teks).strip()


def url_google_news(bahasa, negara, ceid, kueri):
    param = {"q": kueri + " when:7d", "hl": bahasa, "gl": negara, "ceid": ceid}
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(param)


def ambil_feed(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        akar = ET.fromstring(resp.read())
    hasil = []
    for item in akar.iter("item"):
        sumber = item.find("source")
        link = (item.findtext("link") or "").strip()
        situs = sumber.get("url") if sumber is not None else link
        try:
            tanggal = parsedate_to_datetime(item.findtext("pubDate"))
            if tanggal.tzinfo is None:
                tanggal = tanggal.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            tanggal = datetime.min.replace(tzinfo=timezone.utc)
        hasil.append({
            "judul": bersihkan(item.findtext("title")),
            "ringkasan": bersihkan(item.findtext("description")),
            "link": link,
            "domain": urllib.parse.urlparse(situs or "").netloc,
            "tanggal": tanggal,
        })
    return hasil


def analisis(berita):
    teks = (berita["judul"] + " " + berita["ringkasan"]).lower()
    berita["kategori"] = [k for k, v in KATEGORI.items() if any(cocok(teks, x) for x in v)] or ["Lainnya"]
    berita["negara"] = [n for n, v in NEGARA.items() if any(cocok(teks, x) for x in v)]
    skor = sum(b for k, b in BOBOT.items() if cocok(teks, k))
    berita["skor"] = skor
    berita["level"] = "TINGGI" if skor >= 6 else "SEDANG" if skor >= 3 else "RENDAH"
    return berita


def kumpulkan(isu):
    daftar = FEED_SIBER + [url_google_news(*w) for w in WILAYAH]
    kelompok = []
    for i, url in enumerate(daftar, 1):
        print(f"[{i}/{len(daftar)}] mengambil {urllib.parse.urlparse(url).netloc} ...")
        try:
            items = ambil_feed(url)
        except Exception as e:
            print(f"    gagal: {e}")
            continue
        if isu:
            items = [b for b in items if isu in (b["judul"] + " " + b["ringkasan"]).lower()]
        kelompok.append(sorted(items, key=lambda b: b["tanggal"], reverse=True))

    # Ambil bergiliran dari tiap sumber agar semua wilayah terwakili
    semua, terlihat = [], set()
    for posisi in range(max(map(len, kelompok), default=0)):
        for items in kelompok:
            if posisi < len(items):
                kunci = items[posisi]["judul"].lower()
                if kunci not in terlihat:
                    terlihat.add(kunci)
                    semua.append(items[posisi])
    return semua


def cetak_statistik(judul, data):
    print(f"\n--- {judul} ---")
    for nama, n in data.most_common():
        print(f"{nama:<20} {n:>3}  {'#' * min(n, 40)}")


FILE_KATA = r"C:\Users\jayan\Downloads\cyberatt4ck_analyzer\kata_kunci.txt"
FILE_RIWAYAT = r"C:\Users\jayan\Downloads\cyberatt4ck_analyzer\att4ckWORD.txt"
JEDA_MENIT = 10


def muat_kata_kunci():
    # satu kata/frasa per baris, atau dipisah koma
    with open(FILE_KATA, encoding="utf-8-sig", errors="replace") as f:
        kata = {k.strip().lower() for k in re.split(r"[,\n]", f.read()) if k.strip()}
    if not kata:
        return None
    pola = []
    for k in sorted(kata, key=len, reverse=True):
        awal = r"(?<![a-z0-9])" if re.match(r"[a-z0-9]", k) else ""
        akhir = r"(?![a-z0-9])" if re.search(r"[a-z0-9]$", k) else ""
        pola.append(awal + re.escape(k) + akhir)
    print(f"{len(kata)} kata kunci dimuat dari {FILE_KATA}")
    return re.compile("|".join(pola))


def pantau(pola):
    os.system("")  # aktifkan warna ANSI di cmd Windows
    warna = {"TINGGI": "\033[91m", "SEDANG": "\033[93m", "RENDAH": "\033[92m"}
    try:
        with open(FILE_RIWAYAT, encoding="utf-8") as f:
            dilihat = set(f.read().splitlines())
    except FileNotFoundError:
        dilihat = set()

    while True:
        baru = []
        for b in kumpulkan(""):
            kunci = b["judul"].lower()
            temuan = pola.findall((b["judul"] + " " + b["ringkasan"]).lower())
            umur = datetime.now(timezone.utc) - b["tanggal"]
            if temuan and kunci not in dilihat and umur.days < 2:
                b["cocok"] = sorted(set(temuan))
                baru.append(analisis(b))
                dilihat.add(kunci)

        # skor tertinggi dicetak terakhir agar paling dekat dengan kursor
        for b in sorted(baru, key=lambda x: x["skor"]):
            print(f"\n{warna[b['level']]}[!] {b['level']} - {b['judul']}\033[0m")
            print(f"    kata kunci : {', '.join(b['cocok'][:8])}")
            print(f"    link       : {b['link']}")

        with open(FILE_RIWAYAT, "w", encoding="utf-8") as f:
            f.write("\n".join(dilihat))
        bunyi = "\a" if baru else ""
        print(f"{bunyi}\n[{datetime.now():%H:%M}] {len(baru)} berita baru. "
              f"Cek lagi {JEDA_MENIT} menit lagi (Ctrl+C untuk berhenti).")
        time.sleep(JEDA_MENIT * 60)


def main():
    print(BANNER)
    try:
        pola = muat_kata_kunci()
    except FileNotFoundError:
        pola = None
    if pola:
        try:
            pantau(pola)
        except KeyboardInterrupt:
            print("\nPemantauan dihentikan.")
        return
    print(f"{FILE_KATA} tidak ada atau kosong, masuk ke mode manual.\n")
    isu = input("kata kunci isu (kosongkan = semua)  : ").strip().lower()
    masukan = input("jumlah berita yang dianalisis [30]  : ").strip()
    jumlah = int(masukan) if masukan.isdigit() and int(masukan) > 0 else 30

    berita = [analisis(b) for b in kumpulkan(isu)[:jumlah]]
    if not berita:
        print("\nTidak ada berita yang ditemukan. Cek koneksi atau ganti kata kunci.")
        return
    berita.sort(key=lambda b: b["skor"], reverse=True)

    for i, b in enumerate(berita, 1):
        try:
            ip = socket.gethostbyname(b["domain"])
        except OSError:
            ip = "-"
        b["ip"] = ip
        print("\n" + "=" * 70)
        print(f"{i}. [{b['level']}] {b['judul']}")
        print(f"   kategori : {', '.join(b['kategori'])}")
        print(f"   negara   : {', '.join(b['negara']) or 'tidak terdeteksi'}")
        print(f"   domain   : {b['domain']} ({ip})")
        print(f"   link     : {b['link']}")

    cetak_statistik("JENIS SERANGAN", Counter(k for b in berita for k in b["kategori"]))
    cetak_statistik("NEGARA DISEBUT", Counter(n for b in berita for n in b["negara"]))
    cetak_statistik("TINGKAT KEPARAHAN", Counter(b["level"] for b in berita))

    nama_file = f"laporan_siber_{datetime.now():%Y%m%d_%H%M}.csv"
    kolom = ["tanggal", "level", "skor", "judul", "kategori", "negara", "domain", "ip", "link"]
    with open(nama_file, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
        w.writeheader()
        for b in berita:
            w.writerow({**b, "kategori": "; ".join(b["kategori"]), "negara": "; ".join(b["negara"])})
    print(f"\nLaporan disimpan: {nama_file}")

    if input("\nbuka 5 berita teratas di browser? (y/n) : ").strip().lower() == "y":
        for b in berita[:5]:
            webbrowser.open(b["link"])


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    main()
