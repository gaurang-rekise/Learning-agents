#!/usr/bin/env bash
# SessionStart hook — Phase 0 (Restore) of pedagogy/session-shape.md.
#
# The orchestrator has always said "you MUST load profile.md and roadmap.md at
# session start." Nothing enforced it, so it drifted: profile.md carried a gap
# the learner had already closed for two full sessions. This makes the restore
# automatic instead of aspirational.
#
# The digest itself is built by tools/status.py rather than inline here. The
# first version parsed the records with greps embedded in this file, and when
# the misconception log's format shifted in ordinary use, the greps matched
# nothing and the restore went quietly on without the one re-test that was
# owed. Parsing lives in one tested module now, and anything it cannot read is
# surfaced as a warning rather than dropped.
#
# Emits a compact digest on stdout, which Claude Code injects as context.
# Silent and successful when there are no learner records.
set -uo pipefail

ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
RECORDS="$ROOT/learner_records"
[[ -d "$RECORDS" ]] || exit 0

# tools/ sits beside the records in an installed workspace, and at the repo
# root in the system repo itself. Prefer whichever exists.
for candidate in "$ROOT/tools" "$ROOT/.learning-agents/tools"; do
  if [[ -f "$candidate/status.py" ]]; then
    TOOLS="$candidate"
    break
  fi
done

if [[ -n "${TOOLS:-}" ]]; then
  python3 "$TOOLS/status.py" "$RECORDS" 2>/dev/null && exit 0
fi

# Fallback: the records exist but the toolchain does not (an older install, or
# python3 is missing). Say so plainly rather than restoring nothing silently --
# a quiet no-op here is the failure this hook exists to prevent.
cat <<'FALLBACK'
## Learner state — automatic restore unavailable

`tools/status.py` was not found (or python3 is unavailable), so the usual
digest could not be built. Read `learner_records/profile.md`,
`learner_records/roadmap.md`, `learner_records/mastery.md` and the newest
dated log in `learner_records/sessions/` manually before teaching anything.
Re-run the installer to restore the toolchain.
FALLBACK
