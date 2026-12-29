#!/usr/bin/env python3
"""Produce the session-start digest for a learner archive.

This replaces the hook's hand-rolled greps. It exists because that approach
failed in the specific way the system is meant to prevent: the misconception
log's format drifted and the hook silently stopped reporting any owed re-test.
Here, anything unparseable is reported as a warning rather than dropped.

Usage:  status.py <records-dir> [--json]
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import records as R        # noqa: E402
import srs                 # noqa: E402


def collect(records_dir: str, now: _dt.date | None = None) -> dict:
    now = now or R.today()
    out: dict = {"warnings": []}

    profile = R.read(os.path.join(records_dir, "profile.md"))
    m = re.search(r"\*\*Target Outcome:\*\*\s*(.+)", profile)
    out["goal"] = m.group(1).strip() if m else None
    gaps = re.search(r"\*\*Gaps:?\*\*:?\s*\n((?:[ \t]+[-*].+\n?)+)", profile)
    out["gaps"] = [
        re.sub(r"^\s*[-*]\s*", "", ln).strip().rstrip(".")
        for ln in gaps.group(1).strip().splitlines() if ln.strip()
    ] if gaps else []

    roadmap = R.read(os.path.join(records_dir, "roadmap.md"))
    m = re.search(r"^##\s*Current Status:\s*(.+)$", roadmap, re.M)
    out["roadmap"] = m.group(1).strip() if m else None

    name, date = R.last_session(records_dir)
    out["last_session"] = name
    out["last_session_date"] = date.isoformat() if date else None
    out["gap_days"] = srs.gap_days(date, now)
    out["gap_severity"] = srs.gap_severity(out["gap_days"])

    out["entry_point"] = None
    if name:
        body = R.read(os.path.join(records_dir, "sessions", name))
        m = re.search(r"##\s*Next Session Entry Point\s*\n(.+?)(?=\n##\s|\Z)",
                      body, re.S)
        if m:
            out["entry_point"] = m.group(1).strip()
        else:
            out["warnings"].append(f"{name} has no Next Session Entry Point")

    nodes, misc, warn = R.parse_mastery(os.path.join(records_dir, "mastery.md"))
    out["warnings"] += warn
    out["nodes"] = len(nodes)
    out["aspect_gaps"] = {
        a: sum(1 for n in nodes if not n.has(a)) for a in R.ASPECTS
    }
    out["owed_retests"] = [
        {"n": mc.number, "text": mc.text[:110], "undated": mc.undated,
         "due": mc.retest_date.isoformat() if mc.retest_date else None}
        for mc in misc if mc.retest_owed
    ]

    cards, warn = R.parse_deck(os.path.join(records_dir, "deck.md"))
    out["warnings"] += warn
    out["cards_total"] = len(cards)
    due = [c for c in cards if c.is_due(now)]
    out["cards_due"] = len(due)
    out["cards_never_reviewed"] = sum(1 for c in cards if c.reviews == 0)

    risks = []
    for c in due:
        since = c.days_overdue(now) + c.interval
        level, why = srs.decay_risk(since, c.interval, c.reviews, c.failures)
        if level in ("critical", "high"):
            risks.append({"card": c.card_id, "node": c.node,
                          "level": level, "why": why})
    risks.sort(key=lambda r: (r["level"] != "critical", r["card"]))
    out["at_risk"] = risks
    return out


def render(d: dict) -> str:
    # Render whenever the archive has anything to say. An earlier version
    # gated on goal/session/cards alone, so a partially-populated archive
    # holding an overdue re-test rendered nothing at all -- silence in exactly
    # the case the digest exists for.
    if not any([d.get("goal"), d.get("roadmap"), d.get("last_session"),
                d.get("cards_total"), d.get("nodes"), d.get("owed_retests"),
                d.get("warnings")]):
        return ""
    L: list[str] = ["## Learner state restored", ""]
    if d["goal"]:
        L.append(f"**Goal:** {d['goal']}")
    if d["roadmap"]:
        L.append(f"**Roadmap position:** {d['roadmap']}")
    if d["gaps"]:
        L.append("**Open gaps in profile:** " + "; ".join(d["gaps"]))

    sev = d["gap_severity"]
    if sev != "none":
        L += ["", f"**\u26a0 {d['gap_days']} days since {d['last_session']}** "
                  f"({sev} gap). {srs.GAP_ADVICE[sev]}"]

    if d["owed_retests"]:
        L += ["", "**\u26a0 Owed re-tests \u2014 run before new material:**"]
        for r in d["owed_retests"]:
            when = "no date recorded" if r["undated"] else f"due {r['due']}"
            L.append(f"- #{r['n']} ({when}): {r['text']}")

    if d["at_risk"]:
        L += ["", "**\u26a0 At risk of being lost:**"]
        for r in d["at_risk"][:6]:
            tag = "CRITICAL" if r["level"] == "critical" else "high"
            L.append(f"- `{r['card']}` [{tag}] \u2014 {r['why']}")

    if d["cards_due"]:
        never = d["cards_never_reviewed"]
        extra = f", {never} never reviewed" if never else ""
        L += ["", f"**{d['cards_due']} of {d['cards_total']} cards due**{extra} "
                  f"\u2014 review before new material (`drill` skill)."]

    if d["entry_point"]:
        L += ["", f"**Entry point from {d['last_session']}:**", d["entry_point"]]
        if sev in ("long", "severe") and d["owed_retests"]:
            L += ["", "> This entry point was written for a short gap. With an "
                      "owed cold re-test outstanding, run that re-test FIRST \u2014 "
                      "work that rehearses the same material would prime it and "
                      "destroy the reading."]

    gapless = [a for a, n in d["aspect_gaps"].items()
               if d["nodes"] and n == d["nodes"]]
    if gapless:
        L += ["", f"**Systematic hole:** no node has evidence for "
                  f"{', '.join(gapless)}. Fix the routine, not the node."]

    if d["warnings"]:
        L += ["", "**Archive warnings (records may need repair):**"]
        L += [f"- {w}" for w in d["warnings"][:5]]

    L += ["", "*Records in `learner_records/`. Method in `pedagogy/`. "
              "Run the `teach` skill for a session.*"]
    return "\n".join(L)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    records_dir = argv[0]
    if not os.path.isdir(records_dir):
        return 0
    data = collect(records_dir)
    if "--json" in argv:
        print(json.dumps(data, indent=2))
    else:
        text = render(data)
        if text:
            print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
