"""MCP server with two tools. Both refuse to run without an approval token. There is no send tool."""
import json, os, urllib.request
from email.message import EmailMessage
from core import approval
KEYS = ("date", "top_themes", "weekly_pulse", "identified_fee_issue", "explanation_bullets", "source_links", "last_checked")
ENTRY = {"type": "object", "properties": {"date": {"type": "string"}, "top_themes": {"type": "array", "items": {"type": "string"}}, "weekly_pulse": {"type": "string"}, "identified_fee_issue": {"type": "string"},
         "explanation_bullets": {"type": "array", "items": {"type": "string"}, "maxItems": 6}, "source_links": {"type": "array", "items": {"type": "string"}}, "last_checked": {"type": "string"}}, "required": list(KEYS)}
IN = {"type": "object", "properties": {"entry": ENTRY, "approval_token": {"type": "string", "description": "Issued only after a person clicks Approve on this exact entry."}}, "required": ["entry", "approval_token"]}
TOOLS = [
 {"name": "append_to_notes", "description": "Append the approved entry to the team notes document. Needs an approval token.", "inputSchema": IN},
 {"name": "create_email_draft", "description": "Create an unsent email draft from the approved entry. Never sends. Needs an approval token.", "inputSchema": IN},
]
subject = lambda e: f"Weekly Product Pulse + Customer Clarification — {e['date']}"
plain = lambda t: t.replace("**", "").replace("## ", "")
def explainer(e): return f"{e['identified_fee_issue']}\n" + "\n".join("• " + b for b in e["explanation_bullets"]) + "\nSources: " + " , ".join(e["source_links"]) + f"\nLast checked: {e['last_checked']}"
def body(e): return f"Hi team,\n\n{plain(e['weekly_pulse'])}\n\n———\nCustomer clarification (reusable support snippet)\n\n{explainer(e)}\n"
def notes(e): return json.dumps({k: e[k] for k in KEYS}, ensure_ascii=False, indent=2)

def google(action, e, **data):
    req = urllib.request.Request(os.environ["SCRIPT_URL"], json.dumps(dict(secret=os.environ["SCRIPT_SECRET"], action=action, id=approval.digest(e)[:24], **data)).encode(), {"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=40))
    if not r.get("ok"): raise RuntimeError("Google did not accept the request: " + str(r.get("error"))[:120])
    return r

def run(name, args):
    e, tok = args.get("entry"), args.get("approval_token")
    if not isinstance(e, dict) or any(k not in e for k in KEYS): raise ValueError("entry is incomplete")
    mode = approval.check(e, tok)
    if name == "append_to_notes":
        if mode == "live": r = google("append", e, title=f"{e['date']}: Weekly pulse", text=plain(e["weekly_pulse"]) + "\n\n" + explainer(e)); return dict(mode=mode, duplicate=bool(r.get("duplicate")), text=notes(e))
        return dict(mode=mode, text=notes(e))
    if name == "create_email_draft":
        if mode == "live": r = google("draft", e, subject=subject(e), body=body(e)); return dict(mode=mode, duplicate=bool(r.get("duplicate")), subject=subject(e), body=body(e))
        m = EmailMessage(); m["Subject"] = subject(e); m["X-Unsent"] = "1"; m.set_content(body(e))
        return dict(mode=mode, subject=subject(e), body=body(e), eml=m.as_string())
    raise ValueError("unknown tool")

def rpc(q):
    """Minimal MCP over HTTP (stateless JSON-RPC)."""
    i, m, p = q.get("id"), q.get("method"), q.get("params") or {}
    if i is None: return None
    ok = lambda r: dict(jsonrpc="2.0", id=i, result=r)
    if m == "initialize": return ok(dict(protocolVersion=p.get("protocolVersion", "2025-06-18"), capabilities=dict(tools={}), serverInfo=dict(name="review-pulse", version="1.0.0")))
    if m == "ping": return ok({})
    if m == "tools/list": return ok(dict(tools=TOOLS))
    if m == "tools/call":
        try: r = run(p.get("name"), p.get("arguments") or {}); return ok(dict(content=[dict(type="text", text=json.dumps(r, ensure_ascii=False))], structuredContent=r, isError=False))
        except Exception as e: return ok(dict(content=[dict(type="text", text=str(e) if isinstance(e, (PermissionError, ValueError, RuntimeError)) else "The tool failed.")], isError=True))
    return dict(jsonrpc="2.0", id=i, error=dict(code=-32601, message="Method not found"))
