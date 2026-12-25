"""Collect public Groww reviews for the last 12 weeks. No usernames, ids or profile data are kept."""
import csv, datetime as dt, json, re, sys, time, urllib.request
from google_play_scraper import Sort, reviews
END = dt.date(2026, 12, 26); START = END - dt.timedelta(weeks=12)
PII = [r"[\w.+-]+@[\w-]+\.\w+", r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", r"\b[A-Z]{5}\d{4}[A-Z]\b", r"(?<!\d)\d{9,}(?!\d)"]
def clean(t):
    t = " ".join((t or "").split())
    for p in PII: t = re.sub(p, "[removed]", t)
    return t
rows, tok = [], None
for _ in range(120):
    r, tok = reviews("com.nextbillion.groww", lang="en", country="in", sort=Sort.NEWEST, count=199, continuation_token=tok)
    rows += [("Google Play", x["at"].date(), x["score"], clean(x["content"])) for x in r]
    if not r or r[-1]["at"].date() < START or not tok.token: break
    time.sleep(.4)
for p in range(1, 11):
    u = f"https://itunes.apple.com/in/rss/customerreviews/page={p}/id=1404871703/sortby=mostrecent/json"
    for e in json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["feed"].get("entry", []):
        if "im:rating" in e: rows.append(("App Store", dt.date.fromisoformat(e["updated"]["label"][:10]), int(e["im:rating"]["label"]), clean(e["title"]["label"] + ". " + e["content"]["label"])))
seen, out = set(), []
for s, d, n, t in sorted(rows, key=lambda r: (r[1], r[0], r[3]), reverse=True):
    if START <= d <= END and t and (s, d, t.lower()) not in seen: seen.add((s, d, t.lower())); out.append((s, d, n, t))
with open("data/reviews_all.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["id", "store", "date", "rating", "review"])
    for i, r in enumerate(out, 1): w.writerow([f"R{i:05}", *r])
print(len(out), "reviews", out[-1][1], "to", out[0][1])
