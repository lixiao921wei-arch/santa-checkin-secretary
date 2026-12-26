#!/usr/bin/env python3
"""Santa Check-in Secretary 🎅🧶 — Fly.io Hack-mas, Ugly Sweater Edition.
A personal agent living on a Sprite: it plans a 3-pronged Tavily search
(via the Sprites connector gateway, credentials never on the Sprite),
scores every lead on the Nice/Naughty scale (prize? free? AI allowed?
deadline? card required = coal), and writes a persistent Wish List.
Python stdlib only. No card, no coal, idles cheap.
"""
import json, os, re, threading, time, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MCP_URL = os.environ.get(
    "TAVILY_MCP_URL",
    "http://sprite.internal/v1/gateway/tavily_mcp/FnedxYMN8FKH4Irf-qBHog/mcp",
)
PORT = int(os.environ.get("PORT", "8080"))
STATE = os.environ.get("STATE_FILE", "/home/sprite/wishlist.json")
_lock = threading.Lock()

# ---------- Tavily via Sprites connector gateway (MCP JSON-RPC) ----------
def mcp_call(method, params, session=None, rpc_id=1):
    body = json.dumps({"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params}).encode()
    req = urllib.request.Request(MCP_URL, data=body, headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        **({"Mcp-Session-Id": session} if session else {}),
    })
    with urllib.request.urlopen(req, timeout=45) as r:
        sid = r.headers.get("mcp-session-id") or session
        raw = r.read().decode("utf-8", "replace")
    for line in raw.splitlines():
        if line.startswith("data:"):
            return json.loads(line[5:].strip()), sid
    return json.loads(raw), sid

def tavily_search(query, max_results=5):
    _, sid = mcp_call("initialize", {
        "protocolVersion": "2025-03-26", "capabilities": {},
        "clientInfo": {"name": "santa-checkin-secretary", "version": "2.0"},
    })
    try:
        mcp_call("notifications/initialized", {}, session=sid, rpc_id=2)
    except Exception:
        pass
    resp, _ = mcp_call("tools/call", {
        "name": "tavily_search",
        "arguments": {"query": query, "max_results": max_results},
    }, session=sid, rpc_id=3)
    texts = [c.get("text", "") for c in resp.get("result", {}).get("content", [])
             if c.get("type") == "text"]
    joined = "\n".join(texts)
    try:
        data = json.loads(joined)
        return data.get("results", data if isinstance(data, list) else [])
    except Exception:
        return [{"title": "Santa's raw scroll", "url": "", "content": joined[:2000]}]

# ---------- The agent: plan -> search x3 -> score -> wishlist ----------
def plan_queries(wish):
    w = wish.strip()
    return [
        f"{w} cash prize contest free entry",
        f"{w} no entry fee AI allowed deadline 2026 2027",
        f"{w} free API key OR free credits no credit card",
    ]

NICE = [("cash prize", 3), ("prize pool", 3), ("$", 2), ("free entry", 3),
        ("no entry fee", 3), ("ai allowed", 2), ("deadline", 1),
        ("no credit card", 3), ("free credits", 2), ("winner", 1)]
NAUGHTY = [("entry fee", -4), ("credit card required", -5), ("deposit", -4),
           ("paid plan", -2), ("subscription required", -3), ("crypto", -2)]

def score_lead(r):
    text = (r.get("title", "") + " " + r.get("content", "")).lower()
    s, why = 0, []
    for kw, pts in NICE:
        if kw in text:
            s += pts; why.append("🎁 " + kw)
    for kw, pts in NAUGHTY:
        if kw in text and not ("no " + kw) in text:
            s += pts; why.append("🪨 " + kw)
    money = re.findall(r"\$[\d,]+(?:\.\d+)?[kKmM]?", r.get("title", "") + r.get("content", ""))
    return s, why[:4], money[:2]

def run_mission(wish):
    steps, seen, leads = [], set(), []
    for i, q in enumerate(plan_queries(wish), 1):
        steps.append(f"🦌 Prong {i}/3: searching “{q}”")
        try:
            for r in tavily_search(q, 5):
                url = r.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    s, why, money = score_lead(r)
                    leads.append({"title": r.get("title", url), "url": url,
                                  "content": (r.get("content") or "")[:300],
                                  "score": s, "why": why, "money": money})
        except Exception as e:
            steps.append(f"😱 Prong {i} hit a snowdrift: {e}")
    leads.sort(key=lambda x: -x["score"])
    steps.append(f"📜 Scored {len(leads)} leads on the Nice/Naughty scale; "
                 f"top treat: {leads[0]['title'][:60] if leads else 'none — coal!'}")
    return steps, leads[:8]

def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {"wishes": [], "visits": 0}

def save_state(st):
    try:
        with open(STATE, "w") as f:
            json.dump(st, f)
    except Exception:
        pass

PAGE = r"""<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>🎅 Santa Check-in Secretary 🧶 UGLIEST SWEATER EDITION</title>
<style>
body{background:repeating-linear-gradient(45deg,#0a5c2e 0 40px,#b3001b 40px 80px);
font-family:"Comic Sans MS","Papyrus",cursive;color:#fff;text-align:center;margin:0;padding:18px;overflow-x:hidden}
.card{background:#fff8dc;color:#7a0c1d;border:8px ridge gold;max-width:820px;margin:auto;
padding:22px;box-shadow:12px 12px 0 #00000055;position:relative}
h1{font-size:2.3em;text-shadow:3px 3px #7CFC00,-2px -2px #ff69b4;margin:.15em}
.blink{animation:b 1s steps(2) infinite;color:#b3001b;font-weight:bold}@keyframes b{50%{opacity:0}}
.rainbow{background:linear-gradient(90deg,red,orange,gold,green,blue,violet);
-webkit-background-clip:text;background-clip:text;color:transparent;font-weight:bold}
input{font-size:1.05em;padding:10px;width:min(66%,520px);border:4px groove #0a5c2e;font-family:inherit}
button{font-size:1.05em;padding:10px 16px;background:#ff69b4;color:#fff;border:4px outset gold;cursor:pointer;font-family:inherit}
button:active{border-style:inset}.chip{background:#0a5c2e;font-size:.9em;padding:6px 10px;margin:3px}
li{text-align:left;margin:10px 0;background:#ffe4ec;border:3px dashed #0a5c2e;padding:10px;list-style:none}
a{color:#0645ad}.small{font-size:.85em;color:#555}.score{float:right;font-size:1.3em}
.step{text-align:left;background:#e8ffe8;border-left:6px solid #0a5c2e;padding:6px 10px;margin:5px 0}
.snow{position:fixed;top:-10px;color:#fff;pointer-events:none;animation:fall linear infinite;z-index:9}
@keyframes fall{to{transform:translateY(110vh) rotate(360deg)}}
marquee{background:#7a0c1d;color:#ffd700;padding:5px;font-weight:bold}
.counter{background:#000;color:#0f0;font-family:monospace;padding:2px 8px;letter-spacing:3px}
</style></head><body><div class=card>
<marquee>★彡 WELCOME TO SANTA'S OFFICIAL CHECK-IN DESK 彡★ NOW WITH 300% MORE UGLY SWEATER ★ NO CARD ★ NO COAL ★</marquee>
<div style="font-size:3em">🎅🧦🦌🎄🧶</div>
<h1>Santa Check-in Secretary</h1>
<p class=blink>★~*~ NOW CHECKING THE NICE LIST ~*~★</p>
<p>Santa clocked in on a <b>Fly.io Sprite</b>. Give him a wish and this little
<span class=rainbow>personal agent</span> plans a <b>3-pronged search</b> through the
<b>Tavily connector</b>, scores every lead 🎁Nice / 🪨Naughty (prize? free? AI allowed?
card required = coal!), and files the best treats on your persistent Wish List.</p>
<form id=f><input id=q maxlength=200 value="small online cash contests">
<button>🎁 Ask Santa</button></form>
<p>
<button class=chip data-w="small online cash contests">🏆 Cash contests</button>
<button class=chip data-w="free LLM API key">🔑 Free API keys</button>
<button class=chip data-w="ugly sweater contest prize">🧶 Ugly sweater prizes</button>
<button class=chip data-w="AI video contest cash prize">🎬 AI video contests</button>
</p>
<div id=out><p>🧦 Stocking is empty… ask Santa something!</p></div>
<div id=hist></div>
<p class=small>Visitor № <span class=counter id=vis>000000</span> · Built for Fly.io Hack-mas ·
Python stdlib on a Sprite · Tavily MCP connector (keys never touch the Sprite) ·
best viewed at 800×600 in Netscape Navigator</p>
</div><script>
for(let i=0;i<40;i++){const s=document.createElement('div');s.className='snow';
s.textContent=['❄','❅','✻'][i%3];s.style.left=Math.random()*100+'vw';
s.style.animationDuration=(6+Math.random()*8)+'s';s.style.animationDelay=(-Math.random()*10)+'s';
s.style.fontSize=(10+Math.random()*18)+'px';document.body.appendChild(s)}
const out=document.getElementById('out'),q=document.getElementById('q');
const esc=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function hist(){try{const d=await(await fetch('/api/wishlist')).json();
document.getElementById('vis').textContent=String(d.visits).padStart(6,'0');
if(d.wishes.length)document.getElementById('hist').innerHTML=
'<h3>🗄️ Santa’s filing cabinet (saved on the Sprite)</h3>'+d.wishes.slice(-5).reverse().map(w=>
`<div class=step>🎅 “${esc(w.wish)}” — ${w.leads} leads, best score ${w.best} · ${esc(w.when)}</div>`).join('');
}catch(e){}}
async function ask(wish){out.innerHTML='<p class=blink>🦌 Reindeer are planning a 3-pronged search…</p>';
try{const d=await(await fetch('/api/mission?q='+encodeURIComponent(wish))).json();
if(d.error)throw new Error(d.error);
out.innerHTML='<h2>🧭 Santa’s mission log</h2>'+d.steps.map(s=>`<div class=step>${esc(s)}</div>`).join('')
+'<h2>📜 Your Official Wish List</h2><ul>'+d.leads.map(x=>
`<li><span class=score>${x.score>=6?'🎁🎁🎁':x.score>=3?'🎁🎁':x.score>=0?'🎁':'🪨'} ${x.score}</span>
<a href="${esc(x.url)}" target=_blank rel=noopener>${esc(x.title)}</a>
${x.money.length?' <b>'+esc(x.money.join(' '))+'</b>':''}<br>${esc(x.content)}…<br>
<span class=small>${esc(x.why.join(' · '))}</span></li>`).join('')+'</ul>';
hist();
}catch(err){out.innerHTML='<p>😱 Santa dropped the scroll: '+esc(err.message)+'</p>'}}
document.getElementById('f').onsubmit=e=>{e.preventDefault();ask(q.value)};
document.querySelectorAll('.chip').forEach(c=>c.onclick=()=>{q.value=c.dataset.w;ask(c.dataset.w)});
hist();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, payload, code=200):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path == "/api/mission":
            wish = qs.get("q", [""])[0][:200].strip()
            if not wish:
                return self.send_json({"error": "empty wish"}, 400)
            steps, leads = run_mission(wish)
            with _lock:
                st = load_state()
                st["wishes"].append({
                    "wish": wish, "leads": len(leads),
                    "best": leads[0]["score"] if leads else 0,
                    "when": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())})
                st["wishes"] = st["wishes"][-50:]
                save_state(st)
            return self.send_json({"wish": wish, "steps": steps, "leads": leads})
        if u.path == "/api/search":  # v1 compat
            q = qs.get("q", [""])[0][:200].strip()
            try:
                return self.send_json({"query": q, "results": tavily_search(q or "small cash contests")})
            except Exception as e:
                return self.send_json({"error": f"Tavily connector call failed: {e}"}, 502)
        if u.path == "/api/wishlist":
            with _lock:
                st = load_state(); st["visits"] += 1; save_state(st)
            return self.send_json(st)
        if u.path == "/healthz":
            return self.send_json({"ok": True, "santa": "clocked-in", "version": 2})
        with _lock:
            st = load_state(); st["visits"] += 1; save_state(st)
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
