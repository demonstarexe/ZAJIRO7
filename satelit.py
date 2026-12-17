# Halaman pelacak satelit untuk web_siber.py
import os
import re
import time
import urllib.request

LOKASI = ("Depok", -6.40, 106.82)   # nama, lintang, bujur
GRUP = {"stations", "weather", "amateur"}
_cache = {}


def _unduh(url, umur, berkas=None):
    """Ambil url, simpan sementara agar sumber tidak diminta terlalu sering."""
    if url in _cache and time.time() - _cache[url][0] < umur:
        return _cache[url][1]
    if berkas and os.path.exists(berkas) and time.time() - os.path.getmtime(berkas) < umur:
        with open(berkas, encoding="utf-8") as f:
            return f.read()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            isi = r.read().decode("utf-8")
    except Exception:
        if berkas and os.path.exists(berkas):   # pakai data lama
            with open(berkas, encoding="utf-8") as f:
                return f.read()
        raise
    _cache[url] = (time.time(), isi)
    if berkas:
        with open(berkas, "w", encoding="utf-8") as f:
            f.write(isi)
    return isi


def jawab(path, kueri):
    """Kembalikan (tipe, isi) untuk rute satelit, atau None."""
    nilai = kueri.partition("=")[2]
    try:
        if path == "/satelit":
            nama, lat, lng = LOKASI
            return "text/html", HALAMAN.replace("__NAMA__", nama).replace("__LAT__", str(lat)).replace("__LNG__", str(lng))
        if path == "/tle" and nilai in GRUP:
            url = f"https://celestrak.org/NORAD/elements/gp.php?GROUP={nilai}&FORMAT=tle"
            return "text/plain", _unduh(url, 3 * 3600, f"tle_{nilai}.txt")
        if path == "/freq" and re.fullmatch(r"\d{1,9}", nilai):
            url = f"https://db.satnogs.org/api/transmitters/?satellite__norad_cat_id={nilai}&format=json"
            return "application/json", _unduh(url, 24 * 3600)
    except Exception as e:
        print("satelit gagal:", e)
        return "text/plain", ""
    return None


