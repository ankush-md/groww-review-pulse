"""Label the full 12-week set once and save it, so the live app opens with complete data. Resumable."""
import csv, json, os, sys, time
from pathlib import Path
for l in Path(".env").read_text("utf8").splitlines():
    if "=" in l and not l.startswith("#"): os.environ.setdefault(*l.strip().split("=", 1))
from core.insights import label, usable
rows = [r for r in csv.DictReader(open("data/reviews_all.csv", encoding="utf-8-sig")) if usable(r)]
P = Path("data/labels.json"); done = json.loads(P.read_text("utf8")) if P.exists() else {}
todo = [r for r in rows if r["id"] not in done]
for i in range(0, len(todo), 25):
    b = todo[i:i + 25]
    for t in range(5):
        try:
            for r, x in zip(b, label([r["review"] for r in b])): done[r["id"]] = x
            break
        except Exception as e: print(type(e).__name__, getattr(e, "code", ""), flush=True); time.sleep(45)
    P.write_text(json.dumps(done), "utf8"); print(len(done), "/", len(rows), flush=True); time.sleep(28)
