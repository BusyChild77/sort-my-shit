from unittest import TestCase

from src.application.service.Elapsed import Elapsed


class ElapsedTest(TestCase):
    NOW = 1_700_000_000
    DAY = 24 * 60 * 60

    def test_given_a_moment_earlier_today_when_saying_how_long_ago_then_it_is_today(self):
        self.assertEqual(Elapsed.since(self.NOW - 3600, self.NOW), "today")

    def test_given_moments_some_days_months_and_years_ago_when_saying_how_long_ago_then_the_largest_unit_is_used(self):
        self.assertEqual(
            [Elapsed.since(self.NOW - days * self.DAY, self.NOW) for days in (1, 12, 45, 364, 365, 800)],
            ["1 day ago", "12 days ago", "1 month ago", "12 months ago", "1 year ago", "2 years ago"],
        )
