---
name: drill
description: >
  Build and run practice for facts and procedures — flashcards with spaced repetition, timed speed drills, and published review decks. Use when a node is understood but not yet fast or reliable, when cards are due for review, or when the learner asks to practice, drill, review, or test retention. Also use at session checkpoint to create cards for facts just established. Trigger on "flashcards", "drill", "practice", "review", "cards due", "quiz me on", or "I keep forgetting".
---

# Drill

Practice makes established knowledge **instant**. It does not establish anything.

## The hard prerequisite

**Never drill an unestablished node.**

A card or drill built before the concept is understood produces exactly the memorized-and-rotting knowledge the whole method exists to prevent. Speed on a procedure the learner cannot justify survives only until the problem changes shape.

Check `learner_records/mastery.md` first. If `understanding` isn't marked for the node, stop and send it back to the `teach` skill.

## Cards or drills?

| | Flashcard | Speed drill |
|---|---|---|
| Trains | facts, definitions, correspondences | procedures, execution |
| Example | "what is setup time?" | "minimise this K-map" |
| Measured by | recall after a gap | count × time × accuracy |
| Spec | `pedagogy/formats/flashcard.md` | `pedagogy/formats/drill.md` |

Read the format spec before generating either.

## Flashcards

Stored in `learner_records/deck.md`, which is the source of truth.

```markdown
### card-id: fsm-s2-meaning
- **Front:** In the 1-0-1 detector, what does state S2 mean?
- **Back:** Seen `1`, then `0` — one input away from firing.
- **Node:** fsm-state-encoding
- **Created:** 2026-07-07
- **Due:** 2026-09-20
- **Interval:** 6d
- **Ease:** 2.5
- **History:** 2026-07-07 new · 2026-09-14 good
```

**Writing rules:** one fact per card — an "and" on the back means two cards. The front must be answerable without the deck's context. No caveats on the back; a back needing "well, usually…" means the node hasn't reached understanding. **Prefer the learner's own phrasing** from session transcripts — self-generated wording is recalled measurably better than supplied wording.

**Scheduling (SM-2):** new card starts 1d / ease 2.5; first Good → 6d.

| Grade | Effect |
|---|---|
| Again | interval → 1d; ease − 0.20 |
| Hard | interval × 1.2; ease − 0.15 |
| Good | interval × ease |
| Easy | interval × ease × 1.3; ease + 0.15 |

Ease floors at 1.3.

**Do not do this arithmetic yourself, and never edit `Due`, `Interval` or `Ease`
by hand.** The scheduler is code:

```bash
python3 tools/review.py learner_records due --json          # what to ask, ranked by decay risk
python3 tools/review.py learner_records grade <card-id> good # persist one grading
python3 tools/review.py learner_records grade --batch '[{"card_id":"x","grade":"again"}]'
```

The first version of this system specified the table above and nothing executed
it. Eleven cards sat at their seed values for three months while the node two of
them drill regressed twice. A model recomputing intervals by hand each session
reproduces that failure slowly instead of quickly — it is the persistence that
matters, not the arithmetic.

`due --json` ranks by decay risk rather than by date, so a never-reviewed card on
a node that has already regressed comes before one merely a day overdue. Ask in
the order it gives you.

**Collect a confidence rating before revealing each answer** (`sure` / `think so`
/ `guessing`, per `pedagogy/techniques.md` Part 2). Grade a guessed-and-correct
answer as `again` — it is not knowledge, and scheduling it as a success pushes
the card out past the point where it would have been caught.

**Three `Again`s running is not a card problem — it's a node problem.** Pull the card from rotation, note it in the misconception log, and send the node back through the teaching loop. Repetition cannot fix a concept that was never established.

## Speed drills

Stored in `learner_records/drills/`.

**Vary the surface, fix the procedure** — eight identical-shaped items train pattern-matching on that shape, not the procedure. 8–12 items, each under ~60s at target speed; longer means it's a lab.

**Interleave once two procedures are separately solid.** Mix them in one set,
shuffled, without announcing which is which, so the learner has to identify the
procedure before running it. Blocked practice hides that step and selection is
most of the real difficulty. Warn them it will feel worse and score lower than
practising one at a time — it does, and it retains better. See
`pedagogy/techniques.md` Part 3.

**Always record a baseline before setting a target.** A target invented without one is either trivially met or demoralising, and you can't tell which in advance.

**Accuracy floor (≥85%) before any speed target.** Speed at 60% accuracy is guessing quickly.

Run it: state the target aloud, time the whole set (never per-item — that induces the anxiety that destroys fluency), score after with no mid-set feedback, record the run, and **say the delta out loud.** Visible improvement is the entire emotional payload of this format.

**Fluency counts only when the target is hit on a *later* day.** Then mark `practice` in the aspect matrix and **retire the drill** — a drill kept past fluency trains the learner to associate sessions with busywork.

## Published decks

**This is the highest-leverage thing in the skill, and the reason review never
happened.** Reviewing required starting an agent session, and five minutes of
flashcards is not worth a session — so across six months the deck was
specified, scheduled, and never once opened. A link that works on a phone
removes that cost entirely.

Generate the page from the deck:

```bash
python3 tools/deck_page.py learner_records -o /tmp/deck.html --title "<topic> — review"
```

One self-contained HTML file, no external requests, ordered by decay risk
rather than by date. It asks for confidence before revealing each answer, and
**records a guessed-and-correct answer as `Again` in code** rather than relying
on the learner to remember the rule.

Create it as an artifact with `publish_files`, then declare the `db` capability
(`{"db": {}}`). With `db` declared, grades sync off the page, and at the next
session you collect them without any copy-paste:

```
db_list(slug, "reviews")            # each doc: cardId, grade, confidence, at
python3 tools/review.py learner_records grade --batch '[{"card_id":"…","grade":"…"}]'
```

Without `db` — any other runtime — the page falls back to browser storage and
shows the exact `grade --batch` command to paste back. `claude.use()` resolving
null is the documented way to detect that, so one file covers both.

**The page never computes SM-2.** It records what was graded; `tools/srs.py`
remains the only scheduler. Two implementations of the same arithmetic drift,
and a drifting scheduler is the failure this whole toolchain exists to fix.

`deck.md` remains the source of truth. Regenerate the page after a checkpoint
rather than editing it.

## Where drills belong in a session

A drill on an already-established node is a near-guaranteed win that produces a visibly improved number — which makes it the natural **session closer** (`pedagogy/calibration-and-affect.md`). Use it to satisfy "never end on a miss."

Due cards are reviewed at **session start**, before new material. It takes minutes and is the single highest-leverage habit in the system.
