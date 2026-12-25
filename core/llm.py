"""Groq chat in JSON mode. The free tier allows 100 requests a day per model, so three models are tried in turn."""
import json, os, time, urllib.error, urllib.request
MODELS = [m.strip() for m in os.environ.get("GROQ_MODELS", "qwen/qwen3.8-27b,openai/gpt-oss-120b,openai/gpt-oss-20b").split(",")]
def chat(system, user, max_tokens=2000, check=None):
    """check(reply) raises ValueError if the reply is unusable; the next model is then tried."""
    key = os.environ.get("GROQ_API_KEY")
    if not key: raise RuntimeError("GROQ_API_KEY is not set")
    err = None
    for m in MODELS:
        q = "qwen" in m
        body = dict(model=m, temperature=0, max_tokens=max_tokens + (0 if q else 1200), reasoning_effort="none" if q else "low", response_format={"type": "json_object"}, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", json.dumps(body).encode(), {"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "review-pulse/1.0"})
        try:
            o = json.loads(json.load(urllib.request.urlopen(req, timeout=18))["choices"][0]["message"]["content"])
            if not isinstance(o, dict): raise ValueError("not an object")
            if check: check(o)
            return o
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError) as e: err = e
    raise err or RuntimeError("no usable reply")
