# tiny-self-hosted-status

A 1-file status page + uptime monitor. No Flask — just Python's stdlib `http.server`.

## Run
```
python3 status.py --port 8000 --targets example.com:443,1.1.1.1:53
```
Then open `http://<your-ip>:8000`. Put it behind your VPN or a reverse proxy.

## Endpoints
- `GET /` → HTML dashboard (host uptime/mem/disk + per-target UP/DOWN + latency)
- `GET /api/status` → JSON `{host, checks:[...], targets:[...]}`

## Notes
- Polls every 15s. History is in-memory (restart clears it — by design, tiny).
- Stdlib only.

## ☕ Support
Free and open. If it saved you time: https://www.paypal.com/paypalme/ddotson321
