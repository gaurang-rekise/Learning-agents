"""The session-start digest."""
import datetime, os, sys, tempfile, textwrap, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import status  # noqa: E402

TODAY = datetime.date(2026, 12, 29)


def build(tmp, profile=None, mastery=None, deck=None, session=None):
    os.makedirs(os.path.join(tmp, "sessions"), exist_ok=True)
    files = {"profile.md": profile, "mastery.md": mastery, "deck.md": deck}
    for name, body in files.items():
        if body is not None:
            with open(os.path.join(tmp, name), "w") as fh:
                fh.write(textwrap.dedent(body))
    if session is not None:
        with open(os.path.join(tmp, "sessions",
                               "2026-09-24_session6.md"), "w") as fh:
            fh.write(textwrap.dedent(session))
    return tmp


class TestProfile(unittest.TestCase):
    def test_regression_gaps_stop_at_sibling_bullet(self):
        """REGRESSION: the gaps regex swallowed the next top-level bullet.

        `\\s*[-*]` matched a zero-indent sibling, so "**Diagnostic Status:**
        Completed" was reported to the tutor as an open knowledge gap.
        """
        with tempfile.TemporaryDirectory() as d:
            build(d, profile="""\
                - **Target Outcome:** Principal Expert.
                - **Gaps:**
                    - CMOS physics
                    - K-maps, never assessed
                - **Diagnostic Status:** Completed 2026-07-07
                """)
            data = status.collect(d, TODAY)
        self.assertEqual(len(data["gaps"]), 2)
        self.assertNotIn("Diagnostic Status",
                         " ".join(data["gaps"]))

    def test_goal_extracted(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, profile="- **Target Outcome:** Ship a compiler.\n")
            self.assertEqual(status.collect(d, TODAY)["goal"], "Ship a compiler.")


class TestGapAndPriming(unittest.TestCase):
    ENTRY = """\
        # Session 6

        ## Next Session Entry Point
        1. Ask for the filled-in truth table rows.
        """
    MASTERY = """\
        ## Misconception log

        | # | Misconception | Caught | Status | Re-test |
        |---|---|---|---|---|
        | 2 | last-symbol model | 2026-07-07 | Repaired, not yet closed | **cold re-test next session** |
        """

    def test_severe_gap_is_reported_with_advice(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, session=self.ENTRY)
            data = status.collect(d, TODAY)
        self.assertEqual(data["gap_days"], 96)
        self.assertEqual(data["gap_severity"], "severe")
        self.assertIn("96 days", status.render(data))

    def test_long_gap_plus_owed_retest_warns_about_priming(self):
        """The entry point can prescribe work that primes its own re-test.

        Session 6 scripted 'translate the transition table' first and the cold
        re-test third, which was right for a one-week gap. After three months
        that ordering destroys the only measurement that cannot be taken later.
        """
        with tempfile.TemporaryDirectory() as d:
            build(d, session=self.ENTRY, mastery=self.MASTERY)
            text = status.render(status.collect(d, TODAY))
        self.assertIn("prime", text.lower())
        self.assertIn("FIRST", text)

    def test_short_gap_does_not_warn(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, session=self.ENTRY, mastery=self.MASTERY)
            text = status.render(
                status.collect(d, datetime.date(2026, 9, 26)))
        self.assertNotIn("prime", text.lower())

    def test_undated_retest_is_surfaced(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, mastery=self.MASTERY)
            data = status.collect(d, TODAY)
        self.assertEqual(len(data["owed_retests"]), 1)
        self.assertTrue(data["owed_retests"][0]["undated"])
        self.assertIn("no date recorded", status.render(data))

    def test_missing_entry_point_is_warned_not_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, session="# Session 6\n\nNo entry point here.\n")
            data = status.collect(d, TODAY)
        self.assertIsNone(data["entry_point"])
        self.assertTrue(any("Entry Point" in w for w in data["warnings"]))


class TestAspectHole(unittest.TestCase):
    def test_column_empty_across_every_node_is_systematic(self):
        with tempfile.TemporaryDirectory() as d:
            build(d, mastery="""\
                ### a

                | Aspect | Status | Evidence |
                |---|---|---|
                | discovery | `x` | 2026-01-01 |
                | understanding | `x` | 2026-01-01 |
                | practice | `-` | |
                | application | `-` | |

                ### b

                | Aspect | Status | Evidence |
                |---|---|---|
                | discovery | `x` | 2026-01-01 |
                | understanding | `x` | 2026-01-01 |
                | practice | `x` | 2026-02-01 |
                | application | `-` | |
                """)
            text = status.render(status.collect(d, TODAY))
        self.assertIn("application", text)
        self.assertIn("Systematic hole", text)
        # practice has evidence on one node, so it is a node gap, not a hole
        self.assertNotIn("practice, application", text)


class TestEmpty(unittest.TestCase):
    def test_empty_records_render_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sessions"))
            self.assertEqual(status.render(status.collect(d, TODAY)), "")

    def test_missing_directory_exits_clean(self):
        self.assertEqual(status.main(["/nonexistent/path/xyz"]), 0)


if __name__ == "__main__":
    unittest.main()
