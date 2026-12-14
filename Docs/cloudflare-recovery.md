# Phone QR recovery (Demo_V4)

Run `docker compose up -d --build`. No separate Cloudflare account or local HTTPS certificate is needed for the default Quick Tunnel mode. Open http://localhost:5173 and choose Phone QR. Use cellular data on the phone to test cross-network uploads.

The tunnel process is reused while it is running. If it exits, the supervisor waits 30, 60, 120, 240, then 300 seconds between attempts. A run lasting at least ten minutes resets the delay. The browser independently checks readiness and regenerates the QR session when a tunnel URL changes; re-scan the new QR if this happens. The Check connection again button checks status without restarting the tunnel. Do not repeatedly restart cloudflared to clear rate limits.

Diagnostics: `docker compose ps`, `docker compose logs --tail=80 cloudflared`, and http://localhost:5173/api/public-url. Quick Tunnels are best-effort and cannot guarantee availability; network policy and provider limits can prevent them from connecting. The existing DECKFLOW_PUBLIC_URL override remains available. Use only non-sensitive demonstration card photos. The existing public gateway is not a production-authenticated service. Stop the stack when finished.
