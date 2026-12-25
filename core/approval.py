"""Approval gate. The server signs exactly what it showed. Nothing runs unless a person approves that same content."""
import hashlib, hmac, json, os, time
def _key(): return hashlib.sha256(("review-pulse|" + (os.environ.get("APPROVAL_SECRET") or os.environ.get("SCRIPT_SECRET") or os.environ.get("GROQ_API_KEY") or "local-dev")).encode()).digest()
def digest(entry): return hashlib.sha256(json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
def _mac(*p): return hmac.new(_key(), "|".join(map(str, p)).encode(), hashlib.sha256).hexdigest()
def sign_draft(entry): return _mac("draft", digest(entry))
def draft_ok(entry, sig): return hmac.compare_digest(sign_draft(entry), str(sig or ""))
def mint(entry, mode):
    exp = int(time.time()) + 300; return f"{mode}.{exp}.{_mac('approved', digest(entry), mode, exp)}"
def check(entry, token):
    """Returns 'demo' or 'live', or raises PermissionError."""
    try: mode, exp, mac = str(token or "").split("."); good = hmac.compare_digest(mac, _mac("approved", digest(entry), mode, exp)) and int(exp) > time.time()
    except ValueError: good = False
    if not good: raise PermissionError("Not approved. A person must approve this exact content first.")
    return mode
def passcode_ok(p):
    want = os.environ.get("LIVE_PASSCODE") or ""
    return len(want) >= 8 and hmac.compare_digest(want.encode(), str(p or "").encode())
def live_ready(): return bool(os.environ.get("SCRIPT_URL") and os.environ.get("SCRIPT_SECRET") and len(os.environ.get("LIVE_PASSCODE") or "") >= 8)
