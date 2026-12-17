# Peta berita siber. Jalankan: py web_siber.py  (satu folder dengan analis_siber.py)
import json
import os
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import analis_siber as a
import satelit
import cctv
import radio

PORT = 8777
LEVEL_TELEGRAM = {"TINGGI"}          # tambahkan "SEDANG" kalau mau lebih banyak
FILE_TELEGRAM = "telegram.txt"       # baris 1: token bot, baris 2: chat id
FILE_TERKIRIM = "terkirim.txt"

# nama: (lat, lng, kata penanda di berita, akhiran domain)
DUNIA = {
    "Indonesia": (-2.5, 118, ["indonesia", "jakarta"], ".id"),
    "Amerika Serikat": (39, -98, [], ".us"),
    "Inggris": (54, -2, [], ".uk"),
    "India": (22, 79, [], ".in"),
    "Australia": (-25, 134, [], ".au"),
    "Prancis": (46, 2, [], ".fr"),
    "Jerman": (51, 10, [], ".de"),
    "Meksiko": (23, -102, ["mexico", "méxico"], ".mx"),
    "Brasil": (-10, -52, [], ".br"),
    "Jepang": (36, 138, ["日本"], ".jp"),
    "Mesir": (27, 30, ["egypt", "mesir", "مصر"], ".eg"),
    "Rusia": (61, 90, [], ".ru"),
    "Tiongkok": (35, 104, ["中国"], ".cn"),
    "Korea Utara": (40, 127, [], ".kp"),
    "Korea Selatan": (36, 128, ["south korea", "korea selatan"], ".kr"),
    "Iran": (32, 53, [], ".ir"),
    "Ukraina": (49, 32, [], ".ua"),
    "Israel": (31.5, 35, [], ".il"),
    "Singapura": (1.3, 103.8, ["singapore", "singapura"], ".sg"),
    "Malaysia": (4, 109, ["malaysia"], ".my"),
    "Kanada": (56, -106, ["canada", "canadian", "kanada"], ".ca"),
    "Belanda": (52, 5, ["netherlands", "dutch", "belanda"], ".nl"),
}
for nama, (_, _, kata, _) in DUNIA.items():
    a.NEGARA.setdefault(nama, []).extend(kata)

KODE = {"US": "Amerika Serikat", "GB": "Inggris", "IN": "India", "AU": "Australia",
        "ID": "Indonesia", "FR": "Prancis", "DE": "Jerman", "MX": "Meksiko",
        "BR": "Brasil", "JP": "Jepang", "EG": "Mesir"}

MEDIA_ID = ["detik.com", "kompas.com", "cnnindonesia.com", "antaranews.com",
            "tempo.co", "liputan6.com"]


def daftar_sumber():
    """(url, negara penerbit cadangan)"""
    sumber = [(u, "India" if "HackersNews" in u else "Amerika Serikat") for u in a.FEED_SIBER]
    sumber += [(a.url_google_news(*w), KODE[w[1]]) for w in a.WILAYAH]
    for situs in MEDIA_ID:
        kueri = f"site:{situs} (siber OR peretasan OR diretas OR ransomware OR \"kebocoran data\")"
        sumber.append((a.url_google_news("id", "ID", "ID:id", kueri), "Indonesia"))
    sumber.append(("https://inet.detik.com/rss", "Indonesia"))
    return sumber


def negara_penerbit(domain, cadangan):
    if any(domain.endswith(m) for m in MEDIA_ID):
        return "Indonesia"
    for nama, data in DUNIA.items():
        if domain.endswith(data[3]):
            return nama
    return cadangan


