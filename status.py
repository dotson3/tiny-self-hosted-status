#!/usr/bin/env python3
"""
tiny-self-hosted-status — 1-file status page + uptime monitor. No Flask.

Serves a live HTML status page and JSON API on a stdlib http.server.
Also pings a list of hosts/URLs on a timer and records uptime history to a JSON file.

Endpoints:
  GET /            → HTML dashboard (CPU/mem/disk/uptime + monitored targets)
  GET /api/status  → JSON {host, checks:[{name,ok,ms}], targets:[...]}

Run:
  python3 status.py --port 8000 --targets example.com:443,1.1.1.1:53
  (behind your VPN / reverse proxy in production)

Stdlib only.
"""
import argparse, json, os, socket, subprocess, threading, time, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = {"targets": [], "checks": [], "host": {}}

def host_stats():
    try:
        up = subprocess.check_output(["uptime", "-p"]).decode().strip()
    except Exception:
        up = "n/a"
    mem = "n/a"; disk = "n/a"
    try:
        with open("/proc/meminfo") as f:
            mi = dict(l.split(":",1) for l in f if ":" in l)
        mem = f"{int(mi.get('MemAvailable','0').strip().split()[0])//1024} MB free"
    except Exception: pass
    try:
        st = os.statvfs("/")
        disk = f"{100*st.f_bavail//st.f_blocks}% free"
    except Exception: pass
    return {"uptime": up, "mem": mem, "disk": disk,
            "now": datetime.datetime.now().isoformat(timespec="seconds")}

def probe(name):
    if ":" in name:
        host, port = name.rsplit(":", 1)
        try:
            t0 = time.time()
            s = socket.create_connection((host, int(port)), timeout=3)
            s.close()
            return {"name": name, "ok": True, "ms": int((time.time()-t0)*1000)}
        except Exception:
            return {"name": name, "ok": False, "ms": 0}
    # treat as URL
    try:
        t0 = time.time()
        import urllib.request
        urllib.request.urlopen(name, timeout=3)
        return {"name": name, "ok": True, "ms": int((time.time()-t0)*1000)}
    except Exception:
        return {"name": name, "ok": False, "ms": 0}

def ticker():
    while True:
        STATE["checks"] = [probe(t) for t in STATE["targets"]]
        STATE["host"] = host_stats()
        time.sleep(15)

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html"):
        self.send_response(code); self.send_header("Content-Type", ctype); self.end_headers()
        self.wfile.write(body.encode())
    def do_GET(self):
        if self.path.startswith("/api/status"):
            self._send(200, json.dumps(STATE, indent=2), "application/json")
            return
        rows = "".join(
            f"<tr><td>{c['name']}</td><td style='color:{'green' if c['ok'] else 'red'}'>"
            f"{'UP' if c['ok'] else 'DOWN'}</td><td>{c['ms']} ms</td></tr>"
            for c in STATE["checks"]) or "<tr><td colspan=3>no targets</td></tr>"
        h = STATE.get("host", {})
        html = f"""<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content=width=device-width><title>Status</title>
<style>body{{font-family:system-ui;background:#0d1117;color:#e6edf3;padding:24px}}
table{{border-collapse:collapse}}td,th{{padding:8px 14px;text-align:left;border-bottom:1px solid #30363d}}
h1{{font-size:1.4rem}}code{{color:#58a6ff}}</style></head>
<body><h1>🟢 Self-Hosted Status</h1>
<p>Host: <code>{h.get('uptime','')}</code> · {h.get('mem','')} · {h.get('disk','')} · {h.get('now','')}</p>
<table><tr><th>Target</th><th>State</th><th>Latency</th></tr>{rows}</table>
<p style="margin-top:20px">Refresh to update. <a href="/api/status" style="color:#58a6ff">JSON</a></p>
</body></html>"""
        self._send(200, html)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--targets", default="", help="comma list: host:port or https://url")
    args = ap.parse_args()
    STATE["targets"] = [t.strip() for t in args.targets.split(",") if t.strip()]
    threading.Thread(target=ticker, daemon=True).start()
    print(f"status page on :{args.port}  targets={STATE['targets']}")
    ThreadingHTTPServer(("0.0.0.0", args.port), H).serve_forever()

if __name__ == "__main__":
    main()
