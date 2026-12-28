"""PHAN NHẤT DINH - CHUỘT GTA5.  Cài: pip install pywebview   Chạy: python chuot_gta5.py"""
import ctypes, json, os, plistlib, subprocess, sys
from pathlib import Path
import webview

BACKUP = Path(os.getenv("APPDATA") or Path.home()) / "PhanNhatDinhWF" / "mouse_backup.json"
BRANDS = {0x046D: "Logitech", 0x1532: "Razer", 0x1038: "SteelSeries", 0x1B1C: "Corsair", 0x05AC: "Apple", 0x045E: "Microsoft", 0x0B05: "ASUS"}
PROFILE = BACKUP.with_name("mouse_profile.json")
PS = r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8
Get-PnpDevice -Class Mouse -PresentOnly | % { $id=$_.InstanceId; $name=$_.FriendlyName
 for($i=0;$i -lt 4 -and $id -notmatch '^(USB|BTH)';$i++){$id=(Get-PnpDeviceProperty -InstanceId $id DEVPKEY_Device_Parent).Data}
 $d=(Get-PnpDeviceProperty -InstanceId $id DEVPKEY_Device_BusReportedDeviceDesc).Data
 if($d){$name=$d}; "$name`t$id" }"""

def find_mice():
    """Đọc tên chuột đang cắm (chỉ đọc, không đổi gì)."""
    out = []
    try:
        if sys.platform == "darwin":
            def walk(n):
                if n.get("PrimaryUsagePage") == 1 and n.get("PrimaryUsage") == 2 and n.get("Product"):
                    out.append([n["Product"], BRANDS.get(n.get("VendorID"), ""), n.get("Transport", "")])
                for c in n.get("IORegistryEntryChildren", []):
                    walk(c)
            raw = subprocess.run(["ioreg", "-r", "-c", "IOHIDDevice", "-l", "-a"], capture_output=True, timeout=15).stdout
            for n in plistlib.loads(raw):
                walk(n)
        elif os.name == "nt":
            r = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True,
                               encoding="utf-8", errors="ignore", timeout=30, creationflags=0x08000000)
            for line in r.stdout.splitlines():
                name, _, dev = line.partition("\t")
                vid = dev.upper().partition("VID_")[2][:4]
                brand = BRANDS.get(int(vid, 16), "") if len(vid) == 4 else ""
                out.append([name, brand, "Bluetooth" if dev.upper().startswith("BTH") else "USB" if vid else ""])
    except Exception:
        pass
    return [list(x) for x in dict.fromkeys(map(tuple, out))]

NAMES = {"speed": "Tốc độ con trỏ", "accel": "Tăng tốc chuột", "scroll": "Dòng cuộn", "dbl": "Click đúp (ms)"}

class Win:
    """Cài đặt chuột thật của Windows."""
    def __init__(self):
        self.u = ctypes.windll.user32
        self.f = self.u.SystemParametersInfoW
        self.f.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]

    def read(self):
        speed, lines, m = ctypes.c_int(), ctypes.c_uint(), (ctypes.c_int * 3)()
        self.f(0x70, 0, ctypes.byref(speed), 0)
        self.f(0x03, 0, m, 0)
        self.f(0x68, 0, ctypes.byref(lines), 0)
        return {"speed": speed.value, "accel": list(m), "scroll": lines.value, "dbl": self.u.GetDoubleClickTime()}

    def write(self, s):
        ok = [self.f(0x71, 0, ctypes.c_void_p(s["speed"]), 3),
              self.f(0x04, 0, (ctypes.c_int * 3)(*s["accel"]), 3),
              self.f(0x69, s["scroll"], None, 3),
              self.u.SetDoubleClickTime(s["dbl"])]
        if not all(ok):
            raise OSError("Windows từ chối một số cài đặt")

class Demo:
    """Chạy thử giao diện: không đụng vào máy."""
    def __init__(self):
        self.s = {"speed": 10, "accel": [6, 10, 1], "scroll": 3, "dbl": 500}

    def read(self):
        return dict(self.s)

    def write(self, s):
        self.s = dict(s)

class Api:
    def __init__(self):
        self._dev, self._demo, self._orig = Demo(), True, None

    def choose(self, system):
        self._demo = not (system == "win" and os.name == "nt")
        self._dev = Demo() if self._demo else Win()
        self._orig = self._dev.read()
        if not self._demo:
            if BACKUP.exists():
                self._orig = json.loads(BACKUP.read_text("utf-8"))
            else:
                BACKUP.parent.mkdir(parents=True, exist_ok=True)
                BACKUP.write_text(json.dumps(self._orig), "utf-8")
        return self._state("Chế độ thử, không đổi máy" if self._demo else "Đã liên kết Windows, đã lưu cài đặt gốc")

    def mice(self):
        return find_mice()

    def profile(self, data=None):
        """Có data thì lưu hồ sơ riêng, không thì đọc lại."""
        if data:
            PROFILE.parent.mkdir(parents=True, exist_ok=True)
            PROFILE.write_text(json.dumps(data), "utf-8")
        return json.loads(PROFILE.read_text("utf-8")) if PROFILE.exists() else None

    def apply(self, speed, accel, scroll, dbl):
        new = {"speed": max(1, min(20, int(speed))), "accel": [6, 10, 1] if accel else [0, 0, 0],
               "scroll": max(1, min(20, int(scroll))), "dbl": max(200, min(900, int(dbl)))}
        return self._write(new, "Đã áp dụng")

    def restore(self):
        return self._write(self._orig, "Đã trở về ban đầu")

    def _write(self, s, msg):
        try:
            self._dev.write(s)
        except Exception as e:
            msg = f"Lỗi: {e}"
        return self._state(msg)

    def _state(self, msg):
        now = self._dev.read()
        show = lambda k, v: ("Bật" if v[2] else "Tắt") if k == "accel" else v
        rows = [[NAMES[k], show(k, self._orig[k]), show(k, now[k])] for k in NAMES if now[k] != self._orig[k]]
        return {"now": now, "rows": rows, "msg": msg, "demo": self._demo}

HTML = r'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><style>
body{margin:0;overflow:hidden;background:#140807;color:#fff1e4;font-family:'Segoe UI',-apple-system,sans-serif;user-select:none}
#app{position:fixed;width:1100px;height:700px;transform-origin:0 0;overflow:hidden}
#app>*,.full{position:absolute;box-sizing:border-box}
h1{left:28px;top:12px;margin:0;font-size:30px;color:#ff8a2a}
.p{width:300px;background:#22100dee;border:1px solid #6b2a18;border-radius:6px 18px;padding:12px 18px;font-size:13px}
.p h2{margin:0 0 6px;font-size:15px;color:#ffb347}.r{display:flex;justify-content:space-between;align-items:center;line-height:30px}.r b{color:#ffd9a0}
input[type=range]{width:100%;accent-color:#ff6a1f}input[type=number]{width:80px;background:#140807;color:#fff;border:1px solid #6b2a18}
button{cursor:pointer;font:600 14px inherit;color:#fff1e4;background:#22100d;border:1px solid #6b2a18;border-radius:6px 14px;padding:10px 18px}
button.on,.big{background:#ff6a1f;color:#1a0704;font-weight:900}
.full{inset:0;z-index:5;background:#140807f5;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px}
.full[hidden]{display:none}
.dot{width:14px;height:14px}.part{fill:#090404;stroke:#ffb347;stroke-width:2}.part.hit{fill:var(--led)}
#t{position:absolute;width:38px;height:38px;border-radius:50%;background:radial-gradient(#fff 15%,#ff6a1f 20% 55%,#fff 60%,#ff2e2e 65%)}
#app{background:radial-gradient(circle at 50% 45%,#4a140a,#140807 60%)}
h1{background:linear-gradient(90deg,#ffd23f,#ff6a1f,#ff2e2e);-webkit-background-clip:text;color:transparent}h1 span{color:#fff1e4!important}
.p{background:linear-gradient(160deg,#3a1a14e6,#1a0b09f2);border-color:#ff6a1f66;box-shadow:0 8px 22px #0008,inset 0 1px 0 #ffb34755}
button:hover{filter:brightness(1.2)}.big{background:linear-gradient(#ffc247,#ff5a14)!important}
#mouse{filter:drop-shadow(0 18px 14px #000a) drop-shadow(0 0 18px var(--led));transition:transform .12s}
#name{left:345px;top:58px;width:410px;text-align:center;padding:6px;border:1px solid #ffb34766;border-radius:20px;background:#22100dcc;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:700}
.ember{width:5px;height:5px;border-radius:50%;background:#ffb347;top:690px;pointer-events:none;animation:up linear infinite}@keyframes up{to{transform:translate(30px,-620px);opacity:0}}
</style></head><body><div id="app" style="--led:#ff6a1f">
<svg width="1100" height="700" style="left:0;top:0"><circle cx="550" cy="330" r="230" fill="#ff5a14" opacity=".12"/><path d="M0 700V610L200 500 330 570 450 455H650L770 570 920 480 1100 600V700Z" fill="#2c100b"/><path d="M450 455H650L625 472 600 462 575 520 560 470 520 478 500 560 488 466Z" fill="#ff6a1f"/><path d="M0 668Q180 640 370 672T760 665T1100 660V700H0Z" fill="#ff4a0e"/></svg>
<h1>PHAN NHẤT DINH <span style="color:#fff1e4">CHUỘT GTA5</span></h1>
<div id="name">Đang tìm chuột...</div>
<div style="right:28px;top:12px;display:flex;gap:8px"><button id="react">⚡ Phản xạ</button><button class="pf" data-v="8">Bắn súng</button><button class="pf" data-v="10">Lái xe</button><button class="pf" data-v="6">Sniper</button><button id="train" class="big">🎯 Sân tập aim</button></div>
<div class="p" style="left:28px;top:80px"><h2>Độ nhạy chuột</h2>
<div class="r"><span>Tốc độ con trỏ</span><b id="vs"></b></div><input id="speed" type="range" min="1" max="20">
<div class="r"><span>Tăng tốc chuột</span><input id="accel" type="checkbox"></div>
<div class="r"><span>Dòng mỗi nấc cuộn</span><b id="vc"></b></div><input id="scroll" type="range" min="1" max="20">
<div class="r"><span>Thời gian click đúp (ms)</span><b id="vd"></b></div><input id="dbl" type="range" min="200" max="900" step="50"></div>
<div class="p" style="left:28px;top:365px"><h2>eDPI</h2><div class="r">DPI chuột <input id="dpi" type="number" value="800"></div><div class="r">Sens GTA5 <input id="sens" type="number" value="30"></div><div class="r">eDPI <b id="edpi"></b></div></div>
<div class="p" style="right:28px;top:80px"><h2>Đo chuột</h2><div class="r">Tần số (rê chuột nhanh)<b id="hz">-- Hz</b></div><div class="r">Click / giây<b id="cps">0</b></div><div class="r">Nghi lỗi click đúp<b id="bad">0 lần</b></div><div class="r">Click trái / giữa / phải<b id="count">0 / 0 / 0</b></div><div class="r">Quãng đường rê<b id="dist">0 px</b></div></div>
<div class="p" style="right:28px;top:292px"><h2>Đèn chuột 3D</h2><div class="r" id="colors"></div></div>
<svg id="mouse" width="300" height="390" viewBox="0 0 340 420" style="left:400px;top:96px">
<defs><radialGradient id="m" cx=".35" cy=".28" r=".85"><stop offset="0" stop-color="#7a5048"/><stop offset=".55" stop-color="#2e1a18"/><stop offset="1" stop-color="#0c0605"/></radialGradient></defs>
<ellipse cx="170" cy="385" rx="125" ry="24" fill="#ff5a14" opacity=".45"/>
<path d="M170 28C250 28 278 100 270 185C263 250 290 278 270 335C250 385 205 392 170 392S90 385 70 335C50 278 77 250 70 185C62 100 90 28 170 28Z" fill="url(#m)" style="stroke:var(--led)" stroke-width="3"/>
<path id="b0" class="part" d="M165 34C105 38 80 90 80 165Q125 185 165 178Z"/><path id="b2" class="part" d="M175 34C235 38 260 90 260 165Q215 185 175 178Z"/>
<rect id="b1" class="part" x="154" y="65" width="32" height="72" rx="16"/>
<path id="b4" class="part" d="M67 200 54 204V238L68 242Z"/><path id="b3" class="part" d="M69 248 56 252V284L72 286Z"/>
<path d="M170 262 196 320 182 314 170 336 158 314 144 320Z" style="fill:var(--led)"/></svg>
<button id="apply" class="big" style="left:400px;top:490px;width:300px;height:64px;font-size:22px;box-shadow:0 7px 0 #8c2405">ÁP DỤNG CÀI ĐẶT</button>
<button id="undo" style="left:440px;top:575px;width:220px">↺ Trở về ban đầu</button>
<button id="save" style="left:400px;top:632px;width:145px">💾 Lưu hồ sơ</button><button id="load" style="left:555px;top:632px;width:145px">📂 Nạp hồ sơ</button>
<div id="rx" class="full" hidden></div>
<div class="p" style="left:28px;top:530px;height:150px;overflow:auto"><h2>Đã chỉnh sửa</h2><div id="rows"></div></div>
<div class="p" style="right:28px;top:400px;height:280px;overflow:auto;font-family:Consolas,monospace;white-space:pre-wrap"><h2>Nhật ký</h2><div id="log"></div></div>
<div id="arena" class="full" hidden style="background:#140807;cursor:crosshair"><div id="t"></div><b id="score" style="position:absolute;top:16px"></b><button id="quit" style="position:absolute;right:20px;top:12px">Thoát</button></div>
<div id="pick" class="full"><h1 style="position:static">Bạn đang dùng máy nào?</h1><div style="display:flex;gap:20px"><button class="big" data-os="win" style="width:240px;height:110px;font-size:24px">Windows<br><small>liên kết thật</small></button><button data-os="mac" style="width:240px;height:110px;font-size:24px">macOS<br><small>chỉ thử giao diện</small></button></div><span id="wait"></span></div>
</div><script>
const $=id=>document.getElementById(id), all=s=>document.querySelectorAll(s), app=$('app');
const log=t=>$('log').append('> '+t+'\n');
function show(){$('vs').textContent=$('speed').value+' / 20';$('vc').textContent=$('scroll').value;$('vd').textContent=$('dbl').value;
 $('edpi').textContent=$('dpi').value*$('sens').value}
function render(s){const n=s.now;$('speed').value=n.speed;$('accel').checked=!!n.accel[2];$('scroll').value=n.scroll;$('dbl').value=n.dbl;show();
 $('rows').textContent=s.rows.length?s.rows.map(r=>`${r[0]}: ${r[1]} → ${r[2]}`).join('\n'):'Chưa thay đổi gì';$('rows').style.whiteSpace='pre';log(s.msg)}
async function call(fn){try{render(await fn());return true}catch(e){log('Lỗi: '+e);$('wait').textContent='Lỗi: '+e;return false}}
all('[data-os]').forEach(b=>b.onclick=async()=>{if(!window.pywebview?.api?.choose){$('wait').textContent='Đang kết nối, bấm lại sau 1 giây';return}
 if(await call(()=>pywebview.api.choose(b.dataset.os))){$('pick').hidden=true;scan()}});
all('input').forEach(i=>i.oninput=show);
$('apply').onclick=()=>call(()=>pywebview.api.apply($('speed').value,$('accel').checked,$('scroll').value,$('dbl').value));
$('undo').onclick=()=>call(()=>pywebview.api.restore());
all('.pf').forEach(b=>b.onclick=()=>{all('.pf').forEach(x=>x.classList.toggle('on',x===b));$('speed').value=b.dataset.v;$('accel').checked=false;show();log('Hồ sơ '+b.textContent+', bấm Áp dụng')});
['#ff6a1f','#ffd23f','#ff2e2e','#38d6ff'].forEach(c=>{const b=document.createElement('button');b.style.cssText=`background:${c};width:44px;height:36px`;b.onclick=()=>app.style.setProperty('--led',c);$('colors').append(b)});
let clicks=[],last=0,bad=0,times=[];
addEventListener('mousedown',e=>{$('b'+e.button)?.classList.add('hit');if(e.button>2)e.preventDefault();
 if(e.button===0){const t=performance.now();if(t-last<60)$('bad').textContent=++bad+' lần';last=t;clicks.push(t)}});
addEventListener('mouseup',e=>{$('b'+e.button)?.classList.remove('hit');if(e.button>2)e.preventDefault()});
addEventListener('contextmenu',e=>e.preventDefault());
addEventListener('wheel',()=>{$('b1').classList.add('hit');setTimeout(()=>$('b1').classList.remove('hit'),120)});
addEventListener('pointermove',e=>(e.getCoalescedEvents?.().length?e.getCoalescedEvents():[e]).forEach(x=>times.push(x.timeStamp)));
setInterval(()=>{const t=performance.now();clicks=clicks.filter(c=>t-c<1000);$('cps').textContent=clicks.length;
 times=times.filter(c=>t-c<500);if(times.length>10)$('hz').textContent=Math.round((times.length-1)*1000/(times.at(-1)-times[0]))+' Hz'},250);
let hit=0,miss=0,end=0,timer;
function move(){$('t').style.left=80+Math.random()*900+'px';$('t').style.top=80+Math.random()*540+'px'}
function stop(){clearInterval(timer);end=0;$('t').hidden=true}
$('train').onclick=()=>{hit=miss=0;end=Date.now()+30000;$('arena').hidden=false;$('t').hidden=false;move();clearInterval(timer);
 timer=setInterval(()=>{const left=Math.ceil((end-Date.now())/1000),acc=Math.round(hit*100/(hit+miss||1));
  $('score').textContent=`Còn ${Math.max(left,0)} giây | Trúng ${hit} | Chính xác ${acc}%`;if(left<=0)stop()},100)};
$('arena').onmousedown=e=>{if(!end||e.button||e.target.id==='quit')return;if(e.target.id==='t'){hit++;move()}else miss++};
$('quit').onclick=()=>{stop();$('arena').hidden=true};
function fit(){const k=Math.min(innerWidth/1100,innerHeight/700);app.style.transform=`scale(${k})`;app.style.left=(innerWidth-1100*k)/2+'px';app.style.top=(innerHeight-700*k)/2+'px'}
addEventListener('resize',fit);fit();show();

async function scan(){$('name').textContent='Đang tìm chuột...';try{const m=await pywebview.api.mice();
 $('name').textContent=m.length?'🖱 '+m.map(x=>x.filter(Boolean).join(' · ')).join('  |  '):'Không đọc được tên chuột (bấm để quét lại)';
 $('name').title=$('name').textContent}catch(e){log('Lỗi: '+e)}}
$('name').onclick=scan;
$('save').onclick=async()=>{await pywebview.api.profile({speed:$('speed').value,accel:$('accel').checked,scroll:$('scroll').value,dbl:$('dbl').value});log('Đã lưu hồ sơ của bạn')};
$('load').onclick=async()=>{const d=await pywebview.api.profile();if(!d)return log('Chưa lưu hồ sơ nào');
 for(const k of['speed','scroll','dbl'])$(k).value=d[k];$('accel').checked=d.accel;show();log('Đã nạp hồ sơ, bấm Áp dụng')};
const count=[0,0,0];let dist=0,prev;
addEventListener('mousedown',e=>{if(e.button<3){count[e.button]++;$('count').textContent=count.join(' / ')}});
addEventListener('pointermove',e=>{if(prev)dist+=Math.hypot(e.clientX-prev[0],e.clientY-prev[1]);prev=[e.clientX,e.clientY];$('dist').textContent=Math.round(dist)+' px';
 $('mouse').style.transform=`perspective(700px) rotateY(${(e.clientX/innerWidth-.5)*30}deg) rotateX(${(.5-e.clientY/innerHeight)*18}deg)`});
let wait,go=0;const rx=$('rx');
function arm(msg){go=0;rx.style.background='#3a0d08';rx.innerHTML=`<h1 style="position:static">${msg}</h1><span>Chờ màu xanh rồi click. Chuột phải để thoát.</span>`;
 clearTimeout(wait);wait=setTimeout(()=>{rx.style.background='#0f6b3c';go=performance.now()},1500+Math.random()*3000)}
$('react').onclick=()=>{rx.hidden=false;arm('Sẵn sàng...')};
rx.onmousedown=e=>{if(e.button===2){clearTimeout(wait);rx.hidden=true}else if(e.button===0)arm(go?Math.round(performance.now()-go)+' ms':'Sớm quá!')};
for(let i=0;i<14;i++){const d=document.createElement('div');d.className='ember';d.style.cssText=`position:absolute;left:${(i*83+30)%1080}px;animation-duration:${6+i%5}s;animation-delay:-${i}s`;app.insertBefore(d,app.children[1])}
</script></body></html>'''

if __name__ == "__main__":
    webview.create_window("PHAN NHẤT DINH - CHUỘT GTA5", html=HTML, js_api=Api(), width=1120, height=745)
    webview.start()
