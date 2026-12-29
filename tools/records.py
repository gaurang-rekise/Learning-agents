"""Parse and write the learner archive.

The archive is markdown on purpose: a learner must be able to read and edit it
without tooling, and it has to work under any model, not just Claude. But that
makes it easy for the written format to drift away from what the readers expect
-- which happened. Sessions 4-6 rewrote the misconception log's Re-test column
from bare dates into prose, and the SessionStart hook, which grepped for
`re-test: YYYY-MM-DD`, silently stopped seeing any of them. The single most
important owed action became invisible at exactly the moment it mattered.

So the rule here: READ FORGIVINGLY, WRITE STRICTLY. Parsers accept what sessions
actually produce, and anything they cannot read is reported rather than dropped.
Silence is the one outcome that is never acceptable -- an unparseable re-test is
still a re-test, and is surfaced as owed-with-unknown-date rather than skipped.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
from dataclasses import dataclass, field

ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")


def today() -> _dt.date:
    return _dt.date.today()


def parse_date(text: str) -> _dt.date | None:
    """First ISO date in `text`, or None. Never raises."""
    if not text:
        return None
    m = ISO.search(text)
    if not m:
        return None
    try:
        return _dt.date.fromisoformat(m.group(1))
    except ValueError:
        return None


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


# --------------------------------------------------------------------------
# deck.md
# --------------------------------------------------------------------------

@dataclass
class Card:
    card_id: str
    front: str = ""
    back: str = ""
    node: str = ""
    created: _dt.date | None = None
    due: _dt.date | None = None
    interval: int = 1
    ease: float = 2.5
    history: str = ""
    raw: str = ""

    @property
    def reviews(self) -> int:
        """How many times this card has actually been graded.

        `new` is not a review, and a note that the fact was missed in a live
        quiz is not a review either -- it says the card exists and the fact was
        wrong, which is the opposite of evidence that the card is working.
        """
        if not self.history:
            return 0
        parts = re.split(r"[;\u00b7]", self.history)
        return sum(
            1 for p in parts
            if re.search(r"\b(again|hard|good|easy)\b", p, re.I)
        )

    @property
    def failures(self) -> int:
        """Times this card's fact was recorded as missed.

        A node that has been got wrong before is not the same risk as one that
        never has, so this feeds decay ranking directly.
        """
        if not self.history:
            return 0
        return len(re.findall(r"\b(fail\w*|missed|regress\w*|wrong)\b",
                              self.history, re.I))

    def is_due(self, on: _dt.date | None = None) -> bool:
        return self.due is not None and self.due <= (on or today())

    def days_overdue(self, on: _dt.date | None = None) -> int:
        if self.due is None:
            return 0
        return max(0, ((on or today()) - self.due).days)


CARD_SPLIT = re.compile(r"^###\s*card-id:\s*", re.M)
FIELD = r"^-\s*\*\*{}:?\*\*\s*(.*)$"


def _field(block: str, name: str) -> str:
    m = re.search(FIELD.format(name), block, re.M)
    return m.group(1).strip() if m else ""


def parse_deck(path: str) -> tuple[list[Card], list[str]]:
    """Return (cards, warnings). Warnings name blocks that could not be read."""
    text = read(path)
    cards: list[Card] = []
    warnings: list[str] = []
    if not text:
        return cards, warnings

    for block in CARD_SPLIT.split(text)[1:]:
        card_id = block.splitlines()[0].strip() if block.strip() else ""
        if not card_id:
            warnings.append("a card block has no card-id")
            continue
        interval_raw = _field(block, "Interval")
        ease_raw = _field(block, "Ease")
        try:
            interval = int(re.sub(r"[^0-9]", "", interval_raw) or 1)
        except ValueError:
            interval = 1
            warnings.append(f"{card_id}: unreadable Interval {interval_raw!r}")
        try:
            ease = float(re.sub(r"[^0-9.]", "", ease_raw) or 2.5)
        except ValueError:
            ease = 2.5
            warnings.append(f"{card_id}: unreadable Ease {ease_raw!r}")

        due = parse_date(_field(block, "Due"))
        if not due:
            warnings.append(f"{card_id}: no readable Due date")
        cards.append(Card(
            card_id=card_id,
            front=_field(block, "Front"),
            back=_field(block, "Back"),
            node=_field(block, "Node"),
            created=parse_date(_field(block, "Created")),
            due=due,
            interval=interval,
            ease=ease,
            history=_field(block, "History"),
            raw=block,
        ))
    return cards, warnings


def update_card(path: str, card_id: str, *, due: _dt.date, interval: int,
                ease: float, history_entry: str) -> bool:
    """Rewrite one card's scheduling fields in place. True if it was found."""
    text = read(path)
    if not text:
        return False
    blocks = CARD_SPLIT.split(text)
    if len(blocks) < 2:
        return False

    head, rest = blocks[0], blocks[1:]
    out, found = [head], False
    for block in rest:
        this_id = block.splitlines()[0].strip() if block.strip() else ""
        if this_id == card_id:
            found = True
            block = re.sub(FIELD.format("Due"),
                           f"- **Due:** {due.isoformat()}", block, count=1, flags=re.M)
            block = re.sub(FIELD.format("Interval"),
                           f"- **Interval:** {interval}d", block, count=1, flags=re.M)
            block = re.sub(FIELD.format("Ease"),
                           f"- **Ease:** {ease:.2f}", block, count=1, flags=re.M)
            existing = _field(block, "History")
            merged = f"{existing} \u00b7 {history_entry}" if existing else history_entry
            block = re.sub(FIELD.format("History"),
                           "- **History:** " + merged.replace("\\", "\\\\"),
                           block, count=1, flags=re.M)
        out.append(block)

    if found:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("### card-id: ".join(out))
    return found


