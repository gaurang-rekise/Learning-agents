"""The SessionStart and Stop hooks, run as the shell scripts they are."""
import json, os, subprocess, sys, tempfile, textwrap, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
START = os.path.join(REPO, ".claude", "hooks", "session-start.sh")
STOP = os.path.join(REPO, ".claude", "hooks", "session-stop.sh")


def workspace(tmp, with_tools=True, session=True):
    rec = os.path.join(tmp, "learner_records", "sessions")
    os.makedirs(rec, exist_ok=True)
    with open(os.path.join(tmp, "learner_records", "profile.md"), "w") as fh:
        fh.write("- **Target Outcome:** Build a CPU.\n")
    # The blank template must never be mistaken for a real session.
    with open(os.path.join(rec, "_TEMPLATE.md"), "w") as fh:
        fh.write("## Next Session Entry Point\n<light active recall question>\n")
    if session:
        with open(os.path.join(rec, "2026-09-24_session6.md"), "w") as fh:
            fh.write("## Next Session Entry Point\n1. Ask for the table.\n")
    if with_tools:
        os.symlink(os.path.join(REPO, "tools"), os.path.join(tmp, "tools"))
    return tmp


def run_start(root):
    return subprocess.run(["bash", START], capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root})


def run_stop(root, payload):
    return subprocess.run(["bash", STOP], input=json.dumps(payload),
                          capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root})


def blocked(result):
    """The hook asks for a checkpoint by printing a block decision, exit 0."""
    if result.returncode != 0 or not result.stdout.strip():
        return False
    try:
        return json.loads(result.stdout).get("decision") == "block"
    except ValueError:
        return False


def transcript(tmp, entries):
    path = os.path.join(tmp, "transcript.jsonl")
    with open(path, "w") as fh:
        for e in entries:
            fh.write(json.dumps(e) + "\n")
    return path


class TestSessionStart(unittest.TestCase):
    def test_silent_without_records(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_start(d)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")

    def test_regression_template_is_not_the_entry_point(self):
        """REGRESSION: the hook offered '<light active recall question>'.

        _TEMPLATE.md sorted last under a plain glob, so the blank scaffold was
        read as the most recent session.
        """
        with tempfile.TemporaryDirectory() as d:
            r = run_start(workspace(d))
        self.assertIn("Ask for the table", r.stdout)
        self.assertNotIn("light active recall question", r.stdout)

    def test_announces_itself_when_tooling_is_missing(self):
        """A silent no-op here is the exact failure this hook exists to stop."""
        with tempfile.TemporaryDirectory() as d:
            r = run_start(workspace(d, with_tools=False))
        self.assertEqual(r.returncode, 0)
        self.assertIn("restore unavailable", r.stdout)

    def test_restores_goal(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_start(workspace(d))
        self.assertIn("Build a CPU", r.stdout)


class TestStopGate1(unittest.TestCase):
    """Gate 1: did a teaching surface actually run this session?"""

    def payload(self, tmp, entries, session_id="s-test"):
        return {"transcript_path": transcript(tmp, entries),
                "session_id": session_id, "stop_hook_active": False}

    def test_silent_when_no_teaching_happened(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "user", "message": {"content": [
                {"type": "text", "text": "refactor the installer"}]}}]
            r = run_stop(root, self.payload(d, entries))
        self.assertFalse(blocked(r))

    def test_regression_authoring_the_system_is_not_teaching(self):
        """REGRESSION: the first fix scanned raw transcript text for markers.

        A session that *writes* the teaching system is saturated with the
        strings 'skills/teach/SKILL.md' and '/teach' -- 51 matches in the real
        transcript -- so the hook blocked every turn of its own development.
        """
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [
                {"type": "user", "message": {"content": [{"type": "text",
                 "text": "edit .claude/skills/teach/SKILL.md and the /teach "
                         "command, then document the drill skill"}]}},
                {"type": "assistant", "message": {"content": [{
                    "type": "tool_use", "name": "Edit",
                    "input": {"file_path": ".claude/skills/teach/SKILL.md"}}]}},
            ]
            r = run_stop(root, self.payload(d, entries))
        self.assertFalse(blocked(r), f"blocked on: {r.stdout[:300]}")

    def test_fires_when_the_teach_skill_was_invoked(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "assistant", "message": {"content": [{
                "type": "tool_use", "name": "Skill",
                "input": {"skill": "teach"}}]}}]
            r = run_stop(root, self.payload(d, entries))
        self.assertTrue(blocked(r))

    def test_fires_on_a_slash_command(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "user", "message": {"content": [{
                "type": "text",
                "text": "<command-name>/teach</command-name>"}]}}]
            r = run_stop(root, self.payload(d, entries))
        self.assertTrue(blocked(r))

    def test_unrelated_skill_does_not_fire(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "assistant", "message": {"content": [{
                "type": "tool_use", "name": "Skill",
                "input": {"skill": "visualize"}}]}}]
            r = run_stop(root, self.payload(d, entries))
        self.assertFalse(blocked(r))


class TestStopGate2(unittest.TestCase):
    """Gate 2: ask at most once per session."""

    def test_second_stop_in_the_same_session_is_silent(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "assistant", "message": {"content": [{
                "type": "tool_use", "name": "Skill",
                "input": {"skill": "teach"}}]}}]
            payload = {"transcript_path": transcript(d, entries),
                       "session_id": "once-only", "stop_hook_active": False}
            first = run_stop(root, payload)
            second = run_stop(root, payload)
        self.assertTrue(blocked(first))
        self.assertFalse(blocked(second), "nagged twice in one session")

    def test_stop_hook_active_short_circuits(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            entries = [{"type": "assistant", "message": {"content": [{
                "type": "tool_use", "name": "Skill",
                "input": {"skill": "teach"}}]}}]
            r = run_stop(root, {"transcript_path": transcript(d, entries),
                                "session_id": "guarded",
                                "stop_hook_active": True})
        self.assertFalse(blocked(r))

    def test_malformed_payload_does_not_crash(self):
        with tempfile.TemporaryDirectory() as d:
            root = workspace(d)
            r = subprocess.run(["bash", STOP], input="not json at all",
                               capture_output=True, text=True,
                               env={**os.environ, "CLAUDE_PROJECT_DIR": root})
        self.assertEqual(r.returncode, 0)
        self.assertFalse(blocked(r))


if __name__ == "__main__":
    unittest.main()
