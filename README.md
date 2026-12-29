# Learning Agents

A model-agnostic AI learning system. It collects resources, finds the edge of what you know, teaches so things lock in rather than rot, drills them to fluency, and keeps a persistent record so each session continues the last one instead of restarting it.

Works with Claude, Gemini, Google Antigravity, and OpenAI-compatible agents.

## The idea

Two brains can hold the same propositions and look identical from outside. One holds a pile of **disconnected lone facts**. The other holds a few **core truths** from which those facts are derivable, so to it they are obviously connected.

That connection *is* understanding — and it's the only kind that survives. Memorized facts rot. Understood facts don't.

Everything here exists to build that dependency graph in the learner's head: foundational truths as the **nodes**, motivated derivations as the **edges**.

## What's in it

| Path | What it is |
|---|---|
| [`pedagogy/`](pedagogy/) | **The method.** Start here. Model-agnostic — no provider, no tool names. |
| [`agents/`](agents/) | Nine specialist agents as YAML. Bindings of the method. |
| [`tools/`](tools/) | The executable half — scheduling, archive parsing, the session digest, the review page. Stdlib Python, no dependencies. |
| [`prompts/orchestrator.md`](prompts/orchestrator.md) | Routing and the five-phase session lifecycle. |
| [`learner_records/TEMPLATES/`](learner_records/) | Blank scaffolds. Your actual records live in your own workspace, not here. |
| [`.claude/`](.claude/) | Claude Code native runtime — skills, subagents, commands, hooks. |
| [`install/`](install/) | Install the pack into any supported workspace. |
| [`tests/`](tests/) | `tests/run.sh`. Every `test_regression_*` pins a bug that shipped silently. |

## The method, briefly

**Four aspects.** "Learned it" isn't one thing. Every node is tracked across *discovery* (why does this exist?), *understanding* (how does it hang together?), *practice* (can I do it fast?), and *application* (when does it matter?). A node is mastered only when all four carry evidence — which is how the system can honestly say "understands it completely on paper, has never built one."

**Calibrated difficulty.** Too much failure discourages; too little challenge bores. The system locates the *edge* of what you know — bracketed by both something you get right and something you don't — then holds a 70–85% success band, escalating sharply when you're coasting and backing off after two consecutive misses.

**Quizzes as instruments.** Every wrong option is a real misconception, so *which* wrong answer you pick is a diagnosis. Every quiz carries an explicit "I don't know" that is never graded wrong — without it you guess, and a lucky guess is recorded as knowledge you don't have.

**Multiple formats.** Quizzes confirm understanding. Flashcards make facts instant. Speed drills make procedures fluent. Explanation exercises prove the model is real. Labs and transfer tasks prove it survives contact with a problem nobody labelled. And notes — the one artifact the learner writes rather than receives, from memory after a node rather than transcribed during it, which makes writing them a recall test that leaves a document behind.

**Confidence, not just accuracy.** Every graded answer carries *sure / think so / guessing*, collected before the answer is shown. A success rate alone cannot tell a learner who knows which quarter they are unsure of from one who is certain throughout, and the second is the one in trouble. A correct guess is scheduled as a miss; a confident miss is a wrong model rather than a gap, and earns a cold re-test in a later session instead of a same-day recheck that only confirms the learner remembers being told.

**Techniques that actually run.** [`pedagogy/techniques.md`](pedagogy/techniques.md) lists what the system uses, what it refuses (rereading, learning styles, massed practice) and — the column that matters — what implements each one. That column exists because this repo once specified SM-2 in full and computed it nowhere: the one real deck logged eleven cards and zero reviews across six months while the node two of them drill regressed twice. A technique with nothing in that column is a technique the system does not have.

**Persistence.** Sessions end with a written log whose last section is an executable script for the next session's opening move. Restore is mechanical: elapsed-gap severity, owed re-tests, and cards ranked by what is being lost rather than by date — and when a long gap meets an owed cold re-test, it says so, because an entry point written for a one-week gap can prescribe an opening move that primes the very thing the re-test measures.

**Review without a session.** `tools/deck_page.py` renders the deck as a standalone page — a link that works on a phone, with no agent running. That was the missing piece: review had always required starting a session, and five minutes of flashcards is never worth a session.

## Getting started

**This repo is the system, not a workspace.** Install it where you want to learn — one directory per topic:

```bash
mkdir -p ~/learning/digital-electronics
install/install_claude.sh --target ~/learning/digital-electronics
```

Then work *there*:

```bash
/teach                 # start or continue a session
/review                # flashcards and drills due today
/checkpoint            # write the session log and sync records
```

Keeping the two apart matters. Your course stays out of the system's git history, each topic gets its own records, and the hooks can tell a lesson from a code change — they could not when both lived in one directory.

Reinstall any time to pick up system updates; the pack is refreshed and your records are never touched.

With any other agent: point it at [`prompts/orchestrator.md`](prompts/orchestrator.md), then give it a learner request — topic, target outcome, current level, time budget.

## Install into another workspace

```bash
install/install_claude.sh      --target /path/to/workspace
install/install_gemini.sh      --target /path/to/workspace
install/install_openai.sh      --target /path/to/workspace
install/install_antigravity.sh --target /path/to/workspace
install/install_learning_agents.sh --provider all --target /path/to/workspace
```

Creates `.learning-agents/` with the pack, seeds a blank `learner_records/`, and writes the right context files for the provider. Existing learner records are never overwritten. See [`install/README.md`](install/README.md).

## Example

[`examples/fsm-sequence-detector-session.md`](examples/fsm-sequence-detector-session.md) — a real session traced end to end, including the misconception that was caught and how.

[`examples/python-beginner-to-job-ready.md`](examples/python-beginner-to-job-ready.md) — a curriculum-design flow.

## Credit

The two teaching principles and the edge-bracketing protocol are ported from [amosblomqvist/learn](https://github.com/amosblomqvist/learn), a pi configuration, with the personal framing generalised. The four learning aspects, the affect model, the multi-format registry, and the entire persistence layer are additions.
