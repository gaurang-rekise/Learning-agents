# tools/

The only executable code in this repository. Stdlib Python, no dependencies,
provider-neutral — these are plain CLIs any orchestrator can shell out to, not
a Claude binding.

| Module | Does |
|---|---|
| `records.py` | Parse and write `deck.md` and `mastery.md` |
| `srs.py` | SM-2 scheduling; gap and decay risk |
| `status.py` | Build the session-start digest (called by the hook) |
| `review.py` | List what is due; apply gradings to the deck |
| `deck_page.py` | Render the deck as a standalone review page |

```bash
python3 tools/status.py   learner_records            # the restore digest
python3 tools/review.py   learner_records due        # ranked by decay risk
python3 tools/review.py   learner_records grade <card-id> good
python3 tools/deck_page.py learner_records -o deck.html
```

## Why there is code here at all

For most of this system's life there was none, and the cost was specific.
`pedagogy/formats/flashcard.md` described SM-2 completely from the first commit.
No code computed it, so no agent applied it, so the one real deck recorded
eleven cards and **zero reviews across six months** — every card frozen at its
seed values — while the node two of them drill regressed twice.

Scheduling that nothing computes is decoration. Anything in `pedagogy/` that
must *happen on its own* needs a module here, or it will not happen.

## The rule for parsers

**Read forgivingly, write strictly, and never fail silently.**

The archive is markdown because a learner has to be able to read and edit it
without tooling. That makes drift inevitable: sessions 4–6 rewrote the
misconception log's Re-test column from dates into prose, and the hook that
grepped for dates matched nothing and reported no owed re-tests at all. Nothing
crashed. The highest-priority action on the board was invisible for three
months.

So a parser here returns warnings rather than dropping what it cannot read, and
an ambiguous signal resolves toward *action owed* rather than silence. See
`tests/README.md` — every `test_regression_*` is one of these.
