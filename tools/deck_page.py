#!/usr/bin/env python3
"""Render deck.md into a standalone flashcard review page.

Why this exists: in six months of real use, not one card was ever reviewed.
Not because the learner was unwilling -- because reviewing required starting an
agent session, and five minutes of flashcards is not worth a session. The deck
was specified, scheduled and never opened. This removes the startup cost: the
page is a link, it works on a phone, and it needs nothing running.

Two deliberate limits:

* **The page does not compute SM-2.** It records what was graded and nothing
  else; tools/srs.py remains the only scheduler. Two implementations of the
  same arithmetic drift, and a drifting scheduler is the bug this whole
  directory exists to fix.
* **deck.md stays the source of truth.** The page is an input device. Grades
  come back through `review.py grade --batch` at the next checkpoint.

The output is one self-contained HTML file with no external requests. Where the
Claude artifact runtime is present it also syncs grades to the artifact
database, so they can be collected without copy-paste; everywhere else it falls
back to the browser's own storage and a copy button. `claude.use()` resolves
null off-platform, which is the documented way to detect that, so the same file
works in a plain browser.

Usage:
  deck_page.py <records-dir> [-o out.html] [--all] [--title "..."]
"""

from __future__ import annotations

import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import records as R   # noqa: E402
import srs            # noqa: E402

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="A flashcard review deck for spaced-repetition practice. Shows one question at a time; the reader rates how confident they feel, reveals the answer, then grades their recall as Again, Hard, Good or Easy. Keyboard driven, works on a phone, and reports a summary at the end. Similar to Anki or a Leitner box.">
<style>
:root{
  --bg:#faf9f7; --fg:#1a1a1a; --muted:#6b6b6b; --line:#e2e0db;
  --card:#ffffff; --accent:#4a5d4e; --warn:#8a5a3b; --crit:#8a3b3b;
  --shadow:0 1px 3px rgba(0,0,0,.06),0 8px 24px rgba(0,0,0,.05);
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#16161a; --fg:#ecebe8; --muted:#9a9894; --line:#2e2e34;
    --card:#1e1e24; --accent:#8fae95; --warn:#d2a278; --crit:#e08585;
    --shadow:0 1px 3px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.3);
  }
}
*{box-sizing:border-box}
body{
  margin:0; padding:24px 16px 64px; background:var(--bg); color:var(--fg);
  font:16px/1.6 ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;
  display:flex; flex-direction:column; align-items:center; min-height:100vh;
}
.wrap{width:100%; max-width:620px}
header{display:flex; justify-content:space-between; align-items:baseline; gap:12px; margin-bottom:20px}
h1{font-size:1.05rem; font-weight:600; margin:0; letter-spacing:-.01em}
.count{font-size:.85rem; color:var(--muted); font-variant-numeric:tabular-nums}
.bar{height:3px; background:var(--line); border-radius:2px; overflow:hidden; margin-bottom:24px}
.bar>i{display:block; height:100%; background:var(--accent); width:0; transition:width .3s ease}
.card{
  background:var(--card); border:1px solid var(--line); border-radius:14px;
  padding:28px 24px; box-shadow:var(--shadow); min-height:180px;
  display:flex; flex-direction:column; justify-content:center;
}
.tag{
  font-size:.7rem; text-transform:uppercase; letter-spacing:.09em;
  color:var(--muted); margin-bottom:14px; display:flex; gap:8px; flex-wrap:wrap;
}
.tag b{font-weight:600}
.tag .risk-critical{color:var(--crit)}
.tag .risk-high{color:var(--warn)}
.q{font-size:1.18rem; line-height:1.5; margin:0}
.a{
  margin:20px 0 0; padding-top:18px; border-top:1px dashed var(--line);
  font-size:1.05rem; color:var(--fg);
}
.why{margin-top:10px; font-size:.9rem; color:var(--muted)}
.prompt{margin:22px 0 10px; font-size:.82rem; color:var(--muted); text-align:center}
.row{display:flex; gap:8px; flex-wrap:wrap; justify-content:center}
button{
  font:inherit; font-size:.9rem; padding:10px 16px; border-radius:9px; cursor:pointer;
  border:1px solid var(--line); background:var(--card); color:var(--fg);
  transition:transform .08s ease, border-color .15s ease;
}
button:hover{border-color:var(--accent)}
button:active{transform:translateY(1px)}
button kbd{
  font:inherit; font-size:.72rem; color:var(--muted); margin-left:7px;
  border:1px solid var(--line); border-radius:4px; padding:0 4px;
}
.primary{background:var(--accent); color:var(--bg); border-color:var(--accent); font-weight:500}
.note{
  margin-top:14px; font-size:.84rem; color:var(--warn); text-align:center;
  min-height:1.2em;
}
.done{text-align:center; padding:28px 10px}
.done h2{font-size:1.1rem; margin:0 0 6px}
.done p{color:var(--muted); font-size:.92rem; margin:6px 0}
.tally{
  display:flex; gap:18px; justify-content:center; margin:20px 0;
  font-variant-numeric:tabular-nums;
}
.tally div{text-align:center}
.tally b{display:block; font-size:1.5rem; font-weight:600}
.tally span{font-size:.72rem; color:var(--muted); text-transform:uppercase; letter-spacing:.07em}
pre{
  background:var(--card); border:1px solid var(--line); border-radius:9px;
  padding:12px; overflow-x:auto; font-size:.76rem; text-align:left;
  color:var(--muted); white-space:pre-wrap; word-break:break-all;
}
footer{margin-top:28px; font-size:.78rem; color:var(--muted); text-align:center; line-height:1.5}
.sync{margin-top:10px; font-size:.76rem; color:var(--muted); text-align:center}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>__TITLE__</h1>
    <span class="count" id="count"></span>
  </header>
  <div class="bar"><i id="bar"></i></div>
  <div id="stage"></div>
  <div class="sync" id="sync"></div>
  <footer>
    Grades are recorded here; intervals are computed by
    <code>review.py</code> at your next checkpoint.
    <code>deck.md</code> stays the source of truth.
  </footer>