# --------------------------------------------------------------------------
# mastery.md
# --------------------------------------------------------------------------

ASPECTS = ("discovery", "understanding", "practice", "application")


@dataclass
class Node:
    node_id: str
    aspects: dict = field(default_factory=dict)   # aspect -> ("x"|"~"|"-", evidence)

    def has(self, aspect: str) -> bool:
        return self.aspects.get(aspect, ("-", ""))[0] == "x"

    @property
    def last_evidence(self) -> _dt.date | None:
        dates = [parse_date(ev) for _m, ev in self.aspects.values()]
        dates = [d for d in dates if d]
        return max(dates) if dates else None


@dataclass
class Misconception:
    number: str
    text: str
    caught: _dt.date | None
    status: str
    retest_raw: str

    @property
    def closed(self) -> bool:
        """Is this misconception settled?

        Only an affirmative marker counts. Status cells are prose, and the
        honest ones say things like "Not yet closed: same-session passes are
        not sufficient" -- a bare search for the word "closed" reads that as
        closed and drops the most important re-test on the board. Negations
        are stripped before looking.
        """
        text = re.sub(r"\b(not|never|isn'?t|aren'?t|cannot|can'?t)\s+"
                      r"(yet\s+)?(be\s+|been\s+)?(considered\s+|marked\s+)?closed\b",
                      " ", self.status, flags=re.I)
        return bool(re.search(r"\bclos(ed|ing)\b", text, re.I))

    @property
    def retest_date(self) -> _dt.date | None:
        return parse_date(self.retest_raw)

    @property
    def retest_owed(self) -> bool:
        """Is a re-test outstanding?

        A closed misconception owes nothing. Otherwise an empty cell ("-", "n/a")
        owes nothing, a date owes once it arrives, and ANYTHING ELSE -- prose
        like "cold re-test at the start of next session" -- owes now. Undated
        prose is the case that silently vanished before; the safe reading is
        that it is owed, not that it does not exist.
        """
        if self.closed:
            return False
        cell = self.retest_raw.strip().strip("*").strip()
        if not cell or cell in {"-", "\u2014", "--", "n/a", "none"}:
            return False
        d = self.retest_date
        return d <= today() if d else True

    @property
    def undated(self) -> bool:
        return self.retest_owed and self.retest_date is None


NODE_SPLIT = re.compile(r"^###\s+", re.M)
ASPECT_ROW = re.compile(
    r"^\|\s*(discovery|understanding|practice|application)\s*\|\s*`?([x~\-])`?\s*\|\s*(.*?)\s*\|",
    re.M | re.I)


def parse_mastery(path: str) -> tuple[list[Node], list[Misconception], list[str]]:
    text = read(path)
    nodes: list[Node] = []
    misconceptions: list[Misconception] = []
    warnings: list[str] = []
    if not text:
        return nodes, misconceptions, warnings

    body = text.split("## Misconception log")[0]
    for block in NODE_SPLIT.split(body)[1:]:
        node_id = block.splitlines()[0].strip()
        if not node_id or node_id.lower().startswith("card-id"):
            continue
        aspects = {
            m.group(1).lower(): (m.group(2).lower(), m.group(3))
            for m in ASPECT_ROW.finditer(block)
        }
        if aspects:
            nodes.append(Node(node_id=node_id, aspects=aspects))

    if "## Misconception log" in text:
        section = text.split("## Misconception log", 1)[1].split("\n## ", 1)[0]
        for line in section.splitlines():
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 5:
                continue
            if cells[0].lower() in {"#", ""} or set(cells[0]) <= set("-: "):
                continue
            misconceptions.append(Misconception(
                number=cells[0], text=cells[1],
                caught=parse_date(cells[2]), status=cells[3],
                retest_raw=cells[4],
            ))
        if not misconceptions and section.strip():
            warnings.append("misconception log present but no rows parsed")

    return nodes, misconceptions, warnings


def last_session(records: str) -> tuple[str | None, _dt.date | None]:
    """Newest dated session log. _TEMPLATE.md and friends are not sessions."""
    import glob
    pat = os.path.join(records, "sessions",
                       "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]_*.md")
    files = sorted(glob.glob(pat))
    if not files:
        return None, None
    newest = files[-1]
    return os.path.basename(newest), parse_date(os.path.basename(newest))
