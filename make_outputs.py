"""Saves one approved demo run to outputs/. python make_outputs.py"""
import json
from pathlib import Path
from unittest import mock
from core import app, pulse, tools
saved = json.loads(Path("data/saved_pulse.json").read_text("utf8"))
with mock.patch.object(app, "build", return_value=saved): d = app.do_generate({"dataset": "sample"})
r = app.do_decide(dict(entry=d["entry"], signature=d["signature"], decision="approve"))["results"]; O = Path("outputs"); O.mkdir(exist_ok=True)
w = lambda n, t: (O / n).write_text(t, "utf8", newline="\n")
w("weekly_pulse.md", d["pulse"]["markdown"] + f"\n\n---\n{d['pulse']['words']} words\n")
w("fee_explainer.md", "# " + d["explainer"]["title"] + "\n\n" + "\n".join("- " + b for b in d["explainer"]["bullets"]) + "\n\nSources: " + ", ".join(f"[{s['title']}]({s['url']})" for s in d["explainer"]["sources"]) + f"\n\nLast checked: {d['explainer']['last_checked']}\n")
w("notes_entry.json", r[0]["text"] + "\n"); w("email_draft.txt", f"Subject: {r[1]['subject']}\n\n{r[1]['body']}")
