import csv, datetime as dt, io, json, re, sys, time
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from core import approval, fees, tools
from core.insights import FEES, label, summarise, usable
from core.pulse import build
R = Path(__file__).resolve().parent.parent
PII = [r"[\w.+-]+@[\w-]+\.\w+", r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", r"\b[A-Z]{5}\d{4}[A-Z]\b", r"(?<!\d)\d{9,}(?!\d)"]
class Bad(Exception): pass
nice = lambda d: f"{int(d[8:10])} {dt.date.fromisoformat(d[:10]):%b %Y}"
HITS = []; CACHE = {}
def limit(n):
    now = time.time(); HITS[:] = [t for t in HITS if now - t < 60]
    if len(HITS) >= n: raise Bad("Too many runs right now. Try again in a minute.")
    HITS.append(now)

@lru_cache(maxsize=1)
def sample():
    rows = list(csv.DictReader(io.StringIO((R / "data/reviews_all.csv").read_text("utf-8-sig")))); lab = json.loads((R / "data/labels.json").read_text("utf8"))
    return [dict(r, **lab[r["id"]]) for r in rows if r["id"] in lab], len(rows), f"{nice(min(r['date'] for r in rows))} to {nice(max(r['date'] for r in rows))}"

def do_label(b):
    rv = b.get("reviews")
    if not isinstance(rv, list) or not 1 <= len(rv) <= 25: raise Bad("Send 1 to 25 reviews at a time.")
    limit(20); out = []
    for t in rv:
        t = " ".join(str(t).split())[:600]
        for p in PII: t = re.sub(p, "[removed]", t)
        out.append(t)
    return dict(labels=[dict(l, review=t) for l, t in zip(label(out), out)])

def do_generate(b):
    limit(20)
    if b.get("dataset") == "sample": rows, total, period = sample()
    else:
        rows, total = [], int(b.get("total") or 0)
        for i, r in enumerate((b.get("rows") or [])[:200]):
            rows.append(dict(id=f"U{i}", store=str(r.get("store") or "Upload")[:20], date=str(r.get("date"))[:10], rating=int(r["rating"]), review=str(r["review"])[:600], theme=r.get("theme"), fee=r.get("fee") if r.get("fee") in FEES else None, unclear=r.get("unclear") is True))
        if len(rows) < 10: raise Bad("I need at least 10 low-rated reviews with 4 or more words.")
        d = sorted(r["date"] for r in rows); period = f"{nice(d[0])} to {nice(d[-1])}"; total = max(total, len(rows))
    ins = summarise(rows)
    if len(ins["themes"]) < 3: raise Bad("These reviews don't cover three themes. Try a larger file.")
    key = ins["fee"]["key"]
    if not key: raise Bad("No review names a specific fee, so there is nothing to explain. Try a larger file.")
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5.5)).date(); date = f"{today.day} {today:%b %Y}"; saved = False
    try:
        p = CACHE.get(date) if b.get("dataset") == "sample" else None
        p = p or build(rows, ins, date, period, total)
        if b.get("dataset") == "sample": CACHE.clear(); CACHE[date] = p  # same reviews, same day: reuse, the free AI tier is small
    except Exception as e:
        print("pulse failed:", type(e).__name__, getattr(e, "code", ""), file=sys.stderr); f = R / "data/saved_pulse.json"
        if b.get("dataset") != "sample" or not f.exists(): raise Bad("The writing model is busy. Please try again in a minute.")
        p = json.loads(f.read_text("utf8")); saved = True
    ex = fees.explain(key)
    entry = dict(date=p["date"], top_themes=[t["name"] for t in p["themes"]], weekly_pulse=p["markdown"], identified_fee_issue=ex["title"], explanation_bullets=ex["bullets"], source_links=[s["url"] for s in ex["sources"]], last_checked=ex["last_checked"])
    return dict(insights=ins, pulse=p, explainer=ex, entry=entry, signature=approval.sign_draft(entry), live_available=approval.live_ready(), saved=saved)

FAILS = []
def do_decide(b):
    e = b.get("entry")
    if not isinstance(e, dict) or not approval.draft_ok(e, b.get("signature")): raise Bad("This content is not what was shown for approval, so nothing was done. Run the analysis again.")
    if b.get("decision") != "approve": return dict(status="rejected", results=[])
    mode = "demo"
    if b.get("passcode"):
        FAILS[:] = [t for t in FAILS if time.time() - t < 600]
        if len(FAILS) >= 5: raise Bad("Too many wrong passcodes. Try again in 10 minutes.")
        if not approval.live_ready(): raise Bad("Live mode is not set up. Leave the passcode empty to run the demo.")
        if not approval.passcode_ok(b["passcode"]): FAILS.append(time.time()); time.sleep(1); raise Bad("Wrong passcode. Nothing was done.")
        mode = "live"
    tok = approval.mint(e, mode); res = []
    for n in ("append_to_notes", "create_email_draft"):
        r = tools.rpc(dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=n, arguments=dict(entry=e, approval_token=tok))))["result"]
        res.append(dict(tool=n, ok=not r["isError"], **(r.get("structuredContent") or dict(error=r["content"][0]["text"]))))
    return dict(status="done", mode=mode, results=res)

ROUTES = {"label": do_label, "generate": do_generate, "decide": do_decide}
def make(route):
    class handler(BaseHTTPRequestHandler):
        def send(self, code, obj):
            b = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_POST(self):
            name = route or self.path.split("?")[0].rsplit("/", 1)[-1]
            try:
                b = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1_000_000)) or b"{}")
                if not isinstance(b, dict): raise Bad("Bad request.")
                if name == "mcp": r = tools.rpc(b); return self.send(202 if r is None else 200, r)
                if name not in ROUTES: return self.send(404, dict(error="Not found"))
                self.send(200, ROUTES[name](b))
            except Bad as e: self.send(400, dict(error=str(e)))
            except (ValueError, KeyError, TypeError): self.send(400, dict(error="That request could not be read."))
            except Exception as e: print("error:", type(e).__name__, getattr(e, "code", ""), file=sys.stderr); self.send(503, dict(error="The service is busy. Please try again in a minute."))
        def do_GET(self): self.send(405, dict(error="Use POST"))
        def log_message(self, *a): pass
    return handler
