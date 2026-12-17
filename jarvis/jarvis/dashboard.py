"""Safety-buddy dashboard: a small web page served by the Jetson over its Wi-Fi hotspot.

The buddy (SAFETY.md section 3) sees what the wearer's HUD shows - CO2, suit temperature, battery,
faceplate state, alerts - and has one control: EMERGENCY (faceplate open, pods down, fans full).
Nothing else can be commanded from the network; that is deliberate.

Access needs the session token printed at start-up (and shown in the console as a URL). The
server only binds to the address given in config (default: the hotspot interface address).

Threading: the HTTP server runs on its own thread. The assistant loop publishes an immutable
snapshot each tick (`publish`) and drains emergency requests (`take_requests`); the web thread
never touches suit state or the hub directly.
"""
from __future__ import annotations

import hmac
import json
import queue
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Suit buddy</title>
<style>
:root{color-scheme:dark;--bg:#0d0f14;--ink:#e8eaee;--mute:#9aa3b2;--ok:#3fd4a0;--warn:#ffc83c;--crit:#ff4d4d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.4 system-ui,sans-serif;padding:16px}
h1{font-size:22px;margin:0 0 12px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.t{background:#161a22;border-radius:10px;padding:12px}.t b{display:block;font-size:30px}.t span{color:var(--mute);font-size:14px}
.alerts div{padding:10px 12px;border-radius:8px;margin:8px 0;background:#2a2410;color:var(--warn)}
.alerts .critical{background:#3a1212;color:var(--crit);font-weight:600}
button{width:100%;margin-top:16px;padding:22px;font-size:22px;font-weight:700;border:0;border-radius:12px;background:var(--crit);color:#fff}
#age{color:var(--mute);font-size:14px;margin-top:10px}.stale{color:var(--crit)!important}
</style></head><body><h1>Suit buddy view</h1>
<div class="grid" id="tiles"></div><div class="alerts" id="alerts"></div>
<button id="em">EMERGENCY: OPEN FACEPLATE</button><div id="age"></div>
<script>
const k=new URLSearchParams(location.search).get('k')||'';
const T=[['co2','Helmet CO2','ppm'],['t_int','Suit inside','°C'],['battery','Lowest bank','%'],['runtime','Runtime left','h'],['face','Faceplate',''],['session','Session','min'],['preflight','Preflight','']];
let last=0;
async function poll(){try{const r=await fetch('/api/state?k='+encodeURIComponent(k));if(r.ok){const s=await r.json();last=Date.now();
document.getElementById('tiles').innerHTML=T.map(([id,l,u])=>`<div class="t"><b>${s[id]??'--'}</b><span>${l} ${u}</span></div>`).join('');
const a=document.getElementById('alerts');a.textContent='';for(const x of s.alerts){const d=document.createElement('div');d.className=x.level;d.textContent=x.message;a.appendChild(d)}}}catch(e){}
const ag=document.getElementById('age'),sec=last?Math.round((Date.now()-last)/1000):null;ag.textContent=sec===null?'connecting...':sec>3?`NO DATA FOR ${sec} s - check on the wearer directly`:'live';ag.className=sec===null||sec>3?'stale':''}
setInterval(poll,1000);poll();
document.getElementById('em').onclick=async()=>{const r=await fetch('/api/emergency?k='+encodeURIComponent(k),{method:'POST'});
document.getElementById('em').textContent=r.ok?'SENT - faceplate opening':'FAILED - use the manual release'};
</script></body></html>"""


class Dashboard:
    def __init__(self, host: str = "0.0.0.0", port: int = 8080, token: str | None = None):
        self.host, self.port = host, port
        self.token = token or secrets.token_urlsafe(9)
        self._snap = json.dumps({"alerts": []}).encode()
        self._req: queue.Queue[str] = queue.Queue()
        self._srv: ThreadingHTTPServer | None = None

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}/?k={self.token}"

    # ---- called from the assistant loop
    def publish(self, snap: dict) -> None:
        self._snap = json.dumps(snap).encode()        # atomic reference swap

    def take_requests(self) -> list[str]:
        out = []
        while True:
            try:
                out.append(self._req.get_nowait())
            except queue.Empty:
                return out

    # ---- server
    def start(self):
        dash = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _authed(self) -> bool:
                k = parse_qs(urlparse(self.path).query).get("k", [""])[0]
                return hmac.compare_digest(k, dash.token)

            def _send(self, code: int, body: bytes, ctype: str = "application/json"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                p = urlparse(self.path).path
                if p == "/":
                    self._send(200, PAGE.encode(), "text/html; charset=utf-8")
                elif p == "/api/state" and self._authed():
                    self._send(200, dash._snap)
                else:
                    self._send(403 if p.startswith("/api") else 404, b"{}")

            def do_POST(self):
                if urlparse(self.path).path == "/api/emergency" and self._authed():
                    dash._req.put("emergency")
                    self._send(200, b'{"ok":1}')
                else:
                    self._send(403, b"{}")

        self._srv = ThreadingHTTPServer((self.host, self.port), H)
        self.port = self._srv.server_address[1]
        threading.Thread(target=self._srv.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self._srv:
            self._srv.shutdown()
            self._srv.server_close()


def snapshot(asst) -> dict:
    """Plain-JSON view of the suit for the buddy page."""
    s, e = asst.state, asst.energy
    alerts, _ = asst.safety.evaluate()
    hrs = [b.hours_left for b in e.banks.values() if b.hours_left is not None]
    co2, t_int = s.get("HELMET", "co2"), s.get("CHEST", "t_int")
    return {
        "co2": None if co2 is None else round(co2),
        "t_int": None if t_int is None else round(t_int, 1),
        "battery": round(e.lowest_pct),
        "runtime": round(min(hrs), 1) if hrs else None,
        "face": s.faceplate,
        "session": round((asst.clock() - asst.safety.session_start) / 60),
        "estop": s.estop,
        "preflight": asst.preflight.status() if getattr(asst, "preflight", None) else "not run",
        "alerts": [{"level": a.level, "message": a.message} for a in alerts],
        "t": time.time(),
    }
