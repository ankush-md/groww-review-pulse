"""python -m unittest tests.test_all   (offline, no API key needed)"""
import copy, csv, json, os, unittest
from pathlib import Path
from unittest import mock
os.environ.setdefault("APPROVAL_SECRET", "test-secret")
from core import app, approval, fees, insights, pulse, tools
R = Path(__file__).resolve().parent.parent
def fake(shift=0):
    rows = app.sample()[0]; ks = [t["key"] for t in insights.summarise(rows)["themes"][:3]]; q = [insights.quote_pool(rows, k)[0]["id"] for k in ks]
    return {"themes": {k: {"summary": k + " word" * 40, "quote_id": q[(i + shift) % 3]} for i, k in enumerate(ks)}, "actions": {k: "Do " * 40 for k in ["fees"] + ks[:2]}}
E = dict(date="26 Dec 2026", top_themes=["a"], weekly_pulse="## P", identified_fee_issue="F", explanation_bullets=["b"], source_links=["https://groww.in/pricing"], last_checked="26 Dec 2026")
call = lambda n, e, t: tools.rpc(dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=n, arguments=dict(entry=e, approval_token=t))))["result"]
class T(unittest.TestCase):
    def setUp(self): app.HITS.clear(); app.CACHE.clear(); app.FAILS.clear()
    def test_counts_match_csv(self):
        rows, total, _ = app.sample(); s = insights.summarise(rows); raw = list(csv.DictReader((R / "data/reviews_all.csv").read_text("utf-8-sig").splitlines()))
        self.assertEqual(total, len(raw)); self.assertEqual(s["labelled"], sum(insights.usable(r) for r in raw)); self.assertLessEqual(len(s["themes"]), 5)
        self.assertEqual(s["themes"][0]["count"], sum(r["theme"] == s["themes"][0]["key"] for r in rows)); self.assertEqual(sum(b["count"] for b in s["fee"]["breakdown"]), s["fee"]["all_fee_reviews"])
    def test_pulse_limits_and_real_quotes(self):
        with mock.patch.object(pulse, "chat", return_value=fake()): d = app.do_generate({"dataset": "sample"})
        txt = {r["id"]: r["review"] for r in app.sample()[0]}
        self.assertLessEqual(d["pulse"]["words"], 250); self.assertEqual(len(d["pulse"]["actions"]), 3); self.assertEqual(len(d["pulse"]["quotes"]), 3)
        for q in d["pulse"]["quotes"]: self.assertTrue(txt[q["id"]].startswith(q["text"].rstrip("…")))
        f = d["insights"]["fee"]; self.assertIn(f"{f['count']} are about brokerage", d["pulse"]["observation"]); self.assertEqual(f["count"], sum(r["fee"] == "brokerage" and bool(insights.FEE_WORD.search(r["review"])) for r in app.sample()[0]))
        self.assertEqual(d["explainer"]["key"], d["insights"]["fee"]["key"])
        for t in d["pulse"]["themes"]: self.assertTrue(t["summary"].lower().startswith(t["key"]))
    def test_mixed_up_themes_are_refused(self):
        rows, total, period = app.sample()
        with mock.patch.object(pulse, "chat", return_value=fake(shift=1)), self.assertRaises(ValueError): pulse.build(rows, insights.summarise(rows), "x", period, total)
    def test_explainers(self):
        for k in fees.FACTS: x = fees.explain(k); self.assertLessEqual(len(x["bullets"]), 6); self.assertEqual(len(x["sources"]), 2); self.assertTrue(x["last_checked"])
        self.assertTrue(set(insights.FEES) - {"unspecified"} <= set(fees.FACTS))
    def test_tools_refuse_without_approval(self):
        for n in ("append_to_notes", "create_email_draft"):
            for t in (None, "", "demo.9999999999.abc", approval.sign_draft(E)): self.assertTrue(call(n, E, t)["isError"])
    def test_token_is_bound_to_content_mode_and_time(self):
        t = approval.mint(E, "demo"); self.assertFalse(call("append_to_notes", E, t)["isError"])
        self.assertTrue(call("append_to_notes", dict(E, weekly_pulse="changed"), t)["isError"]); self.assertTrue(call("append_to_notes", E, t.replace("demo", "live"))["isError"])
        with mock.patch("core.approval.time.time", return_value=9e9): self.assertTrue(call("append_to_notes", E, t)["isError"])
    def test_decide(self):
        sig = approval.sign_draft(E)
        self.assertEqual(app.do_decide(dict(entry=E, signature=sig, decision="reject"))["results"], [])
        self.assertEqual([r["ok"] for r in app.do_decide(dict(entry=E, signature=sig, decision="approve"))["results"]], [True, True])
        with self.assertRaises(app.Bad): app.do_decide(dict(entry=dict(E, date="x"), signature=sig, decision="approve"))
        for d in (None, "yes", "APPROVE"): self.assertEqual(app.do_decide(dict(entry=E, signature=sig, decision=d))["status"], "rejected")
    def test_wrong_passcode_does_nothing(self):
        with mock.patch.dict(os.environ, SCRIPT_URL="https://x", SCRIPT_SECRET="s", LIVE_PASSCODE="correct-horse"), mock.patch.object(tools, "google") as g, mock.patch("core.app.time.sleep"):
            with self.assertRaises(app.Bad): app.do_decide(dict(entry=E, signature=approval.sign_draft(E), decision="approve", passcode="wrong"))
            g.assert_not_called(); g.return_value = {"ok": True}
            self.assertEqual(app.do_decide(dict(entry=E, signature=approval.sign_draft(E), decision="approve", passcode="correct-horse"))["mode"], "live"); self.assertEqual(g.call_count, 2)
    def test_no_send_tool(self): self.assertEqual([t["name"] for t in tools.TOOLS], ["append_to_notes", "create_email_draft"]); self.assertNotIn("sendEmail", (R / "google_script.gs").read_text("utf8"))
    def test_no_personal_data_in_csv(self):
        import re
        for f in ("data/reviews_all.csv", "public/sample_reviews.csv"): self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.\w{2,}|(?<!\d)[6-9]\d{9}(?!\d)", (R / f).read_text("utf-8-sig")))
if __name__ == "__main__": unittest.main()
