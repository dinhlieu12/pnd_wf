"""PHAN NHẤT DINH X GTA5 WF - tối ưu Wi-Fi cho Windows 10/11 và macOS.
Cài: pip install pywebview      Chạy: python pnd_wf.py"""
import ctypes, functools, json, os, re, shlex, socket, subprocess, sys, time
from pathlib import Path
import webview

BACKUP = Path(os.getenv("APPDATA") or Path.home()) / "PhanNhatDinhWF" / "backup.json"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
POWER = "19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a"

def out_of(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="ignore",
                          stdin=subprocess.DEVNULL, creationflags=NOWIN, timeout=30).stdout

def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="ignore", creationflags=NOWIN,
                       stdin=subprocess.DEVNULL, timeout=60)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout).strip()[:200])
    return p.stdout

def ps(script):
    return run("powershell", "-NoProfile", "-Command",
               "$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + script).strip()

def q(s):
    return "'" + str(s).replace("'", "''") + "'"

def load():
    try:
        return json.loads(BACKUP.read_text("utf-8"))
    except FileNotFoundError:
        return {}

def keep(key, value):
    """Chỉ lưu lần đầu, để Boost 2 lần không ghi đè cài đặt gốc."""
    data = load()
    if key not in data:
        data[key] = value
        BACKUP.parent.mkdir(parents=True, exist_ok=True)
        BACKUP.write_text(json.dumps(data), "utf-8")

def adapter():
    out = ps("Get-NetAdapter -Physical | ? {$_.Status -eq 'Up' -and $_.PhysicalMediaType -match '802.11'}"
             " | Select -First 1 Name,InterfaceGuid | ConvertTo-Json")
    if not out:
        raise RuntimeError("Không thấy card Wi-Fi đang kết nối")
    return json.loads(out)

# ----- các bước tối ưu -----
def game():
    ps("$n=@('FiveM.exe','GTA5.exe','GTA5_Enhanced.exe');"
       "$n+=@(Get-Process FiveM*GTAProcess -EA SilentlyContinue | %{$_.Name+'.exe'});"
       "Get-NetQosPolicy -PolicyStore ActiveStore -EA SilentlyContinue | ? Name -like 'PND_*' |"
       " Remove-NetQosPolicy -PolicyStore ActiveStore -Confirm:$false;"
       "$n | Select -Unique | %{New-NetQosPolicy -Name ('PND_'+$_) -AppPathNameMatchCondition $_"
       " -DSCPAction 46 -PolicyStore ActiveStore | Out-Null}")
    keep("game", True)
    return "Đã đánh dấu ưu tiên game"

def bg():
    on = ps("(Get-Service wuauserv,BITS,DoSvc | ? Status -eq 'Running').Name -join ','")
    keep("bg", [s for s in on.split(",") if s])
    ps("'wuauserv','BITS','DoSvc' | %{Stop-Service $_ -Force -EA SilentlyContinue}")
    return "Đã tạm dừng tải ngầm"

def dns_time(ip):
    query = b"\x12\x34\x01\0\0\x01\0\0\0\0\0\0\x06google\x03com\0\0\x01\0\x01"
    total = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(1)
        for _ in range(4):
            start = time.perf_counter()
            try:
                s.sendto(query, (ip, 53)); s.recv(512)
                total += time.perf_counter() - start
            except OSError:
                total += 1
    return total

def dns():
    a = adapter()
    old = ps("(Get-ItemProperty " + q("HKLM:\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters\\Interfaces\\"
             + a["InterfaceGuid"]) + ").NameServer")
    best = min({"1.1.1.1": "1.0.0.1", "8.8.8.8": "8.8.4.4", "9.9.9.9": "149.112.112.112"}.items(),
               key=lambda x: dns_time(x[0]))
    keep("dns", [a["Name"], old])
    ps(f"Set-DnsClientServerAddress -InterfaceAlias {q(a['Name'])} -ServerAddresses {q(best[0])},{q(best[1])};"
       "Clear-DnsClientCache")
    return "DNS: " + best[0]

def set_power(ac, dc):
    run("powercfg", "/setacvalueindex", "SCHEME_CURRENT", *POWER.split(), str(ac))
    run("powercfg", "/setdcvalueindex", "SCHEME_CURRENT", *POWER.split(), str(dc))
    run("powercfg", "/setactive", "SCHEME_CURRENT")

def advanced(key, name_regex, value_regex):
    """Đổi thuộc tính driver (mỗi hãng card đặt tên khác nhau)."""
    a = adapter()["Name"]
    out = ps(f"Get-NetAdapterAdvancedProperty -Name {q(a)} | ? DisplayName -match {q(name_regex)}"
             " | Select -First 1 DisplayName,DisplayValue,ValidDisplayValues | ConvertTo-Json")
    if not out:
        return False
    p = json.loads(out)
    want = [v for v in p["ValidDisplayValues"] or [] if re.search(value_regex, v, re.I)]
    if not want:
        return False
    keep(key, [a, p["DisplayName"], p["DisplayValue"]])
    if want[-1] != p["DisplayValue"]:
        set_adv(a, p["DisplayName"], want[-1])
    return True

def set_adv(a, name, value):
    ps(f"Set-NetAdapterAdvancedProperty -Name {q(a)} -DisplayName {q(name)} -DisplayValue {q(value)}")

def power():
    nums = re.findall(r"0x[0-9a-f]{8}", run("powercfg", "/query", "SCHEME_CURRENT", *POWER.split()))
    if len(nums) >= 2:
        keep("power", [int(nums[-2], 16), int(nums[-1], 16)])
        set_power(0, 0)
    tx = advanced("tx", "Transmit Power|Tx Power", "Highest|100")
    if not tx and len(nums) < 2:
        raise RuntimeError("Máy không cho chỉnh công suất")
    return "Wi-Fi hiệu suất cao" + (" + phát tối đa" if tx else " (driver không có mục Tx Power)")

def band():
    ok = advanced("band", "Prefer.*Band", "5(\\.\\d)?\\s*G")
    return "Ưu tiên 5 GHz" if ok else "Driver không hỗ trợ chọn băng tần"

STEPS = {"game": game, "bg": bg, "dns": dns, "power": power, "band": band}

def undo(key, v):
    if key == "game":
        ps("Get-NetQosPolicy -PolicyStore ActiveStore -EA SilentlyContinue | ? Name -like 'PND_*' |"
           " Remove-NetQosPolicy -PolicyStore ActiveStore -Confirm:$false")
    elif key == "bg":
        for s in v:
            ps("Start-Service " + q(s))
    elif key == "dns":
        target = "-ServerAddresses " + ",".join(map(q, re.split("[, ]+", v[1]))) if v[1] else "-ResetServerAddresses"
        ps(f"Set-DnsClientServerAddress -InterfaceAlias {q(v[0])} {target}")
    elif key == "power":
        set_power(*v)
    else:
        set_adv(*v)

def summary(t, sent):
    if not t:
        return ["--", "--", "100 %"]
    jit = sum(abs(a - b) for a, b in zip(t, t[1:])) / max(len(t) - 1, 1)
    return [f"{round(sum(t)/len(t))} ms", f"{round(jit)} ms", f"{round((sent-len(t))*100/sent)} %"]

class Api:
    def windows(self):
        return "Win 11" if sys.getwindowsversion().build >= 22000 else "Win 10"

    def ping(self):
        out = out_of("ping", "-n", "4", "-w", "1000", "1.1.1.1")
        return summary([int(x) for x in re.findall(r"[=<](\d+)ms", out)], 4)

    def signal(self):
        m = re.search(r":\s*(\d+)%", out_of("netsh", "wlan", "show", "interfaces"))
        return f"{m[1]} %" if m else "--"

    def boost(self, keys):
        log = []
        for k in keys:
            try:
                log.append("✔ " + STEPS[k]())
            except Exception as e:
                log.append(f"✖ {k}: {e}")
        return "\n".join(log) or "Chưa bật mục nào"

    def restore(self):
        data, left = load(), {}
        if not data:
            return "Chưa có gì để khôi phục"
        for k, v in data.items():
            try:
                undo(k, v)
            except Exception:
                left[k] = v
        BACKUP.write_text(json.dumps(left), "utf-8")
        return "✖ Chưa khôi phục được: " + ", ".join(left) if left else "✔ Đã khôi phục cài đặt gốc"

# ----- macOS -----
def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="ignore").stdout