def kirim_telegram(berita):
    try:
        with open(FILE_TELEGRAM, encoding="utf-8-sig") as f:
            isian = f.read().split()
        token = isian[0]
    except (FileNotFoundError, IndexError):
        return
    if len(isian) > 1:
        chat = isian[1]
    else:  # cari chat id dari pesan yang dikirim ke bot, lalu simpan
        try:
            with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20) as r:
                chat = str([u["message"]["chat"]["id"] for u in json.load(r)["result"]
                            if u.get("message", {}).get("chat", {}).get("type") == "private"][-1])
        except Exception as e:
            print("Chat ID belum ketemu, tekan Start dan kirim 'halo' ke bot:", getattr(e, "code", type(e).__name__))
            return
        with open(FILE_TELEGRAM, "w", encoding="utf-8") as f:
            f.write(token + "\n" + chat + "\n")
    try:
        with open(FILE_TERKIRIM, encoding="utf-8") as f:
            terkirim, pertama = set(f.read().splitlines()), False
    except FileNotFoundError:
        terkirim, pertama = set(), True
    baru = [b for b in berita if b["level"] in LEVEL_TELEGRAM and b["judul"] not in terkirim]
    # saat pertama kali, kirim 5 terbaru saja dan tandai sisanya agar tidak banjir
    antre = baru[:5] if pertama else baru[:10]
    if pertama:
        terkirim.update(b["judul"] for b in baru[5:])
    for b in antre:
        pesan = (f"[{b['level']}] {b['judul']}\n{', '.join(b['jenis'])} | {b['media']}\n"
                 f"Membahas: {', '.join(b['bahas']) or '-'}\n{b['link']}")
        isi = urllib.parse.urlencode({"chat_id": chat, "text": pesan}).encode()
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", isi, timeout=20)
        except Exception as e:
            # jangan cetak URL karena berisi token
            print("Telegram gagal:", getattr(e, "code", type(e).__name__))
            break
        terkirim.add(b["judul"])
        time.sleep(1)
    with open(FILE_TERKIRIM, "w", encoding="utf-8") as f:
        f.write("\n".join(terkirim))


DATA = {"berita": [], "waktu": "", "gagal": 0}


def perbarui():
    try:
        pola = a.muat_kata_kunci()
    except FileNotFoundError:
        pola = None
    while True:
        hasil, terlihat, gagal = [], set(), 0
        for url, cadangan in daftar_sumber():
            try:
                items = a.ambil_feed(url)
            except Exception as e:
                print("gagal:", url[:60], e)
                gagal += 1
                continue
            items.sort(key=lambda b: b["tanggal"], reverse=True)
            ambil = 0
            for b in items:
                kunci = b["judul"].lower()
                if kunci in terlihat or (datetime.now(timezone.utc) - b["tanggal"]).days >= 7:
                    continue
                a.analisis(b)
                teks = (b["judul"] + " " + b["ringkasan"]).lower()
                relevan = pola.search(teks) if pola else b["kategori"] != ["Lainnya"]
                if not relevan:
                    continue
                terlihat.add(kunci)
                hasil.append({
                    "judul": b["judul"], "link": b["link"], "media": b["domain"],
                    "level": b["level"], "jenis": b["kategori"],
                    "asal": negara_penerbit(b["domain"], cadangan),
                    "bahas": [n for n in b["negara"] if n in DUNIA],
                    "waktu": b["tanggal"].isoformat(),
                })
                ambil += 1
                if ambil == 15:  # batas per sumber
                    break
        hasil.sort(key=lambda b: b["waktu"], reverse=True)
        if hasil:
            DATA["berita"] = hasil
        DATA.update(waktu=datetime.now().strftime("%H:%M"), gagal=gagal)
        print(f"[{DATA['waktu']}] {len(hasil)} berita")
        kirim_telegram(hasil)
        time.sleep(a.JEDA_MENIT * 60)


