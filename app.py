#!/usr/bin/env python3
"""Santa Check-in Secretary 🎅🧶
A deliberately garish 2000s greeting-card personal agent for Fly.io Hack-mas.
Runs on a Sprite, searches via the Tavily MCP Sprites connector
(credentials stay in the connector gateway, never on the Sprite).
Stdlib only — no dependencies, tiny footprint, idles cheap.
"""
import json, os, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Connector gateway URL inside the Sprite (from `fly sprites connectors find tavily`).
# Override with TAVILY_MCP_URL if the connector is re-created.
MCP_URL = os.environ.get(
    "TAVILY_MCP_URL",
    "http://sprite.internal/v1/gateway/tavily_mcp/FnedxYMN8FKH4Irf-qBHog/mcp",
)
PORT = int(os.environ.get("PORT", "8080"))


def mcp_call(method, params, session=None, rpc_id=1):
    body = json.dumps({"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params}).encode()
    req = urllib.request.Request(MCP_URL, data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        **({"Mcp-Session-Id": session} if session else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        sid = r.headers.get("mcp-session-id") or session
        raw = r.read().decode("utf-8", "replace")
    # Streamable HTTP may answer as SSE (event: message / data: {...}) or plain JSON.
    for line in raw.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:].strip()), sid
    return json.loads(raw), sid


def tavily_search(query, max_results=5):
    init, sid = mcp_call("initialize", {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "santa-checkin-secretary", "version": "1.0"},
    })
    try:
        mcp_call("notifications/initialized", {}, session=sid, rpc_id=2)
    except Exception:
        pass
    resp, _ = mcp_call("tools/call", {
        "name": "tavily_search",
        "arguments": {"query": query, "max_results": max_results},
    }, session=sid, rpc_id=3)
    result = resp.get("result", {})
    texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
    joined = "\n".join(texts)
    try:
        data = json.loads(joined)
        return data.get("results", data if isinstance(data, list) else [])
    except Exception:
        return [{"title": "Santa's raw scroll", "url": "", "content": joined[:2000]}]


PAGE = """<!doctype html><html><head><meta charset=utf-8>
<title>🎅 Santa Check-in Secretary 🧶 UGLIEST SWEATER EDITION</title>
<style>
body{background:repeating-linear-gradient(45deg,#0a5c2e 0 40px,#b3001b 40px 80px);font-family:"Comic Sans MS","Papyrus",cursive;color:#fff;text-align:center;margin:0;padding:24px}
.card{background:#fff8dc;color:#7a0c1d;border:8px ridge gold;max-width:760px;margin:auto;padding:24px;box-shadow:12px 12px 0 #00000055}
h1{font-size:2.2em;text-shadow:3px 3px #7CFC00,-2px -2px #ff69b4;margin:.2em}
.blink{animation:b 1s steps(2) infinite;color:#b3001b;font-weight:bold}@keyframes b{50%{opacity:0}}
input{font-size:1.1em;padding:10px;width:70%;border:4px groove #0a5c2e;font-family:inherit}
button{font-size:1.1em;padding:10px 18px;background:#ff69b4;color:#fff;border:4px outset gold;cursor:pointer;font-family:inherit}
li{text-align:left;margin:10px 0;background:#ffe4ec;border:3px dashed #0a5c2e;padding:10px;list-style:none}
a{color:#0645ad}.small{font-size:.85em;color:#555}
</style></head><body><div class=card>
<div style="font-size:3em">🎅🧦🦌🎄🧶</div>
<h1>Santa Check-in Secretary</h1>
<p class=blink>★~*~ NOW CHECKING THE NICE LIST ~*~★</p>
<p>Tell Santa your wish. He clocked in on a <b>Fly.io Sprite</b> and searches the web
through the <b>Tavily connector</b> for small cash contests &amp; free API treats,
then writes your official Wish List. No card, no coal.</p>
<form id=f><input id=q value="small online cash contests free entry AI allowed December 2026" maxlength=200>
<button>🎁 Ask Santa</button></form>
<p class=small>Try: “free LLM API key no credit card” · “ugly sweater contest prize”</p>
<div id=out><p>🧦 Stocking is empty… ask Santa something!</p></div>
<p class=small>Built for Fly.io Hack-mas · Python stdlib on a Sprite · Tavily MCP connector ·
best viewed at 800×600 in Netscape Navigator</p>
</div><script>
const out=document.getElementById('out');
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
out.innerHTML='<p class=blink>🦌 Reindeer are searching…</p>';
try{const r=await fetch('/api/search?q='+encodeURIComponent(document.getElementById('q').value));
const d=await r.json();
if(d.error)throw new Error(d.error);
out.innerHTML='<h2>📜 Your Official Wish List</h2><ul>'+d.results.map(x=>
`<li>🎁 <a href="${x.url}" target=_blank rel=noopener>${x.title||x.url}</a><br>${(x.content||'').slice(0,280)}…</li>`).join('')+'</ul>';
}catch(err){out.innerHTML='<p>😱 Santa dropped the scroll: '+err.message+'</p>'}};
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/api/search":
            q = urllib.parse.parse_qs(u.query).get("q", [""])[0][:200].strip()
            try:
                payload = {"query": q, "results": tavily_search(q or "small cash contests")} if q else {"error": "empty wish"}
                code = 200 if q else 400
            except Exception as e:
                payload, code = {"error": f"Tavily connector call failed: {e}"}, 502
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
        elif u.path == "/healthz":
            body = b'{"ok":true,"santa":"clocked-in"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        else:
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