def admin(script):
    """Hiện hộp thoại xin mật khẩu quản trị một lần cho cả nhóm lệnh."""
    run("osascript", "-e", f"do shell script {json.dumps(script, ensure_ascii=False)} with administrator privileges")

def mac_service():
    m = re.search(r"Hardware Port: (Wi-Fi|AirPort)", sh("networksetup", "-listallhardwareports"))
    return m[1] if m else "Wi-Fi"

class MacApi(Api):
    def windows(self):
        return "macOS"

    def ping(self):
        out = out_of("ping", "-c", "5", "-i", "0.2", "-t", "4", "1.1.1.1")
        return summary([float(x) for x in re.findall(r"time=([\d.]+) ms", out)], 5)

    def signal(self):
        m = re.search(r"Signal / Noise: (-\d+) dBm", out_of("system_profiler", "SPAirPortDataType"))
        return f"{m[1]} dBm" if m else "--"

    def boost(self, keys):
        cmds, log = [], []
        try:
            if "bg" in keys:
                sh("tmutil", "stopbackup")
                log.append("✔ Đã dừng bản sao lưu Time Machine đang chạy")
            if "game" in keys:
                keep("awdl", True)
                cmds.append("ifconfig awdl0 down")
                log.append("✔ Đã tắt AWDL (AirDrop tạm ngưng)")
            if "dns" in keys:
                name = mac_service()
                old = re.findall(r"^[0-9a-fA-F.:]+$", sh("networksetup", "-getdnsservers", name), re.M)
                best = min(["1.1.1.1", "8.8.8.8", "9.9.9.9"], key=dns_time)
                keep("macdns", [name, old])
                cmds.append(f"networksetup -setdnsservers {shlex.quote(name)} {best}")
                cmds.append("dscacheutil -flushcache && killall -HUP mDNSResponder")
                log.append("✔ DNS: " + best)
            if cmds:
                admin(" && ".join(cmds))
        except Exception as e:
            return f"✖ {e}"
        return "\n".join(log) or "Chưa bật mục nào"

    def restore(self):
        data, cmds = load(), []
        if "awdl" in data:
            cmds.append("ifconfig awdl0 up")
        if "macdns" in data:
            name, old = data["macdns"]
            cmds.append(f"networksetup -setdnsservers {shlex.quote(name)} {' '.join(old) or 'Empty'}")
        if not cmds:
            return "Chưa có gì để khôi phục"
        try:
            admin(" && ".join(cmds))
        except Exception as e:
            return f"✖ {e}"
        BACKUP.write_text("{}", "utf-8")
        return "✔ Đã khôi phục cài đặt gốc"