HALAMAN = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ZAJIRO7 - Satelit</title>
<script src="https://cdn.jsdelivr.net/npm/globe.gl@2.32.0/dist/globe.gl.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/satellite.js@5.0.0/dist/satellite.min.js"></script>
<style>
*{box-sizing:border-box}body{margin:0;background:#050000;color:#ffe1e1;font:14px/1.45 Consolas,monospace;display:grid;grid-template-columns:1fr 360px;height:100vh}
#bumi{position:relative;overflow:hidden;min-width:0}header{position:absolute;z-index:2;left:16px;top:14px}h1{margin:0;color:#ff2236;font-weight:400;letter-spacing:.2em}a{color:#ff2236}
aside{background:#100304;display:flex;flex-direction:column;min-height:0;border-left:1px solid #5a1218}
select,input,.item{font:inherit;color:#ffe1e1;background:#050000;border:1px solid #5a1218;padding:7px}.alat{display:grid;gap:8px;padding:12px}
#info{padding:0 12px 10px;border-bottom:1px solid #ff2236;max-height:45%;overflow:auto;white-space:pre-line}#daftar{overflow:auto;flex:1}
.item{display:block;width:100%;text-align:left;cursor:pointer}.item:hover{background:#2a070b}
@media(max-width:800px){body{grid-template-columns:1fr;grid-template-rows:50vh 50vh}}
</style></head><body>
<main id="bumi"><header><h1>ZAJIRO7</h1><a href="/">Kembali ke berita siber</a><p id="status">Memuat data orbit...</p></header><div id="globe"></div></main>
<aside><div class="alat"><select id="grup" aria-label="Kelompok"><option value="stations">Stasiun luar angkasa</option><option value="weather">Satelit cuaca</option><option value="amateur">Satelit radio amatir</option></select>
<input id="cari" placeholder="Cari nama satelit" aria-label="Cari"></div><div id="info">Pilih satelit dari daftar atau titik di bumi.</div><div id="daftar"></div></aside>
<script>
const $=id=>document.getElementById(id), S=satellite, R=6371;
const saya={latitude:S.degreesToRadians(__LAT__),longitude:S.degreesToRadians(__LNG__),height:0.05};
let sat=[], pilih=null;
const g=Globe()($('globe')).globeImageUrl('https://cdn.jsdelivr.net/npm/three-globe@2.31.0/example/img/earth-night.jpg')
 .backgroundColor('#050000').atmosphereColor('#ff2236')
 .pointLat('lat').pointLng('lng').pointAltitude('alt').pointRadius(.6).pointColor(d=>d===pilih?'#ffffff':'#ff2236').pointLabel('label')
 .onPointClick(d=>buka(d)).pathColor(()=>'#ffffff').pathPoints('p').pathPointAlt(x=>x[2]);
const ukur=()=>g.width($('bumi').clientWidth).height($('bumi').clientHeight);addEventListener('resize',ukur);ukur();
function posisi(s,t){
 const pv=S.propagate(s.rec,t);if(!pv||!pv.position)return null;
 const geo=S.eciToGeodetic(pv.position,S.gstime(t)), v=pv.velocity;
 return {lat:S.degreesLat(geo.latitude),lng:S.degreesLong(geo.longitude),km:geo.height,laju:Math.hypot(v.x,v.y,v.z),eci:pv.position};
}
function elevasi(s,t){const p=posisi(s,t);if(!p)return -90;
 return S.radiansToDegrees(S.ecfToLookAngles(saya,S.eciToEcf(p.eci,S.gstime(t))).elevation);}
function lintasan(s){
 for(let i=0;i<2880;i++){const t=new Date(Date.now()+i*30000);
  if(elevasi(s,t)>10)return t.toLocaleString('id-ID');}
 return 'tidak ada dalam 24 jam';
}
function gerak(){
 const t=new Date();
 for(const s of sat){const p=posisi(s,t);if(p){Object.assign(s,p);s.alt=p.km/R;s.label=s.nama.replace(/[<>&]/g,'');}}
 g.pointsData(sat.filter(s=>s.lat!==undefined).slice());
 if(pilih)$('rinci').textContent=`Ketinggian ${pilih.km.toFixed(0)} km\nKecepatan ${pilih.laju.toFixed(2)} km/detik\nPosisi ${pilih.lat.toFixed(2)}, ${pilih.lng.toFixed(2)}`;
}
async function buka(s){
 pilih=s;
 const judul=document.createElement('h3'), rinci=document.createElement('div'), lewat=document.createElement('div'), frek=document.createElement('div');
 judul.textContent=s.nama+' (NORAD '+s.id+')';rinci.id='rinci';
 lewat.textContent='Lewat di atas __NAMA__ berikutnya: '+lintasan(s);frek.textContent='Memuat frekuensi...';
 $('info').replaceChildren(judul,rinci,lewat,frek);
 const menit=2*Math.PI/s.rec.no, p=[];
 for(let i=0;i<=120;i++){const q=posisi(s,new Date(Date.now()+i*menit*500));if(q)p.push([q.lat,q.lng,q.km/R]);}
 g.pathsData([{p}]);gerak();g.pointOfView({lat:s.lat,lng:s.lng,altitude:2.2},900);
 try{const d=await(await fetch('/freq?id='+s.id)).json();
  const f=d.filter(x=>x.alive&&x.downlink_low).map(x=>(x.downlink_low/1e6).toFixed(3)+' MHz, '+x.description);
  frek.textContent='Frekuensi downlink publik (SatNOGS):\n'+(f.join('\n')||'belum ada data');
 }catch(e){frek.textContent='Frekuensi tidak bisa diambil.';}
}
function daftar(){
 const q=$('cari').value.toLowerCase();
 $('daftar').replaceChildren(...sat.filter(s=>s.nama.toLowerCase().includes(q)).map(s=>{
  const b=document.createElement('button');b.className='item';b.textContent=s.nama;b.onclick=()=>buka(s);return b;}));
}
async function muat(){
 const grup=$('grup').value;pilih=null;g.pathsData([]);
 const baris=(await(await fetch('/tle?grup='+grup)).text()).split('\n').map(x=>x.trimEnd()).filter(Boolean);
 if(grup!==$('grup').value)return;
 sat=[];for(let i=0;i+2<baris.length;i+=3)sat.push({nama:baris[i].trim(),id:Number(baris[i+1].slice(2,7)),rec:S.twoline2satrec(baris[i+1],baris[i+2])});
 $('status').textContent=sat.length?sat.length+' satelit, posisi dihitung dari data CelesTrak':'Data orbit gagal diambil. Cek internet lalu muat ulang.';
 daftar();gerak();
}
$('grup').onchange=muat;$('cari').oninput=daftar;setInterval(gerak,2000);g.pointOfView({lat:-2,lng:115,altitude:2.5});muat();
</script></body></html>"""