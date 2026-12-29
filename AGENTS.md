# Learning Agents Repository Instructions

This repository stores a model-agnostic learning system: a pedagogy spec, the agent definitions that bind it, a persistent learner archive, and installers for several providers.

## Layout

| Path | Role |
|---|---|
| `pedagogy/` | **The method.** Read `pedagogy/README.md` first. |
| `agents/*.yaml` | Specialist agents — bindings of the method, not replacements for it. |
| `prompts/orchestrator.md` | Routing and the five-phase session lifecycle. |
| `learner_records/TEMPLATES/` | Blank scaffolds seeded into a learner's workspace. No live course lives here. |
| `schemas/agent.schema.json` | Structure contract for agent definitions. |
| `tools/` | The only executable code. Scheduling, archive parsing, the session-start digest. Stdlib Python, no dependencies. |
| `tests/` | `tests/run.sh`. Every `test_regression_*` marks a bug that shipped silently — read `tests/README.md` before touching a parser. |
| `install/` | Provider installers; generated file contents live in `install/templates/`. |
| `.claude/` | Claude Code native runtime — skills, subagents, commands, hooks. |

## Compatibility
- Agent definitions are designed to be readable by Claude, Gemini, Google Antigravity, and OpenAI-compatible orchestrators.
- Keep prompts model-neutral. Do not depend on provider-specific tool names unless the integration file documents a fallback.
- Provider-specific machinery belongs in `.claude/` or under `install/templates/`, never in `pedagogy/` or `agents/`.
- Validate each agent against `schemas/agent.schema.json` when adding automation.

## Editing guidelines
- Agent YAML fields: `id`, `name`, `version`, `model_compatibility`, `purpose`, `inputs`, `outputs`, `system_prompt`, `workflow`, `quality_rules`. Use the full set — the reduced form drifted once already.
- Keep each agent focused on one responsibility.
- **Method changes go in `pedagogy/`, not into an agent prompt.** An agent that carries method the spec doesn't know about is how the method became emergent and unreproducible the first time.
- Both installers read from `install/templates/`. Edit the templates; never hard-code generated text into a script, or the bash and PowerShell paths will drift apart again.
- Add examples for new orchestration flows in `examples/`.
- **A technique described in `pedagogy/` but implemented nowhere is not in the system.** `formats/flashcard.md` specified SM-2 from the start, nothing computed it, and the one real deck logged eleven cards and zero reviews across six months. When adding a technique, add its row to `pedagogy/techniques.md` with what implements it — and if that column would be empty, build that first.
- **When a parser cannot read a record, make it say so.** Every silent-failure bug this repo has shipped returned an empty list rather than raising, and each hid a real action for months. Read forgivingly, write strictly, warn loudly. `tests/README.md` has the catalogue.
- Run `tests/run.sh` before pushing. CI runs it on 3.10 and 3.12, parses every shell script, and is the only place the PowerShell installer gets parsed at all.

## Working on the learner archive
- **No live course belongs in this repo.** A learner's records live in their own workspace (`~/learning/<topic>/`), seeded by the installer from `TEMPLATES/`. Mixing the two put a real course in the system's git history and left the hooks unable to distinguish a lesson from a code change.
- Installers must never overwrite an existing record. `seed_file` writes only when the destination is absent, and `--force` does not override that.
- Editing `TEMPLATES/` changes what every future learner starts with.
- The agents still own the archive at runtime: if a gap listed in `profile.md` was closed in a session, `progress-mentor-agent` clears it in that same session. That file rots otherwise — it once carried a closed gap for two months.
