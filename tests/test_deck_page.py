"""The generated review page."""
import json, os, re, sys, tempfile, textwrap, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import deck_page  # noqa: E402

DECK = """\
    ### card-id: risky
    - **Front:** S3 gets a 0. Which state?
    - **Back:** S0
    - **Node:** fsm-overlap
    - **Due:** 2020-01-01
    - **Interval:** 1d
    - **Ease:** 2.5
    - **History:** 2020-01-01 new; 2020-02-01 failed live quiz

    ### card-id: calm
    - **Front:** What is a half adder?
    - **Back:** Sum and carry from two bits.
    - **Node:** adders
    - **Due:** 2020-01-01
    - **Interval:** 10d
    - **Ease:** 2.5
    - **History:** 2020-01-01 new \u00b7 2020-01-10 good \u00b7 2020-01-20 good

    ### card-id: future
    - **Front:** Not due yet.
    - **Back:** b
    - **Due:** 2099-01-01
    - **Interval:** 5d
    - **Ease:** 2.5
    - **History:** 2020-01-01 new \u00b7 2020-01-10 good
"""


def workspace(body=DECK):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "deck.md"), "w") as fh:
        fh.write(textwrap.dedent(body))
    return d


def payload(html):
    m = re.search(r'id="cards">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("\\u003c", "<"))


class TestSelection(unittest.TestCase):
    def test_only_due_cards_by_default(self):
        data = payload(deck_page.build(workspace()))
        self.assertEqual({c["id"] for c in data["cards"]}, {"risky", "calm"})

    def test_all_includes_future_cards(self):
        data = payload(deck_page.build(workspace(), due_only=False))
        self.assertEqual(len(data["cards"]), 3)

    def test_riskiest_card_comes_first(self):
        """A never-reviewed card on a node that already failed outranks one
        merely overdue -- the queue is ordered by what is being lost."""
        data = payload(deck_page.build(workspace()))
        self.assertEqual(data["cards"][0]["id"], "risky")
        self.assertEqual(data["cards"][0]["risk"], "critical")

    def test_empty_deck_produces_a_valid_page(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "deck.md"), "w") as fh:
            fh.write("# Deck\n")
        html = deck_page.build(d)
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertEqual(payload(html)["cards"], [])


class TestPageContract(unittest.TestCase):
    def setUp(self):
        self.html = deck_page.build(workspace())

    def test_is_a_complete_html_document(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        self.assertIn("<title>", self.html)
        self.assertIn('name="claude:search"', self.html)

    def test_makes_no_external_requests(self):
        """The page must work offline and on a phone with no network.

        The artifact runtime also blocks cross-origin fetch outright, so an
        external dependency fails silently rather than loudly.
        """
        for pattern in (r"https?://(?!www\.w3\.org)", r"\bfetch\s*\(",
                        r"XMLHttpRequest", r"<script[^>]+src="):
            self.assertIsNone(re.search(pattern, self.html),
                              f"page reaches outside: {pattern}")

    def test_card_text_is_never_interpolated_as_markup(self):
        self.assertNotIn("innerHTML", self.html)

    def test_script_close_in_card_text_cannot_break_out(self):
        html = deck_page.build(workspace(DECK.replace(
            "S3 gets a 0. Which state?", "</script><img src=x> trouble")))
        self.assertNotIn("</script><img", html)
        self.assertIn("trouble", payload(html)["cards"][0]["front"])

    def test_degrades_without_the_artifact_runtime(self):
        """claude.use() resolves null off-platform; the page must still run."""
        self.assertIn("window.claude", self.html)
        self.assertIn("localStorage", self.html)


class TestTechniqueIsEnforced(unittest.TestCase):
    def test_confidence_is_asked_before_the_answer(self):
        html = deck_page.build(workspace())
        self.assertIn("answer hidden until you pick", html)

    def test_guessed_correct_is_downgraded_in_code(self):
        """techniques.md says a correct guess schedules as a miss. Leaving that
        to the learner to remember is how it would stop happening."""
        html = deck_page.build(workspace())
        self.assertIn('state.conf === "guessing"', html)
        self.assertIn('effective = "again"', html)

    def test_page_does_not_reimplement_the_scheduler(self):
        """Two copies of SM-2 drift. review.py stays the only one."""
        html = deck_page.build(workspace())
        for token in ("2.5", "ease *", "interval *", "MIN_EASE"):
            self.assertNotIn(token, html.split("<script>")[-1],
                             f"page appears to schedule: {token}")


if __name__ == "__main__":
    unittest.main()
