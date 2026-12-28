"""PHAN NHẤT DINH X GTA5 WF - tối ưu Wi-Fi cho Windows 10/11 và macOS.
Cài: pip install pywebview      Chạy: python pnd_wf.py"""
import ctypes, json, os, re, shlex, socket, subprocess, sys, time
from pathlib import Path
import webview

BACKUP = Path(os.getenv("APPDATA") or Path.home()) / "PhanNhatDinhWF" / "backup.json"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
POWER = "19cbb8fa-5279-450e-9fac-8a3d5fedd0c1 12bbebe6-58d6-4636-95bb-3217ef867c1a"

def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="ignore", creationflags=NOWIN)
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
        BACKUP.parent.mkdir(exist_ok=True)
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

class Api:
    def windows(self):
        return "Win 11" if sys.getwindowsversion().build >= 22000 else "Win 10"

    def stats(self):
        out = subprocess.run(["ping", "-n", "10", "1.1.1.1"], capture_output=True, text=True,
                             errors="ignore", creationflags=NOWIN).stdout
        t = [int(x) for x in re.findall(r"[=<](\d+)ms", out)]
        wl = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True,
                            text=True, errors="ignore", creationflags=NOWIN).stdout
        sig = re.search(r":\s*(\d+)%", wl)
        jit = sum(abs(a - b) for a, b in zip(t, t[1:])) / max(len(t) - 1, 1)
        return [f"{round(sum(t)/len(t))} ms" if t else "--",
                f"{round(jit)} ms" if t else "--",
                f"{(10-len(t))*10} %", f"{sig[1]} %" if sig else "--"]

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

