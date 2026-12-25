const $ = (s) => document.querySelector(s);
const el = (t, c, x) => { const n = document.createElement(t); if (c) n.className = c; if (x != null) n.textContent = x; return n; };
const num = (n) => n.toLocaleString("en-IN");
let current = null, run = 0;

async function post(path, body) {
  let r;
  try { r = await fetch("/api/" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(58000) }); }
  catch (e) { throw new Error(e.name === "TimeoutError" ? "That took too long. Please try again." : "You seem to be offline. Check your connection and try again."); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "Something went wrong. Please try again.");
  return d;
}
function view(id) { for (const s of ["start", "progress", "out"]) $("#" + s).hidden = s !== id; $("#restart").hidden = id === "start"; $("#error").hidden = true; $("#out").before($("#error")); scrollTo(0, 0); }
function fail(m) { $("#error").textContent = m; $("#error").hidden = false; }
function progress(t, p) { $("#p-text").textContent = t; $("#bar").value = p; }

function csv(text) {
  const rows = []; let row = [], f = "", q = false; text = text.replace(/^\ufeff/, "");
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f.replace(/\r$/, "")); rows.push(row); row = []; f = ""; } else f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const h = rows.shift()?.map((x) => x.trim().toLowerCase()) || [];
  return { h, rows: rows.filter((r) => r.length >= h.length).map((r) => Object.fromEntries(h.map((k, i) => [k, r[i]]))) };
}

async function sample() {
  const mine = ++run; view("progress"); $("#p-title").textContent = "Analysing Groww reviews"; progress("Counting themes and writing the pulse. This can take 10 seconds.", 60);
  try { const d = await post("generate", { dataset: "sample" }); if (mine === run) render(d); } catch (e) { if (mine === run) { view("start"); fail(e.message); } }
}
async function upload(file) {
  const mine = ++run;
  try {
    if (file.size > 5e6) throw new Error("That file is over 5 MB. Please use a smaller one.");
    const { h, rows } = csv(await file.text());
    const miss = ["date", "rating", "review"].filter((k) => !h.includes(k));
    if (miss.length) throw new Error(`The CSV is missing: ${miss.join(", ")}. The first row must name the columns.`);
    const good = rows.filter((r) => /^\d{4}-\d{2}-\d{2}/.test(r.date) && +r.rating >= 1 && +r.rating <= 3 && r.review.trim().split(/\s+/).length >= 4).sort((a, b) => b.date.localeCompare(a.date)).slice(0, 150);
    if (good.length < 10) throw new Error("I need at least 10 reviews rated 1 to 3 with 4 or more words. Dates must look like 2026-12-24.");
    view("progress"); $("#p-title").textContent = `Reading ${good.length} reviews`;
    const out = [];
    for (let i = 0; i < good.length; i += 25) {
      progress(`Sorting reviews ${i + 1} to ${Math.min(i + 25, good.length)}.`, 5 + (80 * i) / good.length);
      const part = good.slice(i, i + 25); let d;
      for (let t = 0; ; t++) { try { d = await post("label", { reviews: part.map((r) => r.review) }); break; } catch (e) { if (t >= 3 || mine !== run) throw e; progress("The free AI service is busy. Waiting a few seconds.", 5 + (80 * i) / good.length); await new Promise((r) => setTimeout(r, 12000)); } }
      if (mine !== run) return;
      part.forEach((r, j) => out.push({ date: r.date, rating: +r.rating, store: r.store || "Upload", ...d.labels[j] }));
    }
    progress("Writing the pulse.", 90);
    const d = await post("generate", { rows: out, total: rows.length }); if (mine === run) render(d);
  } catch (e) { if (mine === run) { view("start"); fail(e.message); } }
}