# ----- giao diện -----
adapter = functools.lru_cache(maxsize=1)(adapter)  # đỡ gọi PowerShell lặp lại
POWER_NAME = {0: "Tối đa", 1: "Tiết kiệm nhẹ", 2: "Tiết kiệm vừa", 3: "Tiết kiệm"}
MAC = sys.platform == "darwin"

class UiApi(MacApi if MAC else Api):
    def boost(self, keys):
        adapter.cache_clear()
        return super().boost(keys)

    def restore(self):
        adapter.cache_clear()
        return super().restore()

    def current_dns(self):
        try:
            if MAC:
                out = sh("networksetup", "-getdnsservers", mac_service())
                ips = re.findall(r"^[0-9a-fA-F.:]+$", out, re.M)
            else:
                name = q(adapter()["Name"])
                ips = ps(f"(Get-DnsClientServerAddress -InterfaceAlias {name} -AddressFamily IPv4).ServerAddresses").split()
            return ips[0] if ips else "Tự động"
        except Exception:
            return "--"

    def info(self):
        """Bảng 'đã chỉnh sửa': đọc từ file sao lưu nên luôn là thay đổi thật."""
        dns, rows = self.current_dns(), []
        for k, v in load().items():
            if k == "dns":
                rows.append(["DNS", v[1] or "Tự động", dns])
            elif k == "macdns":
                rows.append(["DNS", ", ".join(v[1]) or "Tự động", dns])
            elif k == "power":
                rows.append(["Nguồn card Wi-Fi", POWER_NAME.get(v[0], str(v[0])), "Tối đa"])
            elif k == "bg":
                rows.append(["Tải ngầm", "Đang chạy" if v else "Không chạy", "Đã dừng"])
            elif k == "game":
                rows.append(["Ưu tiên game", "Tắt", "Bật"])
            elif k == "tx":
                rows.append(["Công suất phát", v[2], "Cao nhất"])
            elif k == "band":
                rows.append(["Băng tần", v[2], "Ưu tiên 5 GHz"])
            elif k == "awdl":
                rows.append(["AWDL", "Bật", "Tắt"])
        return {"dns": dns, "rows": rows}