HALAMAN = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ZAJIRO7 - Peta Siber</title>
<script src="https://cdn.jsdelivr.net/npm/globe.gl@2.32.0/dist/globe.gl.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap" rel="stylesheet">
<style>
:root{--latar:#050000;--panel:#100304;--teks:#ffe1e1;--redup:#b76a6e;--garis:#5a1218;--hijau:#ff2236;--asal:#ff2236;--bahas:#ffffff}
*{box-sizing:border-box}body{margin:0;background:var(--latar);color:var(--teks);font:14px/1.45 "Share Tech Mono",Consolas,monospace;display:grid;grid-template-columns:1fr 400px;height:100vh}
body::after{content:"";position:fixed;inset:0;pointer-events:none;z-index:9;background:repeating-linear-gradient(transparent 0 3px,#0004 3px 4px)}
#bumi{position:relative;overflow:hidden;min-width:0}header{position:absolute;z-index:2;left:16px;top:14px;pointer-events:none;border-left:3px solid var(--hijau);padding-left:12px}
h1{margin:0;font-size:24px;font-weight:400;letter-spacing:.25em;color:var(--hijau);text-shadow:0 0 10px var(--hijau)}header p{margin:2px 0;color:var(--redup)}
aside{background:var(--panel);border-left:1px solid var(--garis);display:flex;flex-direction:column;min-height:0}
.alat{padding:12px;display:grid;gap:8px;border-bottom:1px solid var(--hijau)}input,select,button{font:inherit;color:var(--hijau);background:var(--latar);border:1px solid var(--garis);padding:7px}
:focus-visible{outline:2px solid var(--hijau)}#daftar{overflow:auto;flex:1;scrollbar-color:var(--garis) transparent}
article{padding:11px 14px;border-bottom:1px solid var(--garis);cursor:pointer}article:hover,article:focus{background:#2a070b}
article a{color:var(--teks);text-decoration:none}article a:hover{text-decoration:underline}
small{display:block;color:var(--redup);margin-top:4px}.TINGGI{color:#ff4d5e}.SEDANG{color:var(--asal)}.RENDAH{color:var(--redup)}.TINGGI{font-weight:700}
#popup{position:absolute;z-index:3;left:16px;bottom:16px;width:min(380px,calc(100% - 32px));max-height:55%;overflow:auto;background:#100304f2;border:1px solid var(--hijau)}
#popup[hidden]{display:none}#popup h2{margin:0;padding:10px 14px;font-size:16px;font-weight:400;display:flex;justify-content:space-between;gap:8px;align-items:center;position:sticky;top:0;background:#100304;border-bottom:1px solid var(--garis)}
@media(max-width:800px){body{grid-template-columns:1fr;grid-template-rows:55vh 45vh}}
.titik{cursor:pointer;font-size:12px;padding:3px 7px;border:2px solid;border-radius:12px;background:#100304e6;color:#fff;white-space:nowrap}.titik:hover{background:var(--hijau)}
#stat{position:absolute;z-index:4;top:12px;right:12px;bottom:12px;width:min(400px,calc(100% - 24px));overflow:auto;padding:4px 14px 14px;background:#100304f5;border:1px solid var(--hijau)}
#stat[hidden]{display:none}#stat h2{font-size:15px;font-weight:400;color:var(--hijau);margin:14px 0 6px}
.baris{display:grid;grid-template-columns:130px 1fr 34px;gap:8px;align-items:center;margin:3px 0}.baris i{display:block;height:10px;background:var(--hijau)}
#pemutar{position:absolute;z-index:5;right:12px;top:12px;width:300px;padding:8px;background:#100304;border:1px solid var(--hijau)}
#pemutar[hidden]{display:none}#pemutar audio{width:100%}#tblRadio{margin:8px 14px}#daftarRadio button{display:block;width:calc(100% - 28px);margin:3px 14px;text-align:left}
</style></head><body>
<main id="bumi"><header><h1>ZAJIRO7</h1><p>Pemantauan sumber terbuka</p><p id="jam"></p><p id="status">Mengambil berita, tunggu sebentar...</p>
<p><b style="color:var(--asal)">&#9679; negara penerbit</b> &nbsp; <b style="color:var(--bahas)">&#9679; negara dibahas</b></p></header><div id="globe"></div><section id="stat" hidden></section><div id="pemutar" hidden><span id="namaRadio"></span><audio id="audio" controls></audio></div><section id="popup" hidden><h2><span id="judulPopup"></span><button id="tutup">Tutup</button></h2><button id="tblRadio">Dengarkan radio negara ini</button><div id="daftarRadio"></div><div id="isiPopup"></div></section></main>
<aside><div class="alat"><input id="cari" placeholder="Cari judul atau media" aria-label="Cari">
<select id="negara" aria-label="Negara"><option value="">Semua negara</option></select>
<button onclick="location.href='/satelit'">Pelacak satelit</button><button onclick="location.href='/cctv'">CCTV</button><button id="tblStat">Statistik dan grafik</button><button id="notif">Aktifkan notifikasi</button></div><div id="daftar"></div></aside>
<script>
const K=__KOORDINAT__, $=id=>document.getElementById(id), kotak=$('bumi');
let semua=[], lama=null;
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const g=Globe()($('globe'))
 .globeImageUrl('https://cdn.jsdelivr.net/npm/three-globe@2.31.0/example/img/earth-night.jpg')
 .backgroundColor('#050000').atmosphereColor('#ff2236').showGraticules(true)
 .ringColor(()=>t=>`rgba(255,34,54,${1-t})`).ringMaxRadius(5).ringPropagationSpeed(2).ringRepeatPeriod(1200)
 .htmlElement(d=>{const t=document.createElement('button');t.className='titik';
   t.textContent=d.nama+' ('+semua.filter(b=>b.asal===d.nama||b.bahas.includes(d.nama)).length+')';t.title=d.h.terbit+' diterbitkan, '+d.h.bahas+' dibahas';
   t.style.borderColor=d.h.terbit>=d.h.bahas?'#ff2236':'#ffffff';t.style.pointerEvents='auto';
   t.onpointerdown=e=>e.stopPropagation();t.onclick=()=>buka(d.nama);return t;})
 .arcColor(()=>['#ff2236','#ffffff']).arcStroke(.4).arcDashLength(.5).arcDashGap(.2)
 .arcDashAnimateTime(matchMedia('(prefers-reduced-motion:reduce)').matches?0:2500)
;
const ukuran=()=>g.width(kotak.clientWidth).height(kotak.clientHeight);
addEventListener('resize',ukuran);ukuran();
for(const n of Object.keys(K).sort())$('negara').add(new Option(n,n));

let dipilih=null;
function buka(n,diam){
 if(n!==dipilih)$('daftarRadio').replaceChildren();
 dipilih=n;
 const list=semua.filter(b=>b.asal===n||b.bahas.includes(n));
 $('judulPopup').textContent=n+': '+list.length+' berita';
 $('isiPopup').replaceChildren(...list.map(b=>{
  const el=document.createElement('article');
  el.innerHTML=`<a target="_blank" rel="noopener">${esc(b.judul)}</a><small><b class="${b.level}">${b.level}</b>, ${esc(b.media)}, ${b.asal===n?'diterbitkan di sini':'membahas negara ini'}</small>`;
  if(/^https?:/.test(b.link))el.querySelector('a').href=b.link;
  return el;}));
 $('popup').hidden=false;
 if(!diam)g.pointOfView({lat:K[n][0],lng:K[n][1],altitude:1.8},900);
}
$('tutup').onclick=()=>{$('popup').hidden=true;dipilih=null};
function grafik(judul,isi){
 const max=Math.max(1,...isi.map(x=>x[1]));
 return '<h2>'+judul+'</h2>'+(isi.map(([n,v])=>`<div class="baris"><span>${esc(n)}</span><span><i style="width:${v/max*100}%"></i></span><span>${v}</span></div>`).join('')||'<p>Belum ada data.</p>');
}
function statistik(list){
 const hitung=f=>{const h={};list.flatMap(f).forEach(k=>h[k]=(h[k]||0)+1);return Object.entries(h)};
 const top=f=>hitung(f).sort((x,y)=>y[1]-x[1]).slice(0,8);
 $('stat').innerHTML=grafik('Tingkat keparahan',top(b=>[b.level]))+grafik('Jenis serangan',top(b=>b.jenis))
  +grafik('Negara paling sering dibahas',top(b=>b.bahas))+grafik('Negara penerbit',top(b=>[b.asal]))
  +grafik('Berita per hari (UTC)',hitung(b=>[b.waktu.slice(0,10)]).sort());
}
$('tblStat').onclick=()=>$('stat').hidden=!$('stat').hidden;
$('tblRadio').onclick=async()=>{
 const n=dipilih, kotakRadio=$('daftarRadio');kotakRadio.textContent='Memuat radio...';
 let list=null;try{list=await(await fetch('/radio?negara='+encodeURIComponent(n))).json();}catch(e){}
 if(n!==dipilih)return;
 if(!list||!list.length){kotakRadio.textContent=list?'Belum ada radio untuk negara ini.':'Daftar radio gagal diambil.';return;}
 kotakRadio.replaceChildren(...list.map(r=>{const b=document.createElement('button');b.textContent=r.nama;
  b.onclick=()=>{$('pemutar').hidden=false;$('namaRadio').textContent=n+': '+r.nama;const a=$('audio');a.src=r.url;
   a.play().catch(()=>{if(a.src===new URL(r.url).href)$('namaRadio').textContent='Tidak bisa diputar, coba stasiun lain.'});};
  return b;}));
};
function tampil(){
 const q=$('cari').value.toLowerCase(), n=$('negara').value;
 const list=semua.filter(b=>(!q||(b.judul+b.media).toLowerCase().includes(q))&&(!n||b.asal===n||b.bahas.includes(n)));
 statistik(list);
 const hit={}, busur={};
 for(const b of list){
  (hit[b.asal]??={terbit:0,bahas:0}).terbit++;
  for(const t of b.bahas){
   (hit[t]??={terbit:0,bahas:0}).bahas++;
   if(t!==b.asal){const k=b.asal+t;busur[k]={startLat:K[b.asal][0],startLng:K[b.asal][1],endLat:K[t][0],endLng:K[t][1]};}
  }
 }
 g.htmlElementsData(Object.entries(hit).map(([nama,h])=>({nama,h,lat:K[nama][0],lng:K[nama][1]})))
  .arcsData(Object.values(busur))
  .ringsData(matchMedia('(prefers-reduced-motion:reduce)').matches?[]:Object.keys(hit).map(n=>({lat:K[n][0],lng:K[n][1]})));
 $('daftar').replaceChildren(...list.slice(0,200).map(b=>{
  const el=document.createElement('article');el.tabIndex=0;
  el.innerHTML=`<a target="_blank" rel="noopener">${esc(b.judul)}</a>
  <small><b class="${b.level}">${b.level}</b>, ${esc(b.jenis.join(', '))}</small>
  <small>${esc(b.media)} (${esc(b.asal)}) membahas ${esc(b.bahas.join(', ')||'tidak terdeteksi')}</small>
  <small>${new Date(b.waktu).toLocaleString('id-ID')}</small>`;
  if(/^https?:/.test(b.link))el.querySelector('a').href=b.link;
  el.onclick=()=>g.pointOfView({lat:K[b.asal][0],lng:K[b.asal][1],altitude:2},900);
  return el;}));
 if(!list.length)$('daftar').innerHTML='<article>Belum ada berita yang cocok.</article>';
}
async function muat(){
 try{
  const d=await (await fetch('/data')).json();
  if(!d.waktu)return setTimeout(muat,5000);
  const baru=lama?d.berita.filter(b=>!lama.has(b.judul)):[];
  lama=new Set(d.berita.map(b=>b.judul));semua=d.berita;tampil();if(dipilih){const p=$('popup').scrollTop;buka(dipilih,true);$('popup').scrollTop=p}
  $('status').textContent=`${semua.length} berita, diperbarui ${d.waktu}, ${d.gagal} sumber gagal`;
  if(window.Notification&&Notification.permission==='granted')
   baru.slice(0,3).forEach(b=>new Notification(b.level+': berita baru',{body:b.judul}));
 }catch(e){$('status').textContent='Server tidak terhubung. Jalankan lagi web_siber.py.';}
 setTimeout(muat,60000);
}
$('cari').oninput=tampil;$('negara').onchange=()=>{tampil();const n=$('negara').value;if(n)buka(n);else $('tutup').onclick()};
$('notif').onclick=()=>window.Notification&&Notification.requestPermission().then(p=>$('notif').textContent=p==='granted'?'Notifikasi aktif':'Notifikasi ditolak browser');
setInterval(()=>$('jam').textContent=new Date().toISOString().slice(0,19).replace('T',' ')+' UTC',1000);
g.pointOfView({lat:-2,lng:115,altitude:2.2});muat();
</script></body></html>"""


class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        rute = satelit.jawab(url.path, url.query) or cctv.jawab(url.path, url.query) or radio.jawab(url.path, url.query)
        if rute:
            tipe, isi = rute
        elif url.path == "/data":
            tipe, isi = "application/json", json.dumps(DATA)
        else:
            koordinat = {n: v[:2] for n, v in DUNIA.items()}
            tipe, isi = "text/html", HALAMAN.replace("__KOORDINAT__", json.dumps(koordinat))
        self.send_response(200)
        self.send_header("Content-Type", tipe + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(isi.encode())

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Server)
    threading.Thread(target=perbarui, daemon=True).start()
    alamat = f"http://127.0.0.1:{PORT}"
    print("Buka", alamat, "(Ctrl+C untuk berhenti)")
    webbrowser.open(alamat)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSelesai.")
