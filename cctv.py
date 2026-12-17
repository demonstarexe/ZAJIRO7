# Halaman CCTV untuk web_siber.py. Hanya untuk kamera milik sendiri / yang berizin.
import json
import os

FILE_CCTV = "cctv.json"
CONTOH = [{"nama": "Webcam laptop", "lokasi": "Rumah", "lat": -6.2, "lng": 106.8,
           "tipe": "webcam", "url": ""}]


def jawab(path, kueri):
    if path == "/cctv":
        return "text/html", HALAMAN
    if path == "/kamera":
        if not os.path.exists(FILE_CCTV):
            with open(FILE_CCTV, "w", encoding="utf-8") as f:
                json.dump(CONTOH, f, indent=2)
        try:
            with open(FILE_CCTV, encoding="utf-8-sig") as f:
                return "application/json", json.dumps(json.load(f))
        except ValueError as e:
            print("cctv.json salah format:", e)
            return "application/json", "[]"
    return None


HALAMAN = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ZAJIRO7 - CCTV</title>
<script src="https://cdn.jsdelivr.net/npm/globe.gl@2.32.0/dist/globe.gl.min.js"></script>
<style>
*{box-sizing:border-box}body{margin:0;background:#050000;color:#ffe1e1;font:14px/1.45 Consolas,monospace;display:grid;grid-template-columns:1fr 460px;height:100vh}
#bumi{position:relative;overflow:hidden;min-width:0}header{position:absolute;z-index:2;left:16px;top:14px}h1{margin:0;color:#ff2236;font-weight:400;letter-spacing:.2em}a{color:#ff2236}
aside{background:#100304;border-left:1px solid #5a1218;overflow:auto;padding:12px}
button{font:inherit;color:#fff;background:#100304;border:1px solid #ff2236;padding:7px 10px;cursor:pointer}button:hover{background:#ff2236}
.titik{border-radius:12px;pointer-events:auto;white-space:nowrap}#daftar button{display:block;width:100%;text-align:left;margin:6px 0}
#layar img,#layar video,#layar iframe{width:100%;aspect-ratio:16/9;border:1px solid #ff2236;background:#000;object-fit:contain}
@media(max-width:800px){body{grid-template-columns:1fr;grid-template-rows:45vh 55vh}}
</style></head><body>
<main id="bumi"><header><h1>ZAJIRO7</h1><a href="/">Kembali ke berita siber</a></header><div id="globe"></div></main>
<aside><div id="layar"></div><h3 id="judul">Pencet lokasi di bumi</h3><div id="daftar"></div></aside>
<script>
const $=id=>document.getElementById(id);let aliran=null, urutan=0;
const g=Globe()($('globe')).globeImageUrl('https://cdn.jsdelivr.net/npm/three-globe@2.31.0/example/img/earth-night.jpg')
 .backgroundColor('#050000').atmosphereColor('#ff2236');
const ukur=()=>g.width($('bumi').clientWidth).height($('bumi').clientHeight);addEventListener('resize',ukur);ukur();
function matikan(){urutan++;if(aliran)aliran.getTracks().forEach(t=>t.stop());aliran=null;
 $('layar').querySelectorAll('img,iframe').forEach(e=>e.src='about:blank');$('layar').replaceChildren();}
async function tonton(k){
 matikan();const giliran=urutan;let el;
 if(k.tipe==='webcam'){
  el=document.createElement('video');el.autoplay=el.muted=el.playsInline=true;
  try{const s=await navigator.mediaDevices.getUserMedia({video:true});
   if(giliran!==urutan){s.getTracks().forEach(t=>t.stop());return;}
   el.srcObject=aliran=s;}catch(e){$('layar').textContent='Webcam tidak bisa dibuka: '+e.name;return;}
 }else if(/^https?:\/\//.test(k.url)){
  el=document.createElement(k.tipe==='mjpeg'?'img':'iframe');el.src=k.url;el.title=el.alt=k.nama;el.allow='autoplay; fullscreen';
  el.onerror=()=>$('layar').textContent='Kamera tidak bisa diakses.';
 }else{$('layar').textContent='URL harus diawali http:// atau https://';return;}
 const tutup=document.createElement('button');tutup.textContent='Tutup tayangan';tutup.onclick=matikan;
 $('layar').replaceChildren(el,tutup);
}
function buka(lokasi,list){
 matikan();$('judul').textContent=lokasi+': '+list.length+' kamera';
 $('daftar').replaceChildren(...list.map(k=>{const b=document.createElement('button');b.textContent=k.nama;b.onclick=()=>tonton(k);return b;}));
 g.pointOfView({lat:list[0].lat,lng:list[0].lng,altitude:1.5},900);
}
(async()=>{
 const kamera=await(await fetch('/kamera')).json(), grup={};
 for(const k of kamera)(grup[k.lokasi]??=[]).push(k);
 g.htmlElementsData(Object.entries(grup).map(([nama,list])=>({nama,list,lat:list[0].lat,lng:list[0].lng})))
  .htmlElement(d=>{const b=document.createElement('button');b.className='titik';b.textContent=d.nama+' ('+d.list.length+')';
   b.style.pointerEvents='auto';b.onpointerdown=e=>e.stopPropagation();b.onclick=()=>buka(d.nama,d.list);return b;});
 g.pointOfView({lat:-6,lng:107,altitude:2});
 if(!kamera.length)$('judul').textContent='Belum ada kamera. Cek isi cctv.json.';
})();
</script></body></html>"""
