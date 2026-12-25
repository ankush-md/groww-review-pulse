# Review Pulse: from Groww reviews to a weekly update

Reads public app reviews, writes a one-page product pulse, and explains the fee users are most confused about. Nothing is saved or drafted until a person clicks **Approve**.

**Live prototype:** <https://groww-review-pulse-taupe.vercel.app>

NextLeap PM Fellowship, Milestone 5. Product: **Groww**, the same as my [Milestone 4 FAQ assistant](https://groww-mf-faq-gamma.vercel.app).

## What the reviews showed

I collected 7,088 public reviews from 3 Oct to 24 Dec 2026. 1,138 were rated 1 to 3 stars and had enough text to read.

- **Fee issue identified: brokerage.** Of 141 fee complaints, 66 are about brokerage. Another 63 complain about "charges" without saying which one.
- 22 fee complaints say a cost was hidden, unexpected or unexplained.
- Charges are the fourth-largest theme (143 reviews). Order execution, support and features come first, so the pulse leads with those.

That is why the explainer covers brokerage **and** the other charges added to a trade. A user who sees only "₹20 or 0.1%" still can't work out the total.

One thing I noticed while checking sources: Groww's pricing page lists the NSE transaction charge as 0.00307%, while two of its help pages say 0.00297%. I left that number out of the explainer.

## How it works

1. **Label.** An LLM gives each low-rated review one theme and, if there is one, a fee type.
2. **Count.** Code does all the counting and ranking.
3. **Write.** An LLM writes the theme summaries and action ideas. Code writes the key observation, copies the quotes from the CSV, and keeps the pulse to 250 words. A reply is thrown away if it has a number that is not in the data, or a quote from the wrong theme.
4. **Explain.** The reviews decide which fee is explained. The wording comes from a fixed fact sheet, `core/fees.py`, checked by hand against official pages.
5. **Approve or reject.** See below.

## Where the approval happens

At the bottom of the results page, after you have seen the full pulse and explainer.

- The server signs the exact content on screen.
- **Reject** ends the run. No tool is called.
- **Approve** sends the content and its signature back. If either has changed, it is refused.
- Only then does the server create an approval token, valid for 5 minutes and only for that content. It calls two MCP tools with it.

| MCP tool | What it does |
|---|---|
| `append_to_notes` | Adds the entry to a Google Doc |
| `create_email_draft` | Creates a Gmail draft with no recipient |

Both tools check the token themselves, so calling `/api/mcp` directly without approval is also refused. **There is no send tool.**

**Demo mode** is for visitors. It shows the entry and draft, and touches no Google account. **Live mode** needs the owner's passcode and works through a small script in the owner's Google account.

## Run it

You need Python 3.12 or later and a free [Groq API key](https://console.groq.com/keys). There are no packages to install.

```sh
cp .env.example .env      # then add your GROQ_API_KEY
python serve.py           # open http://localhost:8841
```

Tests: `python -m unittest tests.test_all` (no key needed).

To use a new CSV, choose it on the first screen. It needs the columns `date` (like 2026-12-24), `rating` and `review`. To collect fresh Groww reviews: `pip install -r requirements-dev.txt`, then `python collect_reviews.py` and `python label_all.py`.

<details>
<summary>Set up live mode</summary>

1. Create a project at [script.google.com](https://script.google.com). Paste in `google_script.gs`, and replace the manifest with `appsscript.json`.
2. Run `setup` once and click Allow. The log shows the Doc link and a secret.
3. Deploy as a web app. Set `SCRIPT_URL`, `SCRIPT_SECRET` and a `LIVE_PASSCODE` of 8 or more characters in `.env` or in Vercel.

The script asks for two permissions: Google Docs, and creating Gmail drafts. Google's draft permission also technically allows sending, but the script has no send call.
</details>

## Deliverables

| File | What it is |
|---|---|
| [`outputs/weekly_pulse.md`](outputs/weekly_pulse.md) | Weekly pulse |
| [`outputs/fee_explainer.md`](outputs/fee_explainer.md) | Fee explainer |
| [`outputs/notes_entry.json`](outputs/notes_entry.json) | Entry appended to notes |
| [`outputs/email_draft.txt`](outputs/email_draft.txt) | Email draft text |
| [`data/reviews_all.csv`](data/reviews_all.csv) | All reviews |
| [`public/sample_reviews.csv`](public/sample_reviews.csv) | 100-review sample |
| [`SOURCES.md`](SOURCES.md) | Source list |

## Known limits

- **Labels are not perfect.** An LLM made them. I read a random sample of 50 and every fee label from the first 825 reviews. Most looked right, but some short or mixed reviews could fit two themes.
- **One theme per review.** A review about both support and charges counts once, under its main complaint.
- **Low ratings only.** Themes describe unhappy users, not all users.
- **Reviews are claims.** I have not checked how the Groww app shows charges on each screen.
- **Free AI tier.** It allows 100 requests a day per model. If all three models are busy, the Groww dataset shows a saved run and says so.
- **Fees change.** The fact sheet shows the date it was last checked.

Student project, not affiliated with Groww. Facts only, no investment advice.
