---
description: Review flashcards and drills that are due
argument-hint: [node or module — omit for everything due today]
---

Run a practice review using the `drill` skill.

Scope: $ARGUMENTS

If no scope was given, review everything due today across `learner_records/deck.md`.

Pull the queue with `python3 tools/review.py learner_records due --json`. It ranks by decay risk, not by date — ask in the order it gives you.

Ask for a confidence rating before revealing each answer (sure / think so / guessing). Grade Again / Hard / Good / Easy, and grade a guessed-and-correct answer as **Again**: it is not knowledge, and scheduling it as a success pushes the card past the point it would have been caught.

Persist each grading with `python3 tools/review.py learner_records grade <card-id> <grade>`. Do not edit `Due`, `Interval` or `Ease` by hand — that is how the deck sat unscheduled for three months.

Flag any card graded Again three times running — that is a node problem, not a card problem, and it belongs back in the teaching loop.

Finish by reporting what is due next, and when.
