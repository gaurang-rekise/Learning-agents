"""Scheduler behaviour."""
import datetime, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import srs  # noqa: E402


class TestSchedule(unittest.TestCase):
    def test_first_good_jumps_to_six_days(self):
        # Multiplying a 1-day interval by ease would give 3 days and
        # under-space a card that was just recalled correctly.
        self.assertEqual(srs.schedule("good", 1, 2.5, reviews=0), (6, 2.5))

    def test_first_easy_is_longer_than_first_good(self):
        easy, _ = srs.schedule("easy", 1, 2.5, reviews=0)
        good, _ = srs.schedule("good", 1, 2.5, reviews=0)
        self.assertGreater(easy, good)

    def test_again_resets_interval_and_drops_ease(self):
        interval, ease = srs.schedule("again", 30, 2.5, reviews=5)
        self.assertEqual(interval, 1)
        self.assertLess(ease, 2.5)

    def test_good_multiplies_by_ease_after_first_review(self):
        self.assertEqual(srs.schedule("good", 6, 2.5, reviews=1), (15, 2.5))

    def test_ease_never_falls_below_floor(self):
        ease = 1.4
        for _ in range(10):
            _i, ease = srs.schedule("again", 5, ease, reviews=3)
        self.assertEqual(ease, srs.MIN_EASE)

    def test_interval_never_below_one_day(self):
        interval, _ = srs.schedule("hard", 1, srs.MIN_EASE, reviews=9)
        self.assertGreaterEqual(interval, 1)

    def test_unknown_grade_raises(self):
        with self.assertRaises(ValueError):
            srs.schedule("brilliant", 1, 2.5)


class TestDecay(unittest.TestCase):
    def test_never_reviewed_on_regressed_node_is_critical(self):
        level, _ = srs.decay_risk(90, 1, reviews=0, regressions=2)
        self.assertEqual(level, "critical")

    def test_never_reviewed_is_at_least_high(self):
        level, _ = srs.decay_risk(1, 1, reviews=0)
        self.assertIn(level, ("high", "critical"))

    def test_freshly_reviewed_is_low(self):
        level, _ = srs.decay_risk(0, 6, reviews=3)
        self.assertEqual(level, "low")

    def test_retention_falls_with_time(self):
        self.assertGreater(srs.retention(1, 10), srs.retention(60, 10))

    def test_retention_near_ninety_percent_at_due_date(self):
        self.assertAlmostEqual(srs.retention(10, 10), 0.9, delta=0.02)


class TestGap(unittest.TestCase):
    def test_severity_bands(self):
        self.assertEqual(srs.gap_severity(0), "none")
        self.assertEqual(srs.gap_severity(14), "moderate")
        self.assertEqual(srs.gap_severity(40), "long")
        self.assertEqual(srs.gap_severity(96), "severe")

    def test_every_severity_has_advice(self):
        for days in (0, 14, 40, 96):
            self.assertIn(srs.gap_severity(days), srs.GAP_ADVICE)

    def test_gap_days_counts_from_last_session(self):
        today = datetime.date(2026, 12, 29)
        self.assertEqual(srs.gap_days(datetime.date(2026, 9, 24), today), 96)

    def test_no_last_session_is_zero_not_crash(self):
        self.assertEqual(srs.gap_days(None), 0)


if __name__ == "__main__":
    unittest.main()