PAGE = r'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Exo:wght@700;800&family=Inter:wght@400;700&display=swap" rel="stylesheet"><style>body{margin:0}.s{position:absolute;inset:0;pointer-events:none;overflow:hidden}.s i{position:absolute;border-radius:50%;background:#fff;opacity:.8;animation:fall linear infinite}@keyframes fall{from{transform:translate(0,-700px)}to{transform:translate(30px,700px)}}.f{animation:float 4s ease-in-out infinite}@keyframes float{50%{transform:translateY(-10px)}}.w path{animation:pulse 1.8s infinite}.w path:nth-child(2){animation-delay:.2s}.w path:nth-child(3){animation-delay:.4s}@keyframes pulse{50%{opacity:.25}}.b:hover{filter:brightness(1.1)}.b:active{transform:translateY(6px)}@media (prefers-reduced-motion:reduce){*{animation:none!important}}body{overflow:hidden}</style></head><body>
<div style="width:1100px;height:700px;position:relative;overflow:hidden;background:linear-gradient(#050d24,#15447a 75%);color:#fff;font-family:Inter,sans-serif"><svg aria-hidden="true" width="1100" height="700" style="position:absolute;inset:0"><circle cx="930" cy="90" r="46" fill="#f4fbff" opacity=".9"/><path d="M0 560 220 330 380 500 600 290 820 520 960 400 1100 540V700H0Z" fill="#173b66"/><path d="M220 330 262 375 232 368 215 386 190 362ZM600 290 650 340 618 332 598 356 565 327Z" fill="#dff1ff"/><path d="M0 620Q250 560 550 625T1100 610V700H0Z" fill="#cfe8fb"/><g transform="translate(50 610) scale(1.1)"><path d="M0-90 26-48H12L36-12H18L44 30H-44L-18-12H-36L-12-48H-26Z" fill="#0d2c45"/><path d="M0-90 16-64 6-68 0-60-8-69-16-64Z" fill="#e8f6ff"/></g><g transform="translate(120 630) scale(0.7)"><path d="M0-90 26-48H12L36-12H18L44 30H-44L-18-12H-36L-12-48H-26Z" fill="#0d2c45"/><path d="M0-90 16-64 6-68 0-60-8-69-16-64Z" fill="#e8f6ff"/></g><g transform="translate(1055 600) scale(1.2)"><path d="M0-90 26-48H12L36-12H18L44 30H-44L-18-12H-36L-12-48H-26Z" fill="#0d2c45"/><path d="M0-90 16-64 6-68 0-60-8-69-16-64Z" fill="#e8f6ff"/></g><g transform="translate(985 630) scale(0.75)"><path d="M0-90 26-48H12L36-12H18L44 30H-44L-18-12H-36L-12-48H-26Z" fill="#0d2c45"/><path d="M0-90 16-64 6-68 0-60-8-69-16-64Z" fill="#e8f6ff"/></g></svg>
<div style="position:absolute;inset:0;padding:22px 28px;box-sizing:border-box;display:flex;flex-direction:column;gap:14px">
<header style="display:flex;justify-content:space-between;align-items:center"><h1 style="margin:0;font:800 30px Exo,sans-serif;text-shadow:0 3px 0 #1677b8,0 8px 20px #000">PHAN NHẤT DINH <span style="color:#8fe3ff">X GTA5 WF</span></h1><div style="display:flex;gap:8px"><button style="height:40px;padding:0 16px;border-radius:12px;font:700 13px Inter,sans-serif;border:1px solid #cfeaff66;color:#eaf6ff;background:#14305a;box-shadow:0 4px 0 #071326">Win 7</button><button style="height:40px;padding:0 16px;border-radius:12px;font:700 13px Inter,sans-serif;border:1px solid #cfeaff66;color:#eaf6ff;background:#14305a;box-shadow:0 4px 0 #071326">Win 8.1</button><button style="height:40px;padding:0 16px;border-radius:12px;font:700 13px Inter,sans-serif;border:1px solid #cfeaff66;color:#eaf6ff;background:#14305a;box-shadow:0 4px 0 #071326">Win 10</button><button style="height:40px;padding:0 16px;border-radius:12px;font:700 13px Inter,sans-serif;border:1px solid #cfeaff66;color:#06223d;background:linear-gradient(#fff,#8fd8ff);box-shadow:0 4px 0 #2b7fb8">Win 11</button></div></header>
<div style="display:flex;gap:12px"><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;flex:1;padding:10px 16px"><div style="font-size:12px;color:#c4dcf5">Ping (minh họa)</div><div style="font:700 26px Exo,sans-serif;color:#7dffb5">24 ms</div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;flex:1;padding:10px 16px"><div style="font-size:12px;color:#c4dcf5">Jitter</div><div style="font:700 26px Exo,sans-serif;color:#8fe3ff">3 ms</div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;flex:1;padding:10px 16px"><div style="font-size:12px;color:#c4dcf5">Mất gói</div><div style="font:700 26px Exo,sans-serif;color:#7dffb5">0 %</div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;flex:1;padding:10px 16px"><div style="font-size:12px;color:#c4dcf5">Sóng Wi-Fi</div><div style="font:700 26px Exo,sans-serif;color:#ffe08a">82 %</div></div></div>
<div style="flex:1;display:flex;gap:20px">
<div style="width:250px;display:flex;flex-direction:column;justify-content:center;gap:14px"><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#c58bff,#6a32d9);box-shadow:0 6px 0 #0006,0 10px 18px #6a32d966,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9h12a4 4 0 0 1 3 7c-1 2-3 1-5-1H8c-2 2-4 3-5 1a4 4 0 0 1 3-7zM8 11v3M6.5 12.5h3M16 12h.1"/></svg></span><div><div style="font-weight:700;font-size:14px">Chế độ Game</div><div style="font-size:12px;color:#c4dcf5">Ưu tiên FiveM, GTA5</div></div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#ffb36b,#e0571e);box-shadow:0 6px 0 #0006,0 10px 18px #e0571e66,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 18a5 5 0 0 1 0-10 6 6 0 0 1 11 2 4 4 0 0 1 0 8zM10 11v4M14 11v4"/></svg></span><div><div style="font-weight:700;font-size:14px">Chặn tải ngầm</div><div style="font-size:12px;color:#c4dcf5">Update, OneDrive</div></div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#6be9ff,#1673d6);box-shadow:0 6px 0 #0006,0 10px 18px #1673d666,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg></span><div><div style="font-weight:700;font-size:14px">DNS nhanh</div><div style="font-size:12px;color:#c4dcf5">Tự đo và chọn</div></div></div></div>
<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px"><svg role="img" aria-label="Router Wi-Fi 3D trên bệ tuyết" width="420" height="300" viewBox="0 0 420 300"><defs><linearGradient id="t" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6d86ad"/><stop offset="1" stop-color="#1b2942"/></linearGradient></defs>
<ellipse cx="210" cy="250" rx="180" ry="38" fill="#8fc6ee"/><ellipse cx="210" cy="238" rx="180" ry="38" fill="#eef9ff"/><ellipse cx="210" cy="238" rx="135" ry="26" fill="none" stroke="#22d3ff" stroke-width="3"/>
<g class="f"><g stroke="#2b3c5c" stroke-width="12" stroke-linecap="round"><path d="M112 165 88 72M308 165 332 72M165 145V62M255 145V62"/></g>
<path d="M70 175 150 135H275L350 175 270 210H145Z" fill="url(#t)"/><path d="M70 175 145 210V238L70 200Z" fill="#14213a"/><path d="M145 210H270V238H145Z" fill="#223454"/><path d="M270 210 350 175V200L270 238Z" fill="#0f1a30"/>
<g fill="#4dffb0"><circle cx="170" cy="224" r="4"/><circle cx="190" cy="224" r="4"/><circle cx="210" cy="224" r="4"/></g><path d="M215 224h40" stroke="#22d3ff" stroke-width="4"/>
<g class="w" fill="none" stroke="#7fe9ff" stroke-width="6" stroke-linecap="round"><path d="M188 105q22-20 44 0"/><path d="M168 82q42-38 84 0"/><path d="M148 59q62-56 124 0"/></g></g></svg>
<button class="b" style="width:300px;height:72px;border:0;border-radius:36px;font:800 26px Exo,sans-serif;color:#062038;background:linear-gradient(#fff,#6fd6ff 55%,#2bb0f0);box-shadow:0 9px 0 #0c5f93,0 0 45px #5fd4ff">BOOST NGAY</button></div>
<div style="width:250px;display:flex;flex-direction:column;justify-content:center;gap:14px"><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#ffe27a,#d99000);box-shadow:0 6px 0 #0006,0 10px 18px #d9900066,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2 4 14h7l-1 8 10-13h-7z"/></svg></span><div><div style="font-weight:700;font-size:14px">Hiệu suất cao</div><div style="font-size:12px;color:#c4dcf5">Card Wi-Fi không ngủ</div></div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#7dffb5,#0f9d6a);box-shadow:0 6px 0 #0006,0 10px 18px #0f9d6a66,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20v-4M9 20v-8M14 20V8M19 20V4"/></svg></span><div><div style="font-weight:700;font-size:14px">Ưu tiên 5 GHz</div><div style="font-size:12px;color:#c4dcf5">Khi router hỗ trợ</div></div></div><div style="background:linear-gradient(160deg,#ffffff24,#ffffff0a);border:1px solid #cfeaff55;backdrop-filter:blur(10px);box-shadow:0 18px 40px #0008,inset 0 1px 0 #fff6;box-sizing:border-box;border-radius:20px;padding:12px 16px;display:flex;gap:14px;align-items:center"><span style="width:48px;height:48px;flex:none;border-radius:15px;display:flex;align-items:center;justify-content:center;background:linear-gradient(145deg,#ff8fb1,#cc2f66);box-shadow:0 6px 0 #0006,0 10px 18px #cc2f6666,inset 0 2px 2px #fff9"><svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 4 6v6c0 5 4 8 8 9 4-1 8-4 8-9V6zM9 12l2 2 4-4"/></svg></span><div><div style="font-weight:700;font-size:14px">Sao lưu an toàn</div><div style="font-size:12px;color:#c4dcf5">Khôi phục 1 nút</div></div></div></div>
</div></div><div aria-hidden="true" class="s"><i style="left:663px;width:3px;height:3px;top:404px;animation-duration:6s;animation-delay:-1s"></i><i style="left:192px;width:4px;height:4px;top:596px;animation-duration:6s;animation-delay:-8s"></i><i style="left:439px;width:2px;height:2px;top:88px;animation-duration:12s;animation-delay:-6s"></i><i style="left:143px;width:3px;height:3px;top:92px;animation-duration:14s;animation-delay:-6s"></i><i style="left:121px;width:2px;height:2px;top:228px;animation-duration:6s;animation-delay:-9s"></i><i style="left:812px;width:2px;height:2px;top:226px;animation-duration:6s;animation-delay:-8s"></i><i style="left:272px;width:4px;height:4px;top:429px;animation-duration:8s;animation-delay:-8s"></i><i style="left:241px;width:4px;height:4px;top:573px;animation-duration:8s;animation-delay:-1s"></i><i style="left:384px;width:4px;height:4px;top:99px;animation-duration:14s;animation-delay:-11s"></i><i style="left:128px;width:2px;height:2px;top:633px;animation-duration:9s;animation-delay:-7s"></i><i style="left:1088px;width:6px;height:6px;top:321px;animation-duration:13s;animation-delay:-9s"></i><i style="left:928px;width:4px;height:4px;top:306px;animation-duration:9s;animation-delay:-12s"></i><i style="left:368px;width:3px;height:3px;top:83px;animation-duration:10s;animation-delay:-8s"></i><i style="left:1013px;width:4px;height:4px;top:459px;animation-duration:10s;animation-delay:-9s"></i><i style="left:149px;width:2px;height:2px;top:524px;animation-duration:12s;animation-delay:-2s"></i><i style="left:700px;width:3px;height:3px;top:500px;animation-duration:12s;animation-delay:-0s"></i><i style="left:158px;width:4px;height:4px;top:348px;animation-duration:11s;animation-delay:-9s"></i><i style="left:1017px;width:6px;height:6px;top:70px;animation-duration:7s;animation-delay:-4s"></i><i style="left:970px;width:2px;height:2px;top:62px;animation-duration:10s;animation-delay:-10s"></i><i style="left:912px;width:4px;height:4px;top:395px;animation-duration:11s;animation-delay:-0s"></i><i style="left:945px;width:4px;height:4px;top:172px;animation-duration:7s;animation-delay:-7s"></i><i style="left:120px;width:3px;height:3px;top:294px;animation-duration:8s;animation-delay:-11s"></i><i style="left:507px;width:6px;height:6px;top:400px;animation-duration:13s;animation-delay:-1s"></i><i style="left:340px;width:6px;height:6px;top:411px;animation-duration:14s;animation-delay:-4s"></i><i style="left:280px;width:6px;height:6px;top:563px;animation-duration:10s;animation-delay:-11s"></i><i style="left:850px;width:4px;height:4px;top:389px;animation-duration:9s;animation-delay:-2s"></i><i style="left:169px;width:3px;height:3px;top:154px;animation-duration:9s;animation-delay:-10s"></i><i style="left:477px;width:2px;height:2px;top:496px;animation-duration:8s;animation-delay:-4s"></i><i style="left:577px;width:2px;height:2px;top:149px;animation-duration:12s;animation-delay:-8s"></i><i style="left:756px;width:4px;height:4px;top:128px;animation-duration:14s;animation-delay:-9s"></i><i style="left:110px;width:6px;height:6px;top:572px;animation-duration:12s;animation-delay:-6s"></i><i style="left:817px;width:6px;height:6px;top:106px;animation-duration:13s;animation-delay:-10s"></i><i style="left:820px;width:2px;height:2px;top:195px;animation-duration:7s;animation-delay:-3s"></i><i style="left:902px;width:3px;height:3px;top:112px;animation-duration:11s;animation-delay:-9s"></i><i style="left:107px;width:2px;height:2px;top:0px;animation-duration:8s;animation-delay:-8s"></i><i style="left:207px;width:4px;height:4px;top:628px;animation-duration:6s;animation-delay:-1s"></i><i style="left:425px;width:6px;height:6px;top:152px;animation-duration:10s;animation-delay:-5s"></i><i style="left:745px;width:6px;height:6px;top:125px;animation-duration:7s;animation-delay:-7s"></i><i style="left:954px;width:6px;height:6px;top:495px;animation-duration:10s;animation-delay:-1s"></i><i style="left:295px;width:2px;height:2px;top:350px;animation-duration:10s;animation-delay:-7s"></i><i style="left:330px;width:2px;height:2px;top:210px;animation-duration:14s;animation-delay:-5s"></i><i style="left:300px;width:2px;height:2px;top:540px;animation-duration:10s;animation-delay:-10s"></i><i style="left:186px;width:4px;height:4px;top:530px;animation-duration:11s;animation-delay:-2s"></i><i style="left:728px;width:3px;height:3px;top:545px;animation-duration:14s;animation-delay:-12s"></i><i style="left:1029px;width:4px;height:4px;top:651px;animation-duration:9s;animation-delay:-9s"></i><i style="left:399px;width:3px;height:3px;top:410px;animation-duration:9s;animation-delay:-3s"></i><i style="left:1060px;width:6px;height:6px;top:364px;animation-duration:6s;animation-delay:-0s"></i><i style="left:572px;width:6px;height:6px;top:265px;animation-duration:9s;animation-delay:-11s"></i><i style="left:705px;width:6px;height:6px;top:357px;animation-duration:11s;animation-delay:-1s"></i><i style="left:451px;width:2px;height:2px;top:232px;animation-duration:13s;animation-delay:-3s"></i><i style="left:691px;width:3px;height:3px;top:494px;animation-duration:6s;animation-delay:-7s"></i><i style="left:704px;width:2px;height:2px;top:676px;animation-duration:7s;animation-delay:-6s"></i><i style="left:408px;width:6px;height:6px;top:182px;animation-duration:12s;animation-delay:-12s"></i><i style="left:680px;width:2px;height:2px;top:405px;animation-duration:13s;animation-delay:-6s"></i><i style="left:173px;width:3px;height:3px;top:174px;animation-duration:8s;animation-delay:-0s"></i><i style="left:309px;width:6px;height:6px;top:671px;animation-duration:8s;animation-delay:-9s"></i><i style="left:971px;width:4px;height:4px;top:159px;animation-duration:14s;animation-delay:-8s"></i><i style="left:268px;width:2px;height:2px;top:14px;animation-duration:7s;animation-delay:-8s"></i><i style="left:285px;width:6px;height:6px;top:199px;animation-duration:9s;animation-delay:-0s"></i><i style="left:515px;width:3px;height:3px;top:299px;animation-duration:14s;animation-delay:-3s"></i></div></div><pre id="log" role="status" style="position:fixed;left:50%;bottom:4px;transform:translateX(-50%);margin:0;padding:6px 14px;background:#061226dd;color:#eaf6ff;border-radius:10px;font:12px Consolas,monospace"></pre><style>pre:empty{display:none}</style><script>'''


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

    def stats(self):
        t = [float(x) for x in re.findall(r"time=([\d.]+) ms", sh("ping", "-c", "10", "1.1.1.1"))]
        sig = re.search(r"Signal / Noise: (-\d+) dBm", sh("system_profiler", "SPAirPortDataType"))
        jit = sum(abs(a - b) for a, b in zip(t, t[1:])) / max(len(t) - 1, 1)
        return [f"{round(sum(t)/len(t))} ms" if t else "--",
                f"{round(jit)} ms" if t else "--",
                f"{(10-len(t))*10} %", f"{sig[1]} dBm" if sig else "--"]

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

JS = """
const all=[...document.querySelectorAll('div')];
const cards=all.filter(d=>d.style.padding==='12px 16px');
const stats=all.filter(d=>d.style.padding==='10px 16px');
const boost=document.querySelector('.b'), log=document.getElementById('log');
const keys=['game','bg','dns','power','band'], on=new Set(keys);
stats[0].firstElementChild.textContent='Ping';
stats.forEach(s=>s.lastElementChild.textContent='--');
cards.forEach((c,i)=>{c.style.cursor='pointer';c.tabIndex=0;
 c.onkeydown=e=>{if(e.key==='Enter')c.click()};
 if(i<5)c.onclick=()=>{const k=keys[i];on.has(k)?on.delete(k):on.add(k);c.style.opacity=on.has(k)?1:.4};
 else{c.querySelectorAll('div')[1].textContent='Khôi phục gốc';c.onclick=()=>work(()=>pywebview.api.restore())}});
let busy=false;
async function refresh(){(await pywebview.api.stats()).forEach((v,i)=>stats[i].lastElementChild.textContent=v)}
async function work(fn){if(busy)return;busy=true;boost.textContent='ĐANG CHẠY...';
 try{log.textContent=await fn();await refresh()}catch(e){log.textContent='✖ '+e}
 boost.textContent='BOOST NGAY';busy=false}
boost.onclick=()=>work(()=>pywebview.api.boost([...on]));
// Đổi nhãn ngay theo hệ điều hành, không chờ Python
const isMac=/Mac/.test(navigator.platform);
function header(w){document.querySelectorAll('header button').forEach(b=>{if(w==='macOS'&&b.textContent==='Win 11')b.textContent='macOS';
 const me=b.textContent===w;b.disabled=true;
 b.style.background=me?'linear-gradient(#fff,#8fd8ff)':'#14305a';b.style.color=me?'#06223d':'#8ba3c4'})}
if(isMac){header('macOS');
 const set=(i,t,s)=>{const d=cards[i].querySelectorAll('div');d[1].textContent=t;d[2].textContent=s};
 set(0,'Tắt AWDL','Giảm giật do AirDrop');set(1,'Dừng Time Machine','Bản sao lưu đang chạy');
 [3,4].forEach(i=>{on.delete(keys[i]);cards[i].onclick=null;cards[i].style.opacity=.35;cards[i].querySelectorAll('div')[2].textContent='macOS tự quản lý'})}
// Chờ cầu nối Python (không phụ thuộc vào sự kiện pywebviewready)
let tries=0;
log.textContent='Đang kết nối...';
const timer=setInterval(async()=>{
 if(!(window.pywebview&&pywebview.api&&pywebview.api.stats)){
  if(++tries===50)log.textContent='✖ Không kết nối được Python. Hãy đóng app và chạy lại.';return}
 clearInterval(timer);
 try{header(await pywebview.api.windows());log.textContent='Đang đo mạng, chờ khoảng 15 giây...';
  await refresh();log.textContent='✔ Sẵn sàng'}catch(e){log.textContent='✖ '+e}
},200);
"""

# Tự co giãn giao diện theo cỡ cửa sổ
JS += """
document.body.style.background='#050d24';
const root=document.body.firstElementChild;
function fit(){const k=Math.min(innerWidth/1100,innerHeight/700);
 root.style.position='fixed';root.style.transformOrigin='0 0';root.style.transform=`scale(${k})`;
 root.style.left=(innerWidth-1100*k)/2+'px';root.style.top=(innerHeight-700*k)/2+'px'}
addEventListener('resize',fit);fit();
"""

HTML = PAGE + JS + "</script></body></html>"

if __name__ == "__main__":
    if sys.platform == "darwin":
        api = MacApi()
    elif os.name == "nt":
        if not ctypes.windll.shell32.IsUserAnAdmin():
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable,
                                                f'"{os.path.abspath(__file__)}"', None, 1)
            sys.exit()
        api = Api()
    else:
        sys.exit("Tool chỉ hỗ trợ Windows và macOS.")
    webview.create_window("PHAN NHẤT DINH X GTA5 WF", html=HTML, js_api=api, width=1120, height=745)
    webview.start()
