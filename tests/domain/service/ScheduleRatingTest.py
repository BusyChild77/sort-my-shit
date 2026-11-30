from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.rate.ScheduleRating import ScheduleRating


class ScheduleRatingTest(TestCase):
    """Which launch asks for a rating: one a random number of launches away, never one
    after the user said no for good, and never one counted from a value a hand edited
    settings file made up."""

    def setUp(self):
        self.settings = {ScheduleRating.ASK: True, ScheduleRating.COUNTDOWN: None}

        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.settings_repository.fetch_one.side_effect = lambda name: self.settings[name]
        self.settings_repository.save_one.side_effect = lambda name, value: self.settings.__setitem__(name, value)

        self.schedule = ScheduleRating(self.settings_repository)

    def test_given_a_first_launch_when_counting_it_then_it_does_not_ask_and_a_countdown_is_drawn(self):
        self.assertFalse(self.schedule.count_launch())

        self.assertGreaterEqual(self.settings[ScheduleRating.COUNTDOWN], ScheduleRating.MINIMUM_LAUNCHES - 1)
        self.assertLessEqual(self.settings[ScheduleRating.COUNTDOWN], ScheduleRating.MAXIMUM_LAUNCHES - 1)

    def test_given_launches_left_when_counting_one_then_it_does_not_ask_and_one_less_is_left(self):
        self.settings[ScheduleRating.COUNTDOWN] = 4

        self.assertFalse(self.schedule.count_launch())
        self.assertEqual(self.settings[ScheduleRating.COUNTDOWN], 3)

    def test_given_one_launch_left_when_counting_it_then_it_asks(self):
        self.settings[ScheduleRating.COUNTDOWN] = 1

        self.assertTrue(self.schedule.count_launch())
        self.assertEqual(self.settings[ScheduleRating.COUNTDOWN], 0)

    def test_given_a_launch_closed_before_the_question_was_put_when_counting_the_next_then_it_asks_again(self):
        self.settings[ScheduleRating.COUNTDOWN] = 0

        self.assertTrue(self.schedule.count_launch())
        self.assertEqual(self.settings[ScheduleRating.COUNTDOWN], 0)

    def test_given_a_new_countdown_when_counting_every_launch_then_the_question_comes_after_as_many_as_were_drawn(self):
        with patch("src.domain.service.rate.ScheduleRating.randint", return_value=7):
            launches = [self.schedule.count_launch() for _ in range(7)]

        self.assertEqual(launches, [False] * 6 + [True])

    def test_given_the_user_stopped_the_questions_when_counting_a_launch_then_it_never_asks_and_nothing_is_saved(self):
        self.settings[ScheduleRating.ASK] = False
        self.settings[ScheduleRating.COUNTDOWN] = 0

        self.assertFalse(self.schedule.count_launch())
        self.settings_repository.save_one.assert_not_called()

    def test_given_a_countdown_a_hand_edited_file_made_up_when_counting_a_launch_then_it_is_drawn_again_rather_than_asking(self):
        for made_up in ("soon", -3, 2.5, True, False, [1]):
            with self.subTest(countdown=made_up):
                self.settings[ScheduleRating.COUNTDOWN] = made_up

                with patch("src.domain.service.rate.ScheduleRating.randint", return_value=9):
                    self.assertFalse(self.schedule.count_launch())

                self.assertEqual(self.settings[ScheduleRating.COUNTDOWN], 8)

    def test_given_the_question_was_put_when_the_user_answers_later_then_a_fresh_countdown_is_drawn(self):
        self.settings[ScheduleRating.COUNTDOWN] = 0

        with patch("src.domain.service.rate.ScheduleRating.randint", return_value=11) as randint:
            self.schedule.asked()

        randint.assert_called_once_with(ScheduleRating.MINIMUM_LAUNCHES, ScheduleRating.MAXIMUM_LAUNCHES)
        self.assertEqual(self.settings[ScheduleRating.COUNTDOWN], 11)
        self.assertTrue(self.settings[ScheduleRating.ASK])

    def test_given_enough_draws_when_drawing_countdowns_then_every_interval_comes_out_and_none_outside_the_bounds(self):
        """An interval that could never be drawn would go unnoticed otherwise."""
        drawn = set()

        for _ in range(2000):
            self.schedule.asked()
            drawn.add(self.settings[ScheduleRating.COUNTDOWN])

        self.assertEqual(drawn, set(range(ScheduleRating.MINIMUM_LAUNCHES, ScheduleRating.MAXIMUM_LAUNCHES + 1)))

    def test_given_the_user_opts_out_when_stopping_then_the_choice_is_saved(self):
        self.schedule.stop_asking()

        self.settings_repository.save_one.assert_called_once_with(ScheduleRating.ASK, False)
