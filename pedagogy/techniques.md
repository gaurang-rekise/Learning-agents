# Learning Techniques

The method in `teaching-method.md` says how to build a node. This file says which
*study techniques* the system commits to, which it deliberately refuses, and —
for each one it commits to — where it is actually implemented.

That last column exists because this system has already shipped a technique that
was specified and never performed. `formats/flashcard.md` described SM-2
scheduling in full from the beginning; no code computed it, no agent applied it,
and the one real deck recorded eleven cards and zero reviews across six months.
**A technique with no row in the "Implemented by" column is a technique the
system does not have**, however well this directory describes it.

---

## Part 1 — The registry

| Technique | What it is | Implemented by | Status |
|---|---|---|---|
| **Retrieval practice** | Recall from memory rather than review notes | `formats/quiz.md`, `formats/flashcard.md` | Live |
| **Spaced repetition** | Expanding intervals, scheduled from performance | `formats/flashcard.md` + `tools/srs.py` | Live |
| **Elaborative interrogation** | Answer *why* a fact is true, not just that it is | `teaching-method.md` principle ii | Live |
| **Self-explanation** | Explain in your own words to an imagined novice | `formats/explanation.md` | Live |
| **Worked examples** | Study a full solved instance before solving one | `formats/exposition.md` | Live |
| **Desirable difficulty** | Hold success in a band below mastery | `calibration-and-affect.md` | Live |
| **Generation before instruction** | Attempt before being told, even failing | `session-shape.md` Phase 1 | Live |
| **Dual coding** | Pair verbal with spatial representation | `visualize` binding | Live (teacher-drawn) |
| **Note-taking** | The learner writes the account, in their words | `formats/notes.md` | Live |
| **Confidence calibration** | Rate certainty *before* the answer is revealed | Part 2 below | Live |
| **Interleaving** | Mix procedures so the learner must first identify which applies | Part 3 below | Live |
| **Concrete-to-abstract** | Instances first, the general rule named afterwards | `teaching-method.md` | Live |
| Rereading / highlighting | Passive re-exposure | — | **Refused.** Produces fluency that feels like knowledge and is not. If a learner reports studying this way, treat their self-assessment as uncalibrated. |
| Learning styles | Matching delivery to a "visual/auditory learner" | — | **Refused.** No reliable effect. Choose the representation that fits *the idea* — spatial ideas get diagrams because they are spatial. |
| Massed practice | Many repetitions of one thing in one sitting | — | **Refused** as a substitute for spacing. Permitted only to cross an accuracy floor before spacing begins. |

---

## Part 2 — Confidence calibration

**Every graded question asks for a confidence rating before the answer is
revealed.** Three levels, no more:

- **sure** — I would bet on this
- **think so** — more likely right than not
- **guessing** — I picked the least-wrong-looking one

This is not politeness. It converts each answer from one bit into two, and the
second bit is the one that predicts whether the knowledge will survive.

| | Correct | Wrong |
|---|---|---|
| **sure** | Solid. Space it out. | **The dangerous cell.** |
| **think so** | Real but fragile. Keep the interval short. | Ordinary gap. Teach it. |
| **guessing** | Lucky. Treat as a miss for scheduling. | Honest unknown. Cheapest to fix. |

**Confident-and-wrong is the cell that matters.** A learner who knows they do
not know will ask. A learner certain of a wrong model will build on it, and the
error surfaces much later as an unexplained failure in something else — which is
precisely how this system's one real course lost ten weeks. The misconception
("state = last symbol seen") was held with total confidence, passed casual
checks, and was only caught when a downstream exercise broke.

So:

- Confident-and-wrong goes in the misconception log **with the confidence
  recorded**, not just the wrong answer. It is a different defect from a gap and
  needs a different repair: not more explanation, but a case the learner's model
  cannot account for.
- Confident-and-wrong schedules a **cold re-test in a later session**. Same-day
  repair confirms nothing; the learner has just been told the answer.
- Guessing-and-right is logged as a **miss** for scheduling. It is not knowledge.
- Do not reward or wince at the rating itself. The moment a learner reads
  confidence as a performance, it stops measuring anything.

"I don't know" remains a distinct, never-wrong response and stays excluded from
the success-rate calculation (see `calibration-and-affect.md`).

---

## Part 3 — Interleaving

`formats/drill.md` already requires varied surfaces within a single procedure.
That is variability, and it is necessary but not sufficient.

**Interleaving is the next thing: mixing items from *different* procedures in one
session, so the learner must decide which applies before applying it.**

The difference matters because blocked practice hides a step. Twelve K-maps in a
row means choosing the method once and executing it twelve times. In any real
use — an exam, a design, a debugging session — nothing announces which method
applies, and selection is most of the difficulty. Blocked practice feels better
and performs worse: it produces higher accuracy during the session and lower
retention afterwards. Expect the learner to dislike it, and say why in advance.

**When to interleave**

- Only once **each** procedure individually clears its accuracy floor. Mixing
  things that are not yet separately solid produces interference, not
  discrimination.
- Especially when two procedures are **confusable** — similar notation, similar
  surface, different rules. Those pairs are where selection errors live.
- Not during first establishment of a node. Interleaving is a practice
  technique, not a teaching one.

**How**

Draw from at least two procedures in a ratio near 1:1 and shuffle. Do not
announce which is which. When the learner misapplies a procedure, the diagnosis
is about **selection**, not execution — ask what made them choose it, because the
cue they used is the thing to correct.

---

## Part 4 — Choosing

Given a node and an aspect that lacks evidence (`learning-aspects.md`):

| Aspect missing | Reach for |
|---|---|
| discovery | exposition, a concrete instance, a diagram |
| understanding | elaborative interrogation, self-explanation, quiz |
| practice | flashcards for facts, drills for procedures, interleaving once each is solid |
| application | project, unlabelled transfer, teaching it to someone else |

When several would work, prefer the one that **produces an artifact the learner
wrote** — notes, an explanation, a diagram they drew. Generating something is a
stronger memory event than selecting an option, and it leaves evidence a later
session can re-read and test against.
