# Tests

```bash
tests/run.sh          # everything
python3 -m unittest tests.test_srs -v
```

Stdlib only. `pyyaml` is optional — `test_agents.py` skips without it.

## What is here, and why

| File | Covers |
|---|---|
| `test_srs.py` | SM-2 scheduling, decay risk, gap severity |
| `test_records.py` | Parsing `deck.md` and `mastery.md` |
| `test_status.py` | The session-start digest |
| `test_hooks.py` | Both hooks, run as the shell scripts they are |
| `test_install.py` | Installer behaviour, and installer parity |
| `test_agents.py` | Agent YAML against the schema; spec cross-references |

Tests named `test_regression_*` each correspond to a bug that shipped and ran
unnoticed against the one real learner archive. They are worth reading before
changing the parsers, because they share a shape:

- **None of them crashed.** Every one returned an empty list, a wrong boolean or
  a blank string. A parser that raises gets fixed the same day; a parser that
  silently returns nothing hid the archive's highest-priority action for three
  months.
- **Three were caused by matching text instead of structure.** Grepping a
  transcript for `/teach` blocked every turn of the session that *wrote* the
  teaching system. Grepping a status cell for `closed` matched the word inside
  "Not yet closed". Globbing `sessions/*.md` ranked `_TEMPLATE.md` newest
  because `_` sorts above digits.
- **Two were found by writing these tests**, not in use: `render()` returned an
  empty digest when an archive held an overdue re-test but no profile or session
  log, and the misconception negation bug above.

So the standing rule for this directory: when a parser cannot read something,
**assert that it says so**. Several tests here check for a warning rather than a
value, and `test_announces_itself_when_tooling_is_missing` asserts the restore
hook complains out loud instead of degrading to silence. Silence is the bug.
