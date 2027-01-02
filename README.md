# 🎅 Santa Check-in Secretary 🧶

Fly.io Hack-mas entry (Ugly Sweater Award hopeful): a deliberately garish
2000s greeting-card personal agent. Tell Santa your wish; he searches the web
for small cash contests & free API treats and writes your official Wish List.

- **Runs on:** a Fly.io Sprite (`santa-checkin-secretary`), Python stdlib only, no dependencies.
- **Connector:** Tavily MCP via Sprites connectors. The Sprite calls the
  connector gateway (`http://sprite.internal/v1/gateway/tavily_mcp/<id>/mcp`)
  with MCP JSON-RPC (`initialize` → `tools/call` `tavily_search`); credentials
  stay in the gateway, never on the Sprite. Find/refresh the gateway URL with
  `fly sprites connectors find tavily --json` and set `TAVILY_MCP_URL` if it changes.
- **Cost:** $1 welcome credit, no card. The Sprite idles/pauses when unused.
- **Live demo:** https://santa-checkin-secretary.onrender.com — Mirror demo (original Sprite trial credit exhausted; free tier may take ~50s to wake on first open).
- **Launch post:** https://x.com/Lier60464716/status/2136671251406176369

## Run locally
```sh
PORT=8080 python3 app.py   # search needs the Sprite connector gateway
```

## Deploy to the Sprite
```sh
fly sprites file -s santa-checkin-secretary upload app.py /home/sprite/app.py
fly sprites services register -s santa-checkin-secretary http --port 8080 -- python3 /home/sprite/app.py
```

## Push to GitHub (manual, by owner)
```sh
cd santa-checkin-secretary
gh repo create santa-checkin-secretary --public --source . --push
# or: create an empty repo on github.com, then
git remote add origin https://github.com/<you>/santa-checkin-secretary.git
git push -u origin main
```

## v2 (prize-polish)
- Agent loop: plans 3 search prongs per wish, dedupes, scores leads
  Nice/Naughty (prize/free/AI-allowed vs entry-fee/card/deposit=coal),
  extracts prize amounts, returns a mission log + ranked Wish List.
- Persistent filing cabinet on the Sprite (`/home/sprite/wishlist.json`):
  past wishes + visitor counter survive restarts.
- Preset mission chips, snowfall, marquee, rainbow — maximum ugly sweater.
- Endpoints: `/api/mission?q=`, `/api/wishlist`, `/api/search?q=` (v1), `/healthz`.