PAGE = r'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><style>
body{margin:0;overflow:hidden;background:#0a1a38;color:#fff;font-family:'Segoe UI',-apple-system,sans-serif}
#app{position:fixed;width:1100px;height:700px;transform-origin:0 0;overflow:hidden;background:linear-gradient(#050d24,#1a4a7c 80%)}
#app>*{position:absolute;box-sizing:border-box}
h1{left:28px;top:18px;margin:0;font-size:31px;font-weight:900;text-shadow:0 3px 0 #1677b8}h1 b{color:#8fe3ff}
.os{top:22px;height:40px;border-radius:12px;border:1px solid #cfeaff66;background:#14305a;color:#8ba3c4;font-weight:700;display:flex;align-items:center;justify-content:center}
.os.me{background:linear-gradient(#fff,#8fd8ff);color:#06223d;box-shadow:0 3px 0 #2b7fb8}
.g{border:1px solid #cfeaff44;border-radius:20px;background:#ffffff12;box-shadow:0 4px 0 #0003}
.st{top:77px;height:70px;padding:9px 16px;font-size:12px;color:#c4dcf5}
.st b{display:block;font-size:26px;color:#7dffb5;white-space:nowrap}.st b.t{font-size:15px;color:#fff;margin-top:8px}
.card{width:250px;height:73px;display:flex;align-items:center;gap:14px;padding:0 16px;cursor:pointer;font-size:12px;color:#c4dcf5;text-align:left;font-family:inherit}
.card b{display:block;font-size:14px;color:#fff}.card i{width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;font:normal 24px 'Segoe UI Symbol','Segoe UI',sans-serif;color:#fff;box-shadow:0 5px 0 #0006,inset 0 2px 2px #fff8}
.card.off{opacity:.35}
button{cursor:pointer;font-family:inherit}button:active{translate:0 4px}button:disabled{cursor:wait}
#boost{left:400px;top:392px;width:300px;height:72px;border:0;border-radius:36px;font-size:27px;font-weight:900;color:#062038;background:linear-gradient(#fff,#6fd6ff 55%,#2bb0f0);box-shadow:0 8px 0 #0c5f93,0 0 28px #5fd4ff88}
#undo{left:430px;top:479px;width:240px;height:39px;border:2px solid #ffb3c7;border-radius:20px;background:#3a1730;color:#fff;font-weight:700;font-size:15px;box-shadow:0 5px 0 #7d1f43}
.panel{top:539px;height:138px;padding:9px 16px;overflow:auto;font-size:12px}
#chg{left:28px;width:570px;background:#10254acc}#chg h2{margin:0 0 6px;font-size:15px;color:#8fe3ff}
.row{display:grid;grid-template-columns:130px 1fr 1fr;line-height:22px;color:#8ea6c8}.row span:first-child{color:#dcebff}.row b{color:#7dffb5}
#cmd{left:613px;width:459px;background:#03080fee;border-radius:12px;font-family:Consolas,monospace;line-height:17px;white-space:pre-wrap}
.sn{width:4px;height:4px;border-radius:50%;background:#fff;opacity:.7;top:0;pointer-events:none;animation:fall linear infinite}
@keyframes fall{from{transform:translateY(-10px)}to{transform:translate(25px,710px)}}
.idle .sn{animation-play-state:paused}@media(prefers-reduced-motion:reduce){.sn{display:none}}
</style></head><body><div id="app">
<svg width="1100" height="700" style="left:0;top:0"><circle cx="930" cy="90" r="46" fill="#fff" opacity=".8"/>
<path d="M0 570 220 330 380 500 600 290 820 520 960 400 1100 540V700H0Z" fill="#173b66"/><path d="M0 620Q250 560 550 625T1100 610V700H0Z" fill="#cfe8fb"/>
<g fill="#0d2c45"><path id="p" d="M50 510 78 560H66L92 598H74L100 642H0L26 598H12L36 560H24Z"/><use href="#p" x="1005"/><use href="#p" x="72" y="28"/><use href="#p" x="935" y="28"/></g>
<ellipse cx="550" cy="345" rx="128" ry="28" fill="#8fc6ee"/><ellipse cx="550" cy="336" rx="128" ry="28" fill="#eef9ff"/><ellipse cx="550" cy="336" rx="96" ry="19" fill="none" stroke="#22d3ff" stroke-width="2"/>
<path d="M480 305 463 218M620 305 637 218M518 280V212M582 280V212" stroke="#2b3c5c" stroke-width="9" stroke-linecap="round"/>
<path d="M450 292 508 263H592L650 292 593 317H503Z" fill="#46597d"/><path d="M450 292 503 317V337L450 312Z" fill="#14213a"/><path d="M503 317H593V337H503Z" fill="#223454"/><path d="M593 317 650 292V312L593 337Z" fill="#0f1a30"/>
<g fill="#4dffb0"><circle cx="520" cy="327" r="3"/><circle cx="535" cy="327" r="3"/><circle cx="550" cy="327" r="3"/></g>
<g fill="none" stroke="#7fe9ff" stroke-width="4" stroke-linecap="round"><path d="M534 242q16-16 32 0"/><path d="M520 226q30-28 60 0"/><path d="M506 209q44-38 88 0"/></g></svg>
<h1>PHAN NHẤT DINH <b>X GTA5 WF</b></h1>
<div class="os" style="left:749px;width:70px">Win 7</div><div class="os" style="left:827px;width:79px">Win 8.1</div><div class="os" style="left:914px;width:77px">Win 10</div><div class="os" style="left:998px;width:74px">Win 11</div>
<div class="g st" style="left:28px;width:156px">Ping<b id="s0">--</b></div><div class="g st" style="left:196px;width:156px">Jitter<b id="s1" style="color:#8fe3ff">--</b></div><div class="g st" style="left:364px;width:156px">Mất gói<b id="s2">--</b></div><div class="g st" style="left:532px;width:156px">Sóng Wi-Fi<b id="s3" style="color:#ffe08a">--</b></div>
<div class="g st" style="left:700px;width:180px">Máy<b class="t" id="pc">--</b></div><div class="g st" style="left:892px;width:180px">DNS đang dùng<b class="t" id="dns">--</b></div>
<button id="boost">BOOST NGAY</button><button id="undo">↺ TRỞ VỀ BAN ĐẦU</button>
<div id="chg" class="g panel"></div><div id="cmd" class="g panel" role="status"></div></div>
<script>'''

JS = r"""
const $=id=>document.getElementById(id), app=$('app'), on=new Set(['game','bg','dns','power','band']);
const el=(tag,cls,text)=>{const e=document.createElement(tag);e.className=cls||'';if(text!=null)e.textContent=text;app.appendChild(e);return e};
[['game','🎮','#c58bff,#6a32d9','Chế độ Game','Ưu tiên FiveM, GTA5',28,218],
 ['bg','☁','#ffb36b,#e0571e','Chặn tải ngầm','Windows Update, BITS',28,306],
 ['dns','🌐','#6be9ff,#1673d6','DNS nhanh','Tự đo và chọn',28,394],
 ['power','⚡','#ffe27a,#d99000','Hiệu suất cao','Card Wi-Fi không ngủ',822,218],
 ['band','📶','#7dffb5,#0f9d6a','Ưu tiên 5 GHz','Khi router hỗ trợ',822,306],
 ['safe','🛡','#ff8fb1,#cc2f66','Sao lưu an toàn','Khôi phục 1 nút',822,394]
].forEach(([k,icon,color,name,sub,x,y])=>{
 if(OS==='macOS'){if(k==='game'){name='Tắt AWDL';sub='Giảm giật do AirDrop'}
  if(k==='bg'){name='Dừng Time Machine';sub='Bản sao lưu đang chạy'}
  if(k==='power'||k==='band'){sub='macOS tự quản lý';on.delete(k)}}
 const c=el('button','g card');c.style.cssText=`left:${x}px;top:${y}px`;
 c.innerHTML=`<i style="background:linear-gradient(145deg,${color})">${icon}</i><span><b>${name}</b>${sub}</span>`;
 if(OS==='macOS'&&(k==='power'||k==='band'))c.classList.add('off');
 else c.onclick=k==='safe'?()=>work('restore'):()=>{on.has(k)?on.delete(k):on.add(k);c.classList.toggle('off',!on.has(k))}});
for(let i=0;i<16;i++){const s=el('div','sn');s.style.left=(i*71+20)%1090+'px';s.style.animationDuration=(8+i%6)+'s';s.style.animationDelay=-i*1.3+'s'}
document.querySelectorAll('.os').forEach(b=>{if(OS==='macOS'&&b.textContent==='Win 11')b.textContent='macOS';b.classList.toggle('me',b.textContent===OS)});
$('pc').textContent=OS.replace('Win ','Windows ');
const print=t=>{$('cmd').append(t+'\n');$('cmd').scrollTop=1e6};
function table(rows){const box=$('chg');box.innerHTML=`<h2>ĐÃ CHỈNH SỬA · NÂNG CẤP (${rows.length})</h2>`;
 if(!rows.length)box.append('Chưa thay đổi gì. Bấm BOOST NGAY để tối ưu.');
 rows.forEach(([n,a,b])=>{const r=document.createElement('div');r.className='row';
  [['span',n],['span',a],['b','→ '+b]].forEach(([t,v])=>{const e=document.createElement(t);e.textContent=v;r.append(e)});box.append(r)})}
let ready=false,busy=false;
const lock=v=>{busy=v;$('boost').disabled=$('undo').disabled=v;$('boost').textContent=v?'ĐANG CHẠY...':'BOOST NGAY'};
async function refresh(){
 const [p,s,i]=await Promise.all([pywebview.api.ping(),pywebview.api.signal(),pywebview.api.info()]);
 p.forEach((v,n)=>$('s'+n).textContent=v);$('s3').textContent=s;$('dns').textContent=i.dns;table(i.rows);
 print(`> ping 1.1.1.1\nReply: time=${p[0]} | loss ${p[2]}`)}
async function work(name){if(!ready||busy)return;lock(true);
 try{print('> '+name+' ...');print(await(name==='boost'?pywebview.api.boost([...on]):pywebview.api.restore()));await refresh()}
 catch(e){print('✖ '+e)}lock(false)}
$('boost').onclick=()=>work('boost');$('undo').onclick=()=>work('restore');
async function start(){if(ready||!(window.pywebview&&pywebview.api&&pywebview.api.info))return;
 ready=true;clearInterval(timer);lock(true);try{await refresh();print('[✔] Sẵn sàng')}catch(e){print('✖ '+e)}lock(false)}
const timer=setInterval(start,100);table([]);print('Đang kết nối...');
// vào game (cửa sổ mất focus) thì dừng hiệu ứng để không tốn GPU
addEventListener('blur',()=>app.classList.add('idle'));addEventListener('focus',()=>app.classList.remove('idle'));
function fit(){const k=Math.min(innerWidth/1100,innerHeight/700);app.style.transform=`scale(${k})`;
 app.style.left=(innerWidth-1100*k)/2+'px';app.style.top=(innerHeight-700*k)/2+'px'}
addEventListener('resize',fit);fit();
"""

if __name__ == "__main__":
    if os.name == "nt" and not ctypes.windll.shell32.IsUserAnAdmin():
        args = None if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, args, None, 1)
        sys.exit()
    if os.name != "nt" and not MAC:
        sys.exit("Tool chỉ hỗ trợ Windows và macOS.")
    api = UiApi()
    html = PAGE + "const OS=" + json.dumps(api.windows()) + ";" + JS + "</script></body></html>"
    webview.create_window("PHAN NHẤT DINH X GTA5 WF", html=html, js_api=api, width=1120, height=745)
    webview.start()