function bars(node, list, hot) {
  const max = Math.max(...list.map((x) => x.count));
  node.replaceChildren(...list.map((x, i) => { const li = el("li", hot(x, i) ? "hot" : ""), b = el("i"); b.style.setProperty("--w", (100 * x.count) / max + "%"); li.append(el("span", "", x.name), el("span", "n", num(x.count)), b); return li; }));
}
function render(d) {
  current = d; const { insights: s, pulse: p, explainer: x } = d; view("out");
  $("#saved").hidden = !d.saved; $("#gate").hidden = false; $("#result").hidden = true; $("#pass").value = ""; $("#live").hidden = !d.live_available; $("#live").open = false;
  $("#headline").textContent = `${s.fee.name} is the fee users name most`;
  bars($("#themes"), s.themes, (_, i) => i < 3); $("#themes-note").textContent = `From ${num(s.labelled)} reviews rated 1 to 3 stars, out of ${num(p.total)}. Top three highlighted.`;
  bars($("#fees"), s.fee.breakdown, (f) => f.name === s.fee.name); $("#fees-note").textContent = `${num(s.fee.unclear)} of ${num(s.fee.all_fee_reviews)} fee complaints say a cost was hidden, unexpected or unexplained.`;
  const fq = $("#fee-quote"), q = s.fee_quote; fq.hidden = !q; if (q) fq.replaceChildren(document.createTextNode(`“${q.text}”`), el("footer", "", `${q.store}, ${q.rating}★, ${q.date}`));
  $("#wc").textContent = `${p.words} words`; $("#chk").textContent = `Last checked: ${x.last_checked}`;
  const P = $("#pulse"), list = (tag, a) => { const o = el(tag); a.forEach((t) => o.append(t instanceof Node ? t : el("li", "", t))); return o; };
  P.replaceChildren(el("p", "small", `${p.date}. Based on ${num(p.read)} low-rated reviews out of ${num(p.total)} (${p.period}).`), el("h3", "", "Top themes"),
    list("ol", p.themes.map((t) => { const li = el("li"); li.append(el("strong", "", `${t.name} (${num(t.count)}): `), t.summary); return li; })), el("h3", "", "What users say"),
    ...p.quotes.map((q) => { const b = el("blockquote", "", `“${q.text}”`); b.append(el("footer", "", `${q.store}, ${q.rating}★, ${q.date}`)); return b; }),
    el("h3", "", "Key observation"), el("p", "", p.observation + (p.trend ? " " + p.trend : "")), el("h3", "", "Action ideas"), list("ol", p.actions));
  const src = list("ul", x.sources.map((s) => { const li = el("li"), a = el("a", "", s.title); if (/^https:\/\//.test(s.url)) a.href = s.url; a.target = "_blank"; a.rel = "noopener noreferrer"; li.append(a); return li; }));
  $("#explainer").replaceChildren(el("h3", "", x.title), list("ul", x.bullets), el("h3", "", "Official sources"), src);
  $("#headline").focus({ preventScroll: true });
}

async function decide(decision) {
  const b = [$("#approve"), $("#reject")]; b.forEach((x) => (x.disabled = true)); $("#error").hidden = true;
  const old = $("#approve").textContent; if (decision === "approve") $("#approve").textContent = "Working…";
  try {
    const d = await post("decide", { entry: current.entry, signature: current.signature, decision, passcode: $("#pass").value });
    $("#gate").hidden = true; outcome(d);
  } catch (e) { const n = $("#error"); $("#gate").before(n); fail(e.message); n.scrollIntoView({ block: "center" }); }
  finally { b.forEach((x) => (x.disabled = false)); $("#approve").textContent = old; }
}
function save(name, text, type) { const a = el("a"); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
function btn(label, fn) { const b = el("button", "secondary", label); b.type = "button"; b.onclick = () => fn(b); return b; }
const copy = (t) => (b) => navigator.clipboard.writeText(t).then(() => { const o = b.textContent; b.textContent = "Copied"; setTimeout(() => (b.textContent = o), 1500); }, () => { b.textContent = "Copy failed"; });
function outcome(d) {
  const R = $("#result"); R.hidden = false; R.replaceChildren();
  if (d.status === "rejected") R.append(el("h2", "", "Rejected"), el("p", "", "Nothing was saved and no draft was created."), btn("Analyse again", () => { run++; view("start"); }));
  else {
    const live = d.mode === "live", bad = d.results.some((r) => !r.ok);
    R.append(el("h2", "", bad ? "Approved, but a step failed" : "Approved"), el("p", "", live ? "This ran in the owner's Google account. The email was not sent." : "Demo run: this is what would be saved and drafted. No Google account was touched and no email was sent."));
    for (const r of d.results) {
      const c = el("div", "res"), n = r.tool === "append_to_notes"; const t = n ? "Notes entry" : "Email draft"; c.append(el("h2", "", t));
      if (!r.ok) c.append(el("p", "", r.error));
      else {
        if (live) c.append(el("p", "small", r.duplicate ? "This entry was already saved earlier, so it was not added twice." : n ? "Added to the Google Doc." : "Saved in Gmail drafts."));
        const text = n ? r.text : `Subject: ${r.subject}\n\n${r.body}`; const pre = el("pre", "", text); pre.tabIndex = 0; const row = el("div", "row"); row.append(btn("Copy", copy(text)), n ? btn("Download entry", () => save("notes_entry.json", r.text, "application/json")) : btn("Download draft", () => save("email_draft.eml", r.eml || text, "message/rfc822"))); c.append(pre, row);
      }
      R.append(c);
    }
  }
  R.scrollIntoView({ block: "start" }); R.focus({ preventScroll: true });
}
$("#run-sample").onclick = sample; $("#file").onchange = (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) upload(f); };
$("#approve").onclick = () => decide("approve"); $("#reject").onclick = () => decide("reject"); $("#restart").onclick = () => { run++; view("start"); };
