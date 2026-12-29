"""Archive parsing.

Most of this file is regression tests. Every test marked REGRESSION corresponds
to a bug that shipped and ran unnoticed against the one real learner archive --
all of them silent, none of them crashes. That is the failure mode here: a
parser that raises gets fixed the same day, a parser that returns an empty list
hides the highest-priority action on the board for three months.
"""
import datetime, os, sys, tempfile, textwrap, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import records as R  # noqa: E402


def write(dirpath, name, text):
    path = os.path.join(dirpath, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(textwrap.dedent(text))
    return path


class TestMisconceptions(unittest.TestCase):
    def mc(self, status, retest):
        return R.Misconception("1", "t", None, status, retest)

    def test_regression_prose_retest_is_owed(self):
        """REGRESSION: sessions 4-6 wrote prose where the hook expected a date.

        The hook grepped for `re-test: YYYY-MM-DD`, matched nothing, and
        reported no owed re-tests at all. Undated prose must read as owed now --
        that is the safe direction to be wrong in.
        """
        m = self.mc("Repaired, pending confirmation",
                    "**Cold re-test at the very start of next session**")
        self.assertTrue(m.retest_owed)
        self.assertTrue(m.undated)

    def test_regression_not_yet_closed_is_not_closed(self):
        """REGRESSION: `\\bclosed\\b` matched the word inside its own negation.

        "Not yet closed: same-session passes are not sufficient" is the archive's
        own wording, and reading it as closed dropped the misconception entirely.
        """
        m = self.mc("**Repaired**, pending confirmation. Not yet closed: "
                    "same-session passes are not sufficient.", "next session")
        self.assertFalse(m.closed)
        self.assertTrue(m.retest_owed)

    def test_affirmatively_closed_owes_nothing(self):
        m = self.mc("**Closed** - active recall passed 2026-07-07", "2026-01-01")
        self.assertTrue(m.closed)
        self.assertFalse(m.retest_owed)

    def test_em_dash_placeholder_owes_nothing(self):
        self.assertFalse(self.mc("open", "\u2014").retest_owed)
        self.assertFalse(self.mc("open", "-").retest_owed)
        self.assertFalse(self.mc("open", "").retest_owed)

    def test_future_date_not_yet_owed(self):
        self.assertFalse(self.mc("open", "2099-01-01").retest_owed)

    def test_past_date_is_owed_and_dated(self):
        m = self.mc("open", "2020-01-01")
        self.assertTrue(m.retest_owed)
        self.assertFalse(m.undated)

    def test_parses_real_table_shape(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "mastery.md", """\
                ## Misconception log

                | # | Misconception | Caught | Status | Re-test |
                |---|---|---|---|---|
                | 1 | Input combos = states | 2026-07-02 | **Closed** | \u2014 |
                | 2 | Discards live progress | 2026-07-07 | Repaired, not yet closed | **Cold re-test next session** |

                ---

                ## Quiz history
                """)
            _n, misc, _w = R.parse_mastery(os.path.join(d, "mastery.md"))
        self.assertEqual(len(misc), 2)
        self.assertFalse(misc[0].retest_owed)
        self.assertTrue(misc[1].retest_owed)


class TestCards(unittest.TestCase):
    def deck(self, body):
        d = tempfile.mkdtemp()
        return write(d, "deck.md", body)

    def test_regression_new_and_failed_are_not_reviews(self):
        """REGRESSION: a card is 'reviewed' only when it was graded.

        `new` is a seed marker, and a note that the fact was missed in a live
        quiz is evidence the card is NOT working. Counting either as a review
        made a deck with zero actual reviews look practised.
        """
        path = self.deck("""\
            ### card-id: x
            - **Front:** q
            - **Back:** a
            - **Due:** 2026-01-01
            - **Interval:** 1d
            - **Ease:** 2.5
            - **History:** 2026-09-17 new; 2026-09-17 failed live quiz (answered S0)
            """)
        card = R.parse_deck(path)[0][0]
        self.assertEqual(card.reviews, 0)
        self.assertEqual(card.failures, 1)

    def test_graded_entries_count_as_reviews(self):
        path = self.deck("""\
            ### card-id: x
            - **Front:** q
            - **Due:** 2026-01-01
            - **Interval:** 6d
            - **Ease:** 2.5
            - **History:** 2026-09-17 new \u00b7 2026-10-01 good \u00b7 2026-10-20 hard
            """)
        self.assertEqual(R.parse_deck(path)[0][0].reviews, 2)

    def test_unreadable_fields_warn_rather_than_crash(self):
        path = self.deck("""\
            ### card-id: x
            - **Front:** q
            - **Due:** sometime soon
            - **Interval:** ages
            - **Ease:** lots
            """)
        cards, warnings = R.parse_deck(path)
        self.assertEqual(cards[0].interval, 1)
        self.assertEqual(cards[0].ease, 2.5)
        self.assertTrue(any("Due" in w for w in warnings))

    def test_update_card_round_trips(self):
        path = self.deck("""\
            ### card-id: keep-me
            - **Front:** q
            - **Due:** 2026-01-01
            - **Interval:** 1d
            - **Ease:** 2.50
            - **History:** 2026-01-01 new

            ### card-id: other
            - **Front:** q2
            - **Due:** 2026-01-01
            - **Interval:** 1d
            - **Ease:** 2.50
            - **History:** 2026-01-01 new
            """)
        ok = R.update_card(path, "keep-me", due=datetime.date(2026, 2, 1),
                           interval=6, ease=2.6, history_entry="2026-01-26 good")
        self.assertTrue(ok)
        cards = {c.card_id: c for c in R.parse_deck(path)[0]}
        self.assertEqual(cards["keep-me"].interval, 6)
        self.assertEqual(cards["keep-me"].due, datetime.date(2026, 2, 1))
        self.assertIn("good", cards["keep-me"].history)
        # the sibling card must be untouched
        self.assertEqual(cards["other"].interval, 1)
        self.assertEqual(cards["other"].due, datetime.date(2026, 1, 1))

    def test_update_unknown_card_returns_false(self):
        path = self.deck("### card-id: a\n- **Due:** 2026-01-01\n")
        self.assertFalse(R.update_card(path, "nope", due=R.today(),
                                       interval=1, ease=2.5, history_entry="x"))


class TestSessions(unittest.TestCase):
    def test_regression_template_is_not_the_latest_session(self):
        """REGRESSION: `_` sorts above digits, so _TEMPLATE.md ranked last.

        sorted(glob('sessions/*.md'))[-1] returned the blank template, and the
        restore offered '<light active recall question>' as the entry point
        while the stop hook asked for session5 when the next one was 4.
        """
        with tempfile.TemporaryDirectory() as d:
            for name in ("2026-06-29_session1.md", "2026-09-24_session6.md",
                         "_TEMPLATE.md", "README.md"):
                write(d, os.path.join("sessions", name), "x")
            name, date = R.last_session(d)
        self.assertEqual(name, "2026-09-24_session6.md")
        self.assertEqual(date, datetime.date(2026, 9, 24))

    def test_no_sessions_returns_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(R.last_session(d), (None, None))


class TestAspects(unittest.TestCase):
    def test_parses_aspect_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "mastery.md", """\
                ### fsm-overlap

                | Aspect | Status | Evidence |
                |---|---|---|
                | discovery | `x` | 2026-07-07 - introduced |
                | understanding | `x` | 2026-09-24 - repaired |
                | practice | `-` | |
                | application | `-` | |
                """)
            nodes, _m, _w = R.parse_mastery(os.path.join(d, "mastery.md"))
        self.assertEqual(len(nodes), 1)
        self.assertTrue(nodes[0].has("understanding"))
        self.assertFalse(nodes[0].has("practice"))
        self.assertEqual(nodes[0].last_evidence, datetime.date(2026, 9, 24))


class TestMissingFiles(unittest.TestCase):
    def test_absent_files_are_empty_not_fatal(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(R.parse_deck(os.path.join(d, "nope.md")), ([], []))
            self.assertEqual(R.parse_mastery(os.path.join(d, "nope.md")),
                             ([], [], []))


if __name__ == "__main__":
    unittest.main()
