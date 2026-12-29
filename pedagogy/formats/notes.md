# Format: Notes

**Aspect served:** understanding (primary), discovery and practice (secondary)
**Produced by:** the learner. Not the tutor. This is the whole point.
**Lives in:** `learner_records/notes.md`

---

## Why this format exists

Every other file in `learner_records/` is written by an agent *about* a learner:
`profile.md` assesses them, `mastery.md` scores them, the session logs narrate
what was done to them. Across six real sessions of the system's one real course,
the learner produced no durable artifact of their own at all.

That is a missing technique, not a missing file. Writing an account of an idea
is one of the strongest encoding events available, and it is strong precisely
because the learner has to generate the structure rather than receive it. A
course in which the learner never writes has outsourced the most valuable part
of the work to the teacher.

It also closes a loop that was previously open. `formats/flashcard.md` asks for
cards phrased in the learner's own words and has never had any mechanism for
obtaining them, so the cards were written by the tutor in the tutor's phrasing.
Notes are where that phrasing comes from.

---

## The rule that makes it work

**Notes are written from memory, after the node is established — never
transcribed during it.**

A learner copying an explanation as it arrives is doing dictation. It feels
productive, it occupies the exact attention the explanation needs, and it
produces a document that is a worse version of what was already said. Transcribed
notes are the single most common way note-taking is done, and they are close to
worthless.

Written afterwards from memory, the same activity becomes a retrieval event: it
is a free-recall test that happens to leave a document behind. Everything good
about note-taking comes from this ordering.

So the sequence, at the end of a node and before the next one:

1. **Close the material.** Scroll away from it, or say so explicitly.
2. **The learner writes the entry**, from memory, in their own words.
3. **Only then compare** against what was taught. Discrepancies are the finding —
   and they are more informative than the quiz, because a quiz tests what you
   chose to ask and a gap in free recall shows what the learner's own
   organisation left out.
4. **The learner corrects their own entry.** The tutor does not rewrite it.
   A corrected note in the learner's voice is worth more than a perfect one in
   yours — they will re-read their own sentences and bounce off yours.

---

## Shape of an entry

```markdown
### <node-id> — <the learner's own title for it>
*Written 2026-07-07 from memory after session 3.*

**The idea in one sentence:**
<Their sentence. Not yours. Resist correcting the phrasing if it is merely
inelegant — correct it only if it is wrong.>

**Why it has to be this way:**
<The derivation, as they can reconstruct it. This is the part that reveals
whether they hold a model or a memorised result.>

**What I got wrong first:**
<The misconception, in their words, and what broke it. Learners re-read this
line years later; it is the highest-value line in the entry.>

**Cue questions:**
- <A question this entry answers. These become flashcards verbatim.>
- <Another.>

**Still unclear:**
<Anything they could not reconstruct. Goes straight to the next session's plan.>
```

The **Cue questions** block is the operative part. It is where the learner states
what this node should be testable on — and because they wrote both the question
and the account it comes from, the resulting card is in their language. Lift
these into `deck.md` unchanged at checkpoint.

The **Still unclear** block is permission to be incomplete. Without it learners
write entries that look finished, and a note that hides a gap is worse than no
note.

---

## Quality rules

- **The learner writes it.** If the tutor drafts an entry and asks for approval,
  the technique is gone — approving a good sentence is not generating one. The
  tutor may ask questions that prompt recall; it may not supply the prose.
- **Short.** One screen per node. A long entry is usually transcription that
  arrived late.
- **No entry for a node that is not yet established.** Writing up a wobbly model
  fixes the wobble in the learner's own handwriting, which is hard to undo.
- **Never auto-generate `notes.md`.** An agent that fills this file has defeated
  the format and destroyed the one artifact that was evidence of the learner's
  own thinking. If the learner declines to write, record that the node has no
  note — do not substitute one.
- **Re-reading a note is not review.** It is the cheapest thing that feels like
  studying. The note's job at review time is to be the *answer key* checked
  after recall, never the thing recalled from.

---

## Interaction with other formats

| Then | Because |
|---|---|
| Cue questions → `deck.md` | The learner's phrasing, which `flashcard.md` asks for and cannot otherwise get |
| "What I got wrong first" → misconception log | Their account of the error, alongside the tutor's diagnosis |
| "Still unclear" → next session's plan | A self-reported edge, to be verified by probing rather than trusted |
| Gaps found in step 3 → `mastery.md` | Free-recall failure is evidence about *understanding*, and is recorded as such |

A node with a note the learner wrote, and whose free-recall check found nothing
missing, has stronger evidence for `understanding` than one that merely passed a
multiple-choice quiz — the quiz supplies the structure, the note does not.
