#!/usr/bin/env python3
"""Apply flashcard gradings to deck.md, and list what is due.

The `drill` skill grades cards during a session; this is what makes that
grading persist. Without it the deck is a list of facts with decorative
scheduling fields, which is exactly what it had become.

Usage:
  review.py <records-dir> due [--json] [--limit N]
  review.py <records-dir> grade <card-id> <again|hard|good|easy> [--date YYYY-MM-DD]
  review.py <records-dir> grade --batch '<json>'
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import records as R   # noqa: E402
import srs            # noqa: E402


def cmd_due(deck_path: str, argv: list[str]) -> int:
    cards, warnings = R.parse_deck(deck_path)
    now = R.today()
    due = [c for c in cards if c.is_due(now)]
    # Most-decayed first: a card never reviewed on a node that has regressed
    # is worth more than one merely a day overdue.
    def key(c):
        level, _ = srs.decay_risk(c.days_overdue(now) + c.interval,
                                  c.interval, c.reviews, c.failures)
        return ({"critical": 0, "high": 1, "medium": 2, "low": 3}[level],
                -c.days_overdue(now))
    due.sort(key=key)

    if "--limit" in argv:
        try:
            due = due[:int(argv[argv.index("--limit") + 1])]
        except (IndexError, ValueError):
            pass

    if "--json" in argv:
        print(json.dumps({
            "due": [{"card_id": c.card_id, "front": c.front, "back": c.back,
                     "node": c.node, "interval": c.interval, "ease": c.ease,
                     "reviews": c.reviews, "failures": c.failures,
                     "days_overdue": c.days_overdue(now)} for c in due],
            "total": len(cards), "warnings": warnings,
        }, indent=2))
        return 0

    if not due:
        print(f"Nothing due. {len(cards)} card(s) in the deck.")
        return 0
    print(f"{len(due)} of {len(cards)} card(s) due:\n")
    for c in due:
        level, why = srs.decay_risk(c.days_overdue(now) + c.interval,
                                    c.interval, c.reviews, c.failures)
        print(f"  [{level:8}] {c.card_id}  ({why})")
        print(f"             Q: {c.front}")
    for w in warnings:
        print(f"  ! {w}", file=sys.stderr)
    return 0


def apply_grade(deck_path: str, card_id: str, grade: str,
                on: _dt.date | None = None) -> dict:
    on = on or R.today()
    cards, _ = R.parse_deck(deck_path)
    card = next((c for c in cards if c.card_id == card_id), None)
    if card is None:
        raise KeyError(f"no card with id {card_id!r} in {deck_path}")

    interval, ease = srs.schedule(grade, card.interval, card.ease, card.reviews)
    due = on + _dt.timedelta(days=interval)
    R.update_card(deck_path, card_id, due=due, interval=interval, ease=ease,
                  history_entry=f"{on.isoformat()} {grade.lower()}")
    return {"card_id": card_id, "grade": grade.lower(), "interval": interval,
            "ease": ease, "due": due.isoformat(),
            "was": {"interval": card.interval, "ease": card.ease,
                    "reviews": card.reviews}}


def cmd_grade(deck_path: str, argv: list[str]) -> int:
    on = None
    if "--date" in argv:
        on = R.parse_date(argv[argv.index("--date") + 1])

    if "--batch" in argv:
        payload = json.loads(argv[argv.index("--batch") + 1])
        results = []
        for item in payload:
            try:
                results.append(apply_grade(deck_path, item["card_id"],
                                           item["grade"], on))
            except (KeyError, ValueError) as exc:
                results.append({"card_id": item.get("card_id"),
                                "error": str(exc)})
        print(json.dumps(results, indent=2))
        return 0 if all("error" not in r for r in results) else 1

    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        result = apply_grade(deck_path, argv[0], argv[1], on)
    except (KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"{result['card_id']}: {result['grade']} \u2192 "
          f"{result['interval']}d (ease {result['ease']:.2f}), "
          f"due {result['due']}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    records_dir, command = argv[0], argv[1]
    deck_path = os.path.join(records_dir, "deck.md")
    if not os.path.exists(deck_path):
        print(f"no deck at {deck_path}", file=sys.stderr)
        return 1
    if command == "due":
        return cmd_due(deck_path, argv[2:])
    if command == "grade":
        return cmd_grade(deck_path, argv[2:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