</div>

<script type="application/json" id="cards">__CARDS__</script>
<script>
(function () {
  "use strict";

  var CARDS = JSON.parse(document.getElementById("cards").textContent);
  var KEY = "learning-agents:deck:" + (CARDS.deckId || "default");

  var state = { i: 0, phase: "ask", conf: null, results: [] };
  var db = null;

  // ---- persistence ------------------------------------------------------
  // localStorage is per-browser and may throw; the db, when present, is what
  // makes a review on a phone visible to the next session. Neither is assumed.
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {}
  }
  function load() {
    try {
      var raw = localStorage.getItem(KEY);
      if (raw) { var s = JSON.parse(raw); if (s && typeof s.i === "number") state = s; }
    } catch (e) {}
  }

  function syncOne(result) {
    if (!db) return;
    var id = result.cardId + "__" + result.at.replace(/[:.]/g, "-");
    try {
      db.doc("reviews/" + id).set(result).catch(function () {});
    } catch (e) {}
  }

  var syncEl = document.getElementById("sync");
  if (window.claude && typeof window.claude.use === "function") {
    window.claude.use("db").then(function (d) {
      db = d;
      if (!db) return;
      syncEl.textContent = "Synced \u2014 your next session will pick these up automatically.";
      state.results.forEach(syncOne);
    }).catch(function () {});
  }

  // ---- rendering --------------------------------------------------------
  var stage = document.getElementById("stage");
  var bar = document.getElementById("bar");
  var countEl = document.getElementById("count");

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;   // card text is never markup
    return n;
  }

  function button(label, key, cls, onClick) {
    var b = el("button", cls || "", label);
    if (key) { var k = el("kbd", null, key); b.appendChild(k); }
    b.addEventListener("click", onClick);
    return b;
  }

  function render() {
    stage.textContent = "";
    var n = CARDS.cards.length;
    countEl.textContent = state.i < n ? (state.i + 1) + " / " + n
                                      : n + " / " + n;
    bar.style.width = (n ? (state.i / n) * 100 : 100) + "%";

    if (state.i >= n) return renderDone();

    var c = CARDS.cards[state.i];
    var card = el("div", "card");

    var tag = el("div", "tag");
    if (c.node) { var nb = el("b", null, c.node); tag.appendChild(nb); }
    if (c.risk && c.risk !== "low" && c.risk !== "medium") {
      tag.appendChild(el("span", "risk-" + c.risk, c.riskWhy || c.risk));
    }
    if (tag.childNodes.length) card.appendChild(tag);

    card.appendChild(el("p", "q", c.front));

    if (state.phase !== "ask") {
      card.appendChild(el("div", "a", c.back));
      if (c.why) card.appendChild(el("div", "why", c.why));
    }
    stage.appendChild(card);

    if (state.phase === "ask") renderConfidence();
    else renderGrades();
  }

  // Confidence comes BEFORE the answer. Asked afterwards it measures nothing
  // except how reasonable the answer looked once seen.
  function renderConfidence() {
    stage.appendChild(el("p", "prompt", "How sure are you? (answer hidden until you pick)"));
    var row = el("div", "row");
    [["Sure", "1", "sure"], ["Think so", "2", "think so"],
     ["Guessing", "3", "guessing"]].forEach(function (c) {
      row.appendChild(button(c[0], c[1], "", function () {
        state.conf = c[2]; state.phase = "grade"; save(); render();
      }));
    });
    stage.appendChild(row);
  }

  function renderGrades() {
    stage.appendChild(el("p", "prompt", "How did that go?"));
    var row = el("div", "row");
    [["Again", "1", "again"], ["Hard", "2", "hard"],
     ["Good", "3", "good"], ["Easy", "4", "easy"]].forEach(function (g, idx) {
      row.appendChild(button(g[0], g[1], idx === 2 ? "primary" : "", function () {
        grade(g[2]);
      }));
    });
    stage.appendChild(row);
    stage.appendChild(el("div", "note", noteFor()));
  }

  function noteFor() {
    return state.conf === "guessing"
      ? "You guessed \u2014 a correct guess will still be recorded as Again."
      : "";
  }

  // A guess that happens to be right is not knowledge, and scheduling it as a
  // success pushes the card past the point it would have been caught. The rule
  // is enforced here rather than left to the learner to remember.
  function grade(g) {
    var c = CARDS.cards[state.i];
    var effective = g;
    if (state.conf === "guessing" && (g === "good" || g === "easy")) {
      effective = "again";
    }
    var result = {
      cardId: c.id, grade: effective, reported: g,
      confidence: state.conf, at: new Date().toISOString()
    };
    state.results.push(result);
    syncOne(result);
    state.i += 1; state.phase = "ask"; state.conf = null;
    save(); render();
  }

  function renderDone() {
    var d = el("div", "done");
    d.appendChild(el("h2", null, state.results.length
      ? "Done \u2014 " + state.results.length + " reviewed" : "Nothing due."));

    var tally = { again: 0, hard: 0, good: 0, easy: 0 };
    state.results.forEach(function (r) { tally[r.grade] = (tally[r.grade] || 0) + 1; });
    var t = el("div", "tally");
    ["again", "hard", "good", "easy"].forEach(function (k) {
      var cell = el("div");
      cell.appendChild(el("b", null, String(tally[k] || 0)));
      cell.appendChild(el("span", null, k));
      t.appendChild(cell);
    });
    if (state.results.length) d.appendChild(t);

    var downgraded = state.results.filter(function (r) {
      return r.reported !== r.grade;
    }).length;
    if (downgraded) {
      d.appendChild(el("p", null, downgraded + " correct " +
        (downgraded === 1 ? "answer was" : "answers were") +
        " recorded as Again because you were guessing."));
    }

    if (state.results.length) {
      if (db) {
        d.appendChild(el("p", null,
          "Saved. Your next session will collect these automatically."));
      } else {
        d.appendChild(el("p", null,
          "Copy this into your next session so the deck can be updated:"));
        var payload = JSON.stringify(state.results.map(function (r) {
          return { card_id: r.cardId, grade: r.grade };
        }));
        var pre = el("pre", null,
          "python3 tools/review.py learner_records grade --batch '" + payload + "'");
        d.appendChild(pre);
        d.appendChild(button("Copy", null, "primary", function () {
          navigator.clipboard.writeText(pre.textContent).then(function () {
            syncEl.textContent = "Copied.";
          }, function () {
            syncEl.textContent = "Could not copy \u2014 select the text above.";
          });
        }));
      }
    }

    var again = el("div", "row");
    again.style.marginTop = "18px";
    again.appendChild(button("Start over", null, "", function () {
      state = { i: 0, phase: "ask", conf: null, results: [] };
      save(); render();
    }));
    d.appendChild(again);
    stage.appendChild(d);
  }

  document.addEventListener("keydown", function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var n = { "1": 0, "2": 1, "3": 2, "4": 3 }[e.key];
    if (n == null) return;
    var buttons = stage.querySelectorAll(".row button");
    if (buttons[n]) { e.preventDefault(); buttons[n].click(); }
  });

  // Keep progress across a republish, which reloads every open page.
  var hot = window.claude && window.claude.hot;
  if (hot && hot.snapshot) hot.snapshot(function () { return state; });
  if (hot && hot.ready) {
    hot.ready(function (d) {
      if (d && typeof d.i === "number") state = d; else load();
      render();
    });
  } else {
    load();
    render();
  }
})();
</script>
</body>
</html>
"""


def build(records_dir: str, due_only: bool = True, title: str | None = None) -> str:
    deck_path = os.path.join(records_dir, "deck.md")
    cards, warnings = R.parse_deck(deck_path)
    now = R.today()

    selected = [c for c in cards if c.is_due(now)] if due_only else list(cards)

    def rank(c):
        level, _ = srs.decay_risk(c.days_overdue(now) + c.interval,
                                  c.interval, c.reviews, c.failures)
        return ({"critical": 0, "high": 1, "medium": 2, "low": 3}[level],
                -c.days_overdue(now))
    selected.sort(key=rank)

    payload = {"deckId": os.path.basename(os.path.abspath(records_dir)),
               "generated": now.isoformat(), "cards": []}
    for c in selected:
        level, why = srs.decay_risk(c.days_overdue(now) + c.interval,
                                    c.interval, c.reviews, c.failures)
        payload["cards"].append({
            "id": c.card_id, "front": c.front, "back": c.back,
            "node": c.node, "risk": level,
            "riskWhy": why if level in ("critical", "high") else "",
        })

    # Card text goes in as JSON inside a <script type="application/json">, which
    # is the one place a value is not markup. `<` is escaped so a card
    # containing "</script>" cannot close the block early.
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    page_title = title or f"{payload['deckId']} \u2014 review"
    out = TEMPLATE.replace("__CARDS__", data)
    out = out.replace("__TITLE__", html.escape(page_title))
    if warnings:
        print("\n".join(f"  ! {w}" for w in warnings), file=sys.stderr)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    records_dir = argv[0]
    out = None
    title = None
    if "-o" in argv:
        out = argv[argv.index("-o") + 1]
    if "--title" in argv:
        title = argv[argv.index("--title") + 1]
    html_text = build(records_dir, due_only="--all" not in argv, title=title)
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(html_text)
        print(f"wrote {out} ({len(html_text)} bytes)")
    else:
        sys.stdout.write(html_text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
