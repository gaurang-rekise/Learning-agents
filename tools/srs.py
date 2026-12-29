"""Spaced repetition scheduling (SM-2) and gap-driven decay.

`pedagogy/formats/flashcard.md` has specified this arithmetic since day one.
Nothing performed it. Every card in the one real deck sat frozen at its seed
values for three months while the node it drilled regressed twice. Prose that
describes a computation is not a computation -- this module is the fix.
"""

from __future__ import annotations

import datetime as _dt

MIN_EASE = 1.3
DEFAULT_EASE = 2.5
GRADES = ("again", "hard", "good", "easy")

# grade -> (interval multiplier or None for a fixed reset, ease delta)
_RULES = {
    "again": (None, -0.20),
    "hard":  (1.2,  -0.15),
    "good":  (0.0,   0.00),   # 0.0 means "multiply by ease"
    "easy":  (1.3,   0.15),   # multiply by ease, then by this
}


def schedule(grade: str, interval: int, ease: float,
             reviews: int = 0) -> tuple[int, float]:
    """Apply one grading. Returns (next_interval_days, next_ease)."""
    g = grade.strip().lower()
    if g not in _RULES:
        raise ValueError(f"unknown grade {grade!r}; expected one of {GRADES}")

    mult, d_ease = _RULES[g]
    ease = max(MIN_EASE, round(ease + d_ease, 2))

    if g == "again":
        return 1, ease
    if reviews == 0:
        # First successful recall of a new card goes straight to 6 days;
        # multiplying a 1-day interval by ease would under-space it badly.
        base = 6
        return (int(round(base * 1.3)) if g == "easy" else base), ease
    if g == "hard":
        nxt = interval * mult
    elif g == "good":
        nxt = interval * ease
    else:
        nxt = interval * ease * mult
    return max(1, int(round(nxt))), ease


def retention(days_since_review: int, interval: int) -> float:
    """Crude recall estimate: exponential forgetting over the scheduled interval.

    At exactly the due date this returns ~0.9, which is the retention SM-2
    schedules for. It is a heuristic for ranking risk, not a claim about memory.
    """
    if interval <= 0:
        interval = 1
    import math
    return math.exp(-days_since_review / (interval / 0.105))


def decay_risk(days_since_review: int, interval: int, reviews: int,
               regressions: int = 0) -> tuple[str, str]:
    """Classify how likely a fact has been lost. Returns (level, reason)."""
    if reviews == 0:
        if regressions:
            return "critical", (
                f"never reviewed, and the underlying node has regressed "
                f"{regressions}\u00d7")
        return "high", "never reviewed since it was created"

    r = retention(days_since_review, interval)
    if regressions and r < 0.8:
        return "critical", (
            f"est. recall {r:.0%}, and this node has regressed {regressions}\u00d7")
    if r < 0.5:
        return "high", f"est. recall {r:.0%}"
    if r < 0.8:
        return "medium", f"est. recall {r:.0%}"
    return "low", f"est. recall {r:.0%}"


def gap_days(last: _dt.date | None, now: _dt.date | None = None) -> int:
    if last is None:
        return 0
    return max(0, ((now or _dt.date.today()) - last).days)


def gap_severity(days: int) -> str:
    """How much a break between sessions should change the session's shape."""
    if days <= 7:
        return "none"
    if days <= 21:
        return "moderate"
    if days <= 56:
        return "long"
    return "severe"


GAP_ADVICE = {
    "none": "",
    "moderate": (
        "Re-confirm the previous floor before building on it; a fortnight is "
        "enough for a recently-repaired node to soften."),
    "long": (
        "Treat every located edge as a hypothesis, not a fact. Re-probe before "
        "planning, and expect at least one node to need repair."),
    "severe": (
        "Assume nothing survived unreviewed. Re-probe the foundations first, "
        "and run any owed cold re-test BEFORE work that would prime it -- "
        "translating a transition table primes the transitions it tests."),
}
