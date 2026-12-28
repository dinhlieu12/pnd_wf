import os, sys, platform, subprocess, shutil, tempfile, time, ctypes, re
import psutil, webview

WIN = sys.platform == "win32"
HIGH = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

def run(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=20,
                           creationflags=0x08000000 if WIN else 0)
        return r.returncode == 0, (r.stdout or r.stderr).strip()
    except Exception as e:
        return False, str(e)

def ps(q):
    return run("powershell", "-NoProfile", "-Command", q)[1] if WIN else ""

def nvidia():
    keys = ["name", "memory.total", "temperature.gpu", "utilization.gpu",
            "power.limit", "power.min_limit", "power.max_limit", "power.default_limit"]
    ok, out = run("nvidia-smi", "--query-gpu=" + ",".join(keys), "--format=csv,noheader,nounits")
    return dict(zip(keys, [x.strip() for x in out.splitlines()[0].split(",")])) if ok and out else None

HTML = r"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Bungee&family=Be+Vietnam+Pro:wght@400;700&display=swap" rel="stylesheet">
<style>
body{margin:0}
.t{font-family:Bungee,Impact,sans-serif;font-weight:400;margin:0}
.p{background:linear-gradient(160deg,rgba(62,10,6,.92),rgba(12,2,2,.94));clip-path:polygon(22px 0,100% 0,100% calc(100% - 22px),calc(100% - 22px) 100%,0 100%,0 22px);border-top:3px solid #ff5a14;border-bottom:3px solid #8c1407;padding:18px}
button{font-family:Bungee,Impact,sans-serif;font-size:15px;min-height:48px;cursor:pointer;color:#ffe9c9;border:0;background:linear-gradient(#a3200b,#450703);clip-path:polygon(14px 0,100% 0,calc(100% - 14px) 100%,0 100%);transition:transform .08s,filter .15s}
button:hover{filter:brightness(1.4)}
button:active{transform:scale(.93);filter:brightness(2) saturate(1.4)}
input{width:100%;accent-color:#ff7a18}
.f{animation:f 1.3s ease-in-out infinite alternate;transform-origin:bottom;transform-box:fill-box}
.r{animation:r 14s linear infinite;transform-origin:center;transform-box:fill-box}
@keyframes f{to{transform:scaleY(1.22) skewX(5deg)}}
@keyframes r{to{transform:rotate(360deg)}}
.bot{position:absolute;left:0;top:0;width:210px;display:flex;flex-direction:column;align-items:center;gap:6px;pointer-events:none;z-index:8;translate:20px 830px;animation:w 40s linear infinite}
@keyframes w{0%,100%{translate:20px 830px}30%{translate:1055px 830px}50%{translate:1060px 420px}65%{translate:1040px 70px}80%{translate:520px 70px}90%{translate:10px 420px}}
.b{animation:b .5s ease-in-out infinite alternate}
@keyframes b{to{transform:translateY(-6px) rotate(4deg)}}
.c:hover{translate:0 -8px}
.z{position:absolute;left:0;top:0;pointer-events:none;z-index:9;opacity:0;animation:z .7s ease-out}
.k{animation:k .35s linear}.k2{animation:k2 .35s linear}@keyframes k2{50%{translate:2px -1px}}
.e{position:absolute;bottom:0;width:6px;height:6px;border-radius:50%;background:#ffb01f;box-shadow:0 0 12px #ff4a0a;opacity:0;animation:e 4s linear infinite}
@keyframes z{0%,35%{opacity:1}20%{opacity:.35}100%{opacity:0}}
@keyframes k{50%{translate:-2px 1px}}
@keyframes e{10%{opacity:1}100%{transform:translate(40px,-700px);opacity:0}}
@media (prefers-reduced-motion:reduce){.z,.e{display:none}.k,.k2,.f,.r,.b,.bot{animation:none}button{transition:none}}
</style><style>html,body{height:100%;overflow:hidden;background:#050000}body{margin:0;color:#ffe9c9;font-family:'Be Vietnam Pro',Arial,sans-serif}#host{width:1280px;margin:0 auto}</style></head><body><div id="host"></div><template id="t">
<div class="{{shake}}" style="position:relative;overflow:hidden;width:1280px;height:1000px;background:radial-gradient(ellipse at 50% 55%,#6b1205,#1a0302 55%,#050000);color:#ffe9c9;font-family:'Be Vietnam Pro',Arial,sans-serif">
<svg aria-hidden="true" width="1280" height="230" viewBox="0 0 1280 230" style="position:absolute;left:0;bottom:0">
<path class="f" fill="#8c1407" d="M0 230V120Q60 150 70 40Q110 140 170 110Q190 60 230 20Q225 120 300 130Q360 120 370 50Q420 150 500 120Q540 90 540 30Q600 130 680 120Q730 100 750 20Q770 130 860 130Q920 100 920 40Q970 140 1060 110Q1100 80 1100 10Q1140 130 1210 120Q1260 100 1280 50V230Z"/>
<path class="f" style="animation-delay:-.6s" fill="#ff4a0a" d="M0 230V170Q50 180 90 100Q100 190 200 170Q250 150 260 90Q310 200 420 170Q470 150 480 100Q520 200 640 180Q700 160 720 90Q740 190 850 175Q910 160 940 100Q970 200 1080 170Q1140 150 1150 90Q1190 190 1280 140V230Z"/>
<path class="f" style="animation-delay:-.3s" fill="#ffb01f" d="M0 230V205Q80 210 130 160Q160 220 300 205Q350 195 380 150Q420 225 560 210Q620 200 640 160Q680 225 800 210Q860 200 880 155Q920 225 1040 210Q1100 200 1120 160Q1170 220 1280 200V230Z"/></svg>
<sc-if value="{{za}}"><svg class="z" aria-hidden="true" width="1280" height="820" viewBox="0 0 1280 820"><g fill="none" style="filter:drop-shadow(0 0 5px #7cc8ff)">
<path stroke="#fff" stroke-width="2.5" d="M510 210L540 245L525 255L560 290M770 215L738 248L755 260L720 292M505 450L540 430L535 415L565 400M775 455L742 432L750 418L715 402"/>
<path stroke="#bfe4ff" stroke-width="1.5" d="M540 245L570 250L578 270M738 248L712 250L702 272M540 430L548 455M742 432L732 458"/></g></svg></sc-if><sc-if value="{{zb}}"><svg class="z" aria-hidden="true" width="1280" height="820" viewBox="0 0 1280 820"><g fill="none" style="filter:drop-shadow(0 0 5px #7cc8ff)">
<path stroke="#fff" stroke-width="2.5" d="M510 210L540 245L525 255L560 290M770 215L738 248L755 260L720 292M505 450L540 430L535 415L565 400M775 455L742 432L750 418L715 402"/>
<path stroke="#bfe4ff" stroke-width="1.5" d="M540 245L570 250L578 270M738 248L712 250L702 272M540 430L548 455M742 432L732 458"/></g></svg></sc-if>
<i class="e" aria-hidden="true" style="left:60px;animation-delay:-0s"></i><i class="e" aria-hidden="true" style="left:210px;animation-delay:-1.7s"></i><i class="e" aria-hidden="true" style="left:370px;animation-delay:-3.1s"></i><i class="e" aria-hidden="true" style="left:520px;animation-delay:-0.8s"></i><i class="e" aria-hidden="true" style="left:700px;animation-delay:-2.4s"></i><i class="e" aria-hidden="true" style="left:860px;animation-delay:-3.6s"></i><i class="e" aria-hidden="true" style="left:990px;animation-delay:-1.2s"></i><i class="e" aria-hidden="true" style="left:1150px;animation-delay:-2.9s"></i>
<div style="position:relative;box-sizing:border-box;height:1000px;padding:24px 28px;display:flex;flex-direction:column;gap:18px">
<div style="display:flex;justify-content:space-between;align-items:center">
<h1 class="t" style="font-size:32px;color:#ffb01f;text-shadow:0 4px 0 #8c1407,0 0 26px #ff3c00">PHAN NHẤT DINH BOOSTER</h1>
<div style="display:flex;gap:8px"><button onClick="{{back}}" style="width:150px">Đổi hệ máy</button><button onClick="{{zap}}" style="width:150px">Tổng quan</button><button onClick="{{zap}}" style="width:150px">Ép xung</button><button onClick="{{zap}}" style="width:150px">Dọn máy</button></div></div>
<div style="display:grid;grid-template-columns:320px 1fr 320px;gap:20px">
<div class="p" style="display:flex;flex-direction:column;gap:14px;height:540px;box-sizing:border-box"><h2 class="t" style="font-size:18px;color:#ff8a2a">Máy của bạn</h2>
<sc-for list="{{info}}" as="i"><div><div style="font-size:13px;color:#e09a7c">{{i.k}}</div><div style="font-weight:700;font-size:17px">{{i.v}}</div></div></sc-for></div>
<div style="display:flex;flex-direction:column;align-items:center;gap:6px">
<div style="position:relative;width:460px;height:460px">
<svg aria-hidden="true" width="460" height="460" viewBox="0 0 460 460">
<path fill="#c9a27a" stroke="#3a0a04" stroke-width="4" d="M120 130C50 120 20 70 40 8C55 60 100 70 165 90ZM340 130C410 120 440 70 420 8C405 60 360 70 295 90Z"/>
<circle class="r" cx="230" cy="250" r="190" fill="none" stroke="#ff5a14" stroke-width="10" stroke-dasharray="60 14 8 14"/>
<circle cx="230" cy="250" r="168" fill="none" stroke="#ffb01f" stroke-width="3"/>
<circle class="r" style="animation-direction:reverse" cx="230" cy="250" r="154" fill="none" stroke="#b3190a" stroke-width="12" stroke-dasharray="3 21"/></svg>
<button onClick="{{boost}}" style="position:absolute;left:95px;top:115px;width:270px;height:270px;border-radius:50%;clip-path:none;font-size:38px;line-height:1.2;background:radial-gradient(circle at 50% 65%,#ffd23a,#ff4a0a 35%,#8c1407 65%,#1a0201);box-shadow:0 0 {{glow}}px #ff3c00,inset 0 0 40px #2a0200;text-shadow:0 3px 0 #3a0500">{{label}}</button></div>
<div role="status" style="font-weight:700;font-size:18px;color:#ffd23a">{{status}}</div></div>
<div class="p" style="display:flex;flex-direction:column;gap:14px;height:540px;box-sizing:border-box"><h2 class="t" style="font-size:18px;color:#ff8a2a">{{gpuName}}</h2>
<div style="display:flex;justify-content:space-between"><sc-for list="{{gauges}}" as="g"><div style="display:flex;flex-direction:column;align-items:center;gap:6px"><div style="width:84px;height:84px;border-radius:50%;background:conic-gradient(#ff7a18 {{g.p}}%,#3a0a06 0);display:flex;align-items:center;justify-content:center"><div class="t" style="width:66px;height:66px;border-radius:50%;background:#150302;display:flex;align-items:center;justify-content:center;font-size:17px">{{g.v}}</div></div><span style="font-size:13px">{{g.k}}</span></div></sc-for></div>
<label>Xung CPU <b>+{{cpu}} MHz</b><input type="range" min="0" max="500" step="25" value="{{cpu}}" onInput="{{setCpu}}"></label>
<label>Xung nhân GPU <b>+{{core}} MHz</b><input type="range" min="0" max="200" step="5" value="{{core}}" onInput="{{setCore}}"></label>
<label>Tốc độ quạt <b>{{fan}}%</b><input type="range" min="30" max="100" value="{{fan}}" onInput="{{setFan}}"></label>
<button onClick="{{zap}}">Áp dụng ép xung</button>
<div style="font-size:13px;color:#ffb59a">Xung CPU, GPU và quạt: chỉnh thật trong MSI Afterburner.</div></div></div>
<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:6px"><button onClick="{{zap}}">Dọn RAM</button><button onClick="{{zap}}">Dọn file rác</button><button onClick="{{zap}}">Tắt app ngầm</button><button onClick="{{zap}}">Chế độ game</button><button onClick="{{zap}}">Khôi phục gốc</button></div>
<div style="height:170px;box-sizing:border-box;background:rgba(3,0,0,.93);border:1px solid #ff5a14;border-radius:8px;box-shadow:0 0 24px #a3200b;font-family:Consolas,monospace;font-size:14px;overflow:hidden">
<div style="background:#3a0a05;padding:6px 14px;font-weight:700">C:\PhanNhatDinh&gt; CMD theo dõi{{mode}}</div>
<div role="log" style="padding:8px 14px;color:#7dff9a;line-height:1.6"><sc-for list="{{logs}}" as="l"><div>{{l.t}}</div></sc-for><div style="color:#ffd23a">&gt; _</div></div></div>

</div></div>
<sc-if value="{{overlay}}"><div style="position:absolute;inset:0;z-index:20;overflow:hidden;background:radial-gradient(circle at 50% 45%,#7a1605,#1a0302 50%,#040000)">
<div style="position:absolute;left:0;bottom:0"><svg aria-hidden="true" width="1280" height="230" viewBox="0 0 1280 230" style="position:absolute;left:0;bottom:0">
<path class="f" fill="#8c1407" d="M0 230V120Q60 150 70 40Q110 140 170 110Q190 60 230 20Q225 120 300 130Q360 120 370 50Q420 150 500 120Q540 90 540 30Q600 130 680 120Q730 100 750 20Q770 130 860 130Q920 100 920 40Q970 140 1060 110Q1100 80 1100 10Q1140 130 1210 120Q1260 100 1280 50V230Z"/>
<path class="f" style="animation-delay:-.6s" fill="#ff4a0a" d="M0 230V170Q50 180 90 100Q100 190 200 170Q250 150 260 90Q310 200 420 170Q470 150 480 100Q520 200 640 180Q700 160 720 90Q740 190 850 175Q910 160 940 100Q970 200 1080 170Q1140 150 1150 90Q1190 190 1280 140V230Z"/>
<path class="f" style="animation-delay:-.3s" fill="#ffb01f" d="M0 230V205Q80 210 130 160Q160 220 300 205Q350 195 380 150Q420 225 560 210Q620 200 640 160Q680 225 800 210Q860 200 880 155Q920 225 1040 210Q1100 200 1120 160Q1170 220 1280 200V230Z"/></svg></div><i class="e" aria-hidden="true" style="left:60px;animation-delay:-0s"></i><i class="e" aria-hidden="true" style="left:210px;animation-delay:-1.7s"></i><i class="e" aria-hidden="true" style="left:370px;animation-delay:-3.1s"></i><i class="e" aria-hidden="true" style="left:520px;animation-delay:-0.8s"></i><i class="e" aria-hidden="true" style="left:700px;animation-delay:-2.4s"></i><i class="e" aria-hidden="true" style="left:860px;animation-delay:-3.6s"></i><i class="e" aria-hidden="true" style="left:990px;animation-delay:-1.2s"></i><i class="e" aria-hidden="true" style="left:1150px;animation-delay:-2.9s"></i>
<div style="position:relative;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px">
<h1 class="t" style="font-size:56px;color:#ffb01f;text-shadow:0 5px 0 #8c1407,0 0 40px #ff3c00;text-align:center">PHAN NHẤT DINH<br><span style="color:#fff3e0;font-size:34px;letter-spacing:14px">BOOSTER</span></h1>
<sc-if value="{{picking}}"><div style="font-size:20px;font-weight:700">Chọn hệ máy của bạn</div>
<div style="display:flex;gap:44px"><button class="c" onClick="{{win}}" style="width:340px;height:300px;clip-path:none;border-radius:24px;border:3px solid #ff6a14;background:linear-gradient(170deg,#3a0d08,#0b0202);box-shadow:0 0 34px #ff6a14;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px">
<svg aria-hidden="true" width="130" height="100" viewBox="0 0 130 100" fill="none" stroke="#ff6a14" stroke-width="5" stroke-linejoin="round"><rect x="14" y="8" width="102" height="66" rx="6"/><path d="M65 74V90M40 92H90M70 20L52 44H64L58 64L80 36H67Z"/></svg>
<span style="font-size:32px">WINDOWS</span><span style="font:14px 'Be Vietnam Pro',Arial,sans-serif">Dùng chính · tối ưu máy thật</span></button><button class="c" onClick="{{mac}}" style="width:340px;height:300px;clip-path:none;border-radius:24px;border:3px solid #7cc8ff;background:linear-gradient(170deg,#3a0d08,#0b0202);box-shadow:0 0 34px #7cc8ff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px">
<svg aria-hidden="true" width="130" height="100" viewBox="0 0 130 100" fill="none" stroke="#7cc8ff" stroke-width="5" stroke-linejoin="round"><rect x="22" y="14" width="86" height="60" rx="6"/><path d="M8 88H122L108 74H22ZM50 44L61 55L82 32"/></svg>
<span style="font-size:32px">MAC</span><span style="font:14px 'Be Vietnam Pro',Arial,sans-serif">Chế độ test app · không đổi máy</span></button></div></sc-if>
<sc-if value="{{loading}}"><div style="position:relative;width:300px;height:300px;display:flex;align-items:center;justify-content:center">
<svg class="r" aria-hidden="true" width="300" height="300" viewBox="0 0 300 300" style="position:absolute;inset:0" fill="none"><circle cx="150" cy="150" r="138" stroke="#ff5a14" stroke-width="9" stroke-dasharray="70 18 10 18"/><circle cx="150" cy="150" r="118" stroke="#7cc8ff" stroke-width="2" stroke-dasharray="40 100"/></svg>
<div style="width:210px;height:210px;border-radius:50%;background:conic-gradient(#ffd23a {{pct}}%,#3a0a06 0);box-shadow:0 0 70px #ff3c00;display:flex;align-items:center;justify-content:center"><div class="t" style="width:180px;height:180px;border-radius:50%;background:#140201;display:flex;align-items:center;justify-content:center;font-size:48px;color:#ffd23a">{{pct}}%</div></div></div>
<div role="status" class="t" style="font-size:20px">{{step}}</div>
<div style="display:flex;gap:14px"><sc-for list="{{checks}}" as="c"><div style="width:150px;padding:12px;text-align:center;border-radius:12px;background:#170302;border:2px solid {{c.col}}"><div style="font-weight:700">{{c.k}}</div><div style="font-size:13px;color:{{c.col}}">{{c.t}}</div></div></sc-for></div></sc-if></div></div></sc-if>
<div class="bot">
<div style="background:#fff3e0;color:#2a0500;border-radius:14px;padding:8px 12px;font-size:13px;font-weight:700;text-align:center">{{tip}}</div>
<svg class="b" role="img" aria-label="Robot hướng dẫn" width="76" height="86" viewBox="0 0 76 86">
<path d="M38 14V5" stroke="#ffb01f" stroke-width="3"/><circle cx="38" cy="5" r="5" fill="#ff4a0a"/>
<rect x="8" y="14" width="60" height="44" rx="20" fill="#f4f0ea" stroke="#ff7a18" stroke-width="3"/>
<rect x="16" y="23" width="44" height="26" rx="12" fill="#1a0806"/>
<circle cx="28" cy="34" r="5" fill="#5fe8ff"/><circle cx="48" cy="34" r="5" fill="#5fe8ff"/>
<path d="M32 42Q38 47 44 42" fill="none" stroke="#5fe8ff" stroke-width="2.5"/>
<circle cx="21" cy="42" r="3" fill="#ff8a9a"/><circle cx="55" cy="42" r="3" fill="#ff8a9a"/>
<rect x="20" y="60" width="36" height="18" rx="9" fill="#f4f0ea" stroke="#ff7a18" stroke-width="3"/>
<circle cx="28" cy="80" r="6" fill="#ff7a18"/><circle cx="48" cy="80" r="6" fill="#ff7a18"/></svg></div>
</template><script>
const S={screen:'pick',pct:0,n:0,on:false,cpu:100,core:50,fan:60,i:0,info:[],gpu:'Card đồ họa',test:false,live:null,logs:[]};
let api,load,ups=[],H={};
addEventListener('pywebviewready',()=>api=pywebview.api);
const set=o=>{Object.assign(S,o);const v=vals();ups.forEach(f=>f(v))};
const get=(v,p)=>p.split('.').reduce((o,k)=>o&&o[k],v);
const fill=(t,v)=>t.replace(/\{\{([\w.]+)\}\}/g,(_,p)=>get(v,p)??'');
function bind(n,u){
 if(n.nodeType===3){const t=n.textContent;if(t.includes('{{'))u.push(v=>{const x=fill(t,v);if(n.textContent!==x)n.textContent=x});return}
 if(n.nodeType!==1)return;
 const key=a=>(n.getAttribute(a)||'').replace(/[{}]/g,'');
 if(n.localName==='sc-if'){const k=key('value');u.push(v=>n.style.display=v[k]?'contents':'none')}
 else if(n.localName==='sc-for'){const k=key('list'),as=n.getAttribute('as'),kids=[...n.childNodes];let last;n.textContent='';n.style.display='contents';
  u.push(v=>{const j=JSON.stringify(v[k]);if(j===last)return;last=j;n.textContent='';for(const item of v[k]){const own=[];for(const c of kids){const d=c.cloneNode(true);bind(d,own);n.append(d)}own.forEach(f=>f({...v,[as]:item}))}});return}
 else for(const a of [...n.attributes]){if(!a.value.includes('{{'))continue;const name=a.name,t=a.value;
  if(name.startsWith('on')){const k=key(name);n.removeAttribute(name);n.addEventListener(name.slice(2),e=>H[k](e))}
  else u.push(v=>{const x=fill(t,v);if(n.getAttribute(name)!==x){n.setAttribute(name,x);if(name==='value')n.value=x}})}
 [...n.childNodes].forEach(c=>bind(c,u))}
const log=t=>set({logs:[...S.logs,{t:'['+new Date().toLocaleTimeString('vi-VN')+'] '+t}].slice(-4)});
const act=async f=>{try{log(await f())}catch(e){log('Lỗi: '+e)}};
async function start(os){if(!api){alert('App chưa sẵn sàng, bấm lại sau giây lát');return}
 set({screen:'load',pct:0,on:false});clearInterval(load);load=setInterval(()=>S.pct<90&&set({pct:S.pct+2}),60);
 try{const i=await api.info(os);clearInterval(load);set({pct:100,test:i.test,gpu:i.gpu,live:null,info:i.rows.map(([k,v])=>({k,v}))});
  log(i.test?'Chế độ TEST: không thay đổi máy':'[OK] Đã đọc cấu hình máy');setTimeout(()=>set({screen:'main'}),600)}
 catch(e){clearInterval(load);set({screen:'pick'});alert('Lỗi đọc máy: '+e)}}
async function closeApps(){const list=await api.apps();const d=document.createElement('dialog');d.style.cssText='background:#1c0504;color:#ffe9c9;border:2px solid #ff5a14;border-radius:14px;padding:20px';
 d.append('Chọn app muốn tắt (nhớ lưu việc trước):');
 for(const[name,mb]of list){const l=document.createElement('label'),c=document.createElement('input');l.style.display='block';c.type='checkbox';c.value=name;c.style.width='auto';l.append(c,' '+name+' ('+mb+' MB)');d.append(l)}
 for(const[text,go]of[['Tắt app đã chọn',1],['Hủy',0]]){const b=document.createElement('button');b.textContent=text;b.style.cssText='margin:10px 8px 0 0;padding:0 20px';
  b.onclick=()=>{if(go)act(()=>api.close_apps([...d.querySelectorAll(':checked')].map(c=>c.value)));d.remove()};d.append(b)}
 document.body.append(d);d.showModal()}
const slide=k=>e=>set({[k]:e.target.value});
H={win:()=>start('win'),mac:()=>start('mac'),back:()=>{set({n:S.n+1,screen:'pick'})},setCpu:slide('cpu'),setCore:slide('core'),setFan:slide('fan'),
 boost:()=>{set({n:S.n+1});act(async()=>{const r=await api.boost(!S.on);if(/^(Đã|TEST)/.test(r))set({on:!S.on});return r})},
 zap:e=>{const t=e.currentTarget.textContent.trim();set({n:S.n+1});
  if(t==='Tổng quan')act(async()=>{const i=await api.info(S.test?'mac':'win');set({gpu:i.gpu,info:i.rows.map(([k,v])=>({k,v}))});return 'Đã quét lại máy'});
  else if(t==='Ép xung')act(()=>api.afterburner());
  else if(t==='Áp dụng ép xung'){log('Mức muốn đặt: CPU +'+S.cpu+', GPU +'+S.core+' MHz, quạt '+S.fan+'% (chưa áp vào máy)');act(()=>api.afterburner())}
  else if(t==='Tắt app ngầm')closeApps().catch(x=>log('Lỗi: '+x));
  else if(t==='Khôi phục gốc')act(async()=>{const r=await api.restore();set({on:false});return r});
  else act(()=>api[{'Dọn máy':'clean','Dọn file rác':'clean','Dọn RAM':'free_ram','Chế độ game':'game_mode'}[t]]())}};
function vals(){const s=S,g=s.live&&s.live.nv,num=x=>isNaN(+x)?null:+x;
 const gauge=(k,x,u)=>({k,v:x==null?'--':Math.round(x)+u,p:x||0});
 return{...H,info:s.info,gpuName:s.gpu,mode:s.test?' · CHẾ ĐỘ TEST':'',logs:s.logs,cpu:s.cpu,core:s.core,fan:s.fan,
 gauges:[gauge('Nhiệt GPU',g&&num(g['temperature.gpu']),'°'),gauge('Tải GPU',g&&num(g['utilization.gpu']),'%'),gauge('Tải CPU',s.live&&s.live.cpu,'%')],
 overlay:s.screen!=='main',picking:s.screen==='pick',loading:s.screen==='load',pct:s.pct,
 step:s.pct<30?'Đang nhận diện CPU...':s.pct<60?'Đang đọc card đồ họa...':s.pct<90?'Đang kiểm tra RAM và ổ cứng...':'Hoàn tất, đang vào app...',
 checks:[['CPU',30],['Card đồ họa',60],['RAM',75],['Ổ cứng',90]].map(([k,at])=>s.pct>=at?{k,t:'Đã đọc',col:'#7dff9a'}:{k,t:'Đang chờ',col:'#c98a6a'}),
 za:s.n%2===1,zb:s.n>0&&s.n%2===0,shake:s.n===0?'':s.n%2?'k':'k2',glow:s.on?120:45,label:s.on?'ĐANG MAX':'TĂNG TỐC',
 status:s.on?'Đã bật hiệu năng cao':'Bấm lõi lửa để tăng hiệu năng',
 tip:['Xin chào! Mình là Bé Lửa','Bấm lõi lửa để tăng tốc','Bên trái là thông tin máy','Khung CMD ghi lại hoạt động','Khôi phục gốc để trả về như cũ'][s.i%5]}}
const host=document.getElementById('host');
host.append(document.getElementById('t').content.cloneNode(true));bind(host,ups);set({});
const fit=()=>host.style.zoom=Math.min(innerWidth/1280,innerHeight/1000);addEventListener('resize',fit);fit();
setInterval(()=>set({i:S.i+1}),3000);
let busy=false;setInterval(async()=>{if(busy||!api||S.screen!=='main')return;busy=true;try{set({live:await api.stats()})}finally{busy=false}},2000);
</script></body></html>"""

class Api:
    def __init__(self):
        self.test = not WIN
        self.old_plan = None
        self.changed_power = False

    def info(self, os_choice):
        self.test = os_choice == "mac" or not WIN
        cpu = ps("(Get-CimInstance Win32_Processor).Name") or (run("sysctl", "-n", "machdep.cpu.brand_string")[1] if sys.platform == "darwin" else "") or (run("sysctl", "-n", "machdep.cpu.brand_string")[1] if sys.platform == "darwin" else "") or platform.processor() or platform.machine()
        d = psutil.disk_usage(os.path.abspath(os.sep))
        rows = [["Hệ điều hành", f"{platform.system()} {platform.release()}"], ["CPU", cpu],
                ["Số nhân / luồng", f"{psutil.cpu_count(False)} / {psutil.cpu_count()}"],
                ["RAM", f"{psutil.virtual_memory().total / 2**30:.1f} GB"],
                ["Ổ đĩa hệ thống", f"trống {d.free / 2**30:.0f} / {d.total / 2**30:.0f} GB"]]
        if WIN:
            rows.append(["Mainboard", ps("(Get-CimInstance Win32_BaseBoard).Product")])
        gpu = ps("(Get-CimInstance Win32_VideoController).Name -join ', '")
        if sys.platform == "darwin":
            gpu = ", ".join(re.findall(r"Chipset Model: (.+)", run("system_profiler", "SPDisplaysDataType")[1]))
        if sys.platform == "darwin":
            gpu = ", ".join(re.findall(r"Chipset Model: (.+)", run("system_profiler", "SPDisplaysDataType")[1]))
        return {"rows": rows, "gpu": gpu or "Không đọc được tên card", "test": self.test}

    def stats(self):
        return {"cpu": psutil.cpu_percent(), "ram": psutil.virtual_memory().percent, "nv": nvidia()}

    def boost(self, on):
        if self.test:
            return "TEST: mô phỏng " + ("bật" if on else "tắt") + " hiệu năng cao"
        if on:
            m = re.search(r"[0-9a-f-]{36}", run("powercfg", "/getactivescheme")[1])
            if m and m[0] != HIGH:
                self.old_plan = m[0]
            ok, msg = run("powercfg", "/setactive", HIGH)
            return "Đã bật chế độ High performance" if ok else "Máy này không bật được High performance: " + msg
        if not self.old_plan:
            return "Không có chế độ nguồn cũ để trả về"
        ok, msg = run("powercfg", "/setactive", self.old_plan)
        return "Đã trả về chế độ nguồn cũ" if ok else msg

    def free_ram(self):
        if self.test:
            return "TEST: không dọn RAM"
        k, p, n = ctypes.windll.kernel32, ctypes.windll.psapi, 0
        k.OpenProcess.restype = ctypes.c_void_p
        p.EmptyWorkingSet.argtypes = k.CloseHandle.argtypes = [ctypes.c_void_p]
        for pid in psutil.pids():
            h = k.OpenProcess(0x1100, False, pid)
            if h:
                n += bool(p.EmptyWorkingSet(h))
                k.CloseHandle(h)
        return f"Đã thu gọn bộ nhớ của {n} tiến trình (tác dụng tạm thời)"

    def clean(self):
        if self.test:
            return "TEST: không xóa file"
        size = count = 0
        limit = time.time() - 86400
        for root, dirs, files in os.walk(tempfile.gettempdir()):
            dirs[:] = [x for x in dirs if not os.path.islink(os.path.join(root, x))
                       and not (hasattr(os.path, "isjunction") and os.path.isjunction(os.path.join(root, x)))]
            for f in files:
                path = os.path.join(root, f)
                try:
                    st = os.stat(path, follow_symlinks=False)
                    if st.st_mtime < limit:
                        os.remove(path)
                        size += st.st_size
                        count += 1
                except OSError:
                    pass
        return f"Đã xóa {count} file tạm, giải phóng {size / 2**20:.1f} MB"

    def apps(self):
        me = psutil.Process().username()
        skip = {"explorer.exe", "python.exe", "pythonw.exe", "dwm.exe", "msedgewebview2.exe",
                "sihost.exe", "taskhostw.exe", "ctfmon.exe", "svchost.exe"}
        found = {}
        for p in psutil.process_iter(["name", "username", "memory_info"]):
            i = p.info
            if i["username"] == me and i["memory_info"] and i["name"] and i["name"].lower() not in skip:
                found[i["name"]] = found.get(i["name"], 0) + i["memory_info"].rss
        return [[n, round(m / 2**20)] for n, m in sorted(found.items(), key=lambda x: -x[1])[:10]]

    def close_apps(self, names):
        if self.test:
            return "TEST: không tắt app"
        me, n = psutil.Process().username(), 0
        for p in psutil.process_iter(["name", "username"]):
            if p.info["name"] in names and p.info["username"] == me and p.pid != os.getpid():
                try:
                    p.terminate()
                    n += 1
                except psutil.Error:
                    pass
        return f"Đã yêu cầu tắt {n} tiến trình"

    def game_mode(self):
        if self.test:
            return "TEST: không đổi Game Mode"
        ok, msg = run("reg", "add", r"HKCU\Software\Microsoft\GameBar", "/v", "AutoGameModeEnabled",
                      "/t", "REG_DWORD", "/d", "1", "/f")
        return "Đã bật Game Mode của Windows" if ok else msg

    def power(self, watts):
        if self.test:
            return f"TEST: mô phỏng giới hạn điện {watts} W"
        g = nvidia()
        if not g:
            return "Chỉ hỗ trợ card NVIDIA"
        try:
            w = max(float(g["power.min_limit"]), min(float(watts), float(g["power.max_limit"])))
        except ValueError:
            return "Card này không cho chỉnh giới hạn điện"
        ok, msg = run("nvidia-smi", "-pl", f"{w:.0f}")
        self.changed_power |= ok
        return f"Giới hạn điện card: {w:.0f} W" if ok else "Không chỉnh được (chạy bằng quyền Admin): " + msg

    def afterburner(self):
        if self.test:
            return "TEST: không mở phần mềm ép xung"
        path = os.path.join(os.environ.get("ProgramFiles(x86)", ""), "MSI Afterburner", "MSIAfterburner.exe")
        if not os.path.exists(path):
            return "Chưa cài MSI Afterburner. Cài rồi bấm lại."
        os.startfile(path)
        return "Đã mở MSI Afterburner"

    def restore(self):
        out = [self.boost(False)]
        g = nvidia()
        if g and self.changed_power and not self.test:
            out.append(self.power(g["power.default_limit"]))
        return ". ".join(out)

if __name__ == "__main__":
    webview.create_window("PHAN NHẤT DINH BOOSTER", html=HTML,
                          js_api=Api(), width=1280, height=900, background_color="#080000")
    webview.start()
