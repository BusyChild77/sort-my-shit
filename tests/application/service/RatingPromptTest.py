from os import path as os_path
from unittest import TestCase
from unittest.mock import Mock, patch
from webbrowser import Error as BrowserError

from src.application.component.SMSRatingDialog import SMSRatingDialog
from src.application.service.RatingPrompt import RatingPrompt
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.domain.entity.Theme import Theme
from src.domain.service.rate.ScheduleRating import ScheduleRating


class FakeWindow:
    """The window the prompt sits over: what it schedules runs when the test calls
    run_scheduled(), and whether it is on screen or held by another dialog is up to the
    test."""

    def __init__(self):
        self.scheduled = []
        self.viewable = True
        self.grab = None
        self.clipboard = None

    def after(self, delay_in_ms: int, callback):
        self.scheduled.append((delay_in_ms, callback))

    def run_scheduled(self) -> int:
        delay_in_ms, callback = self.scheduled.pop(0)
        callback()
        return delay_in_ms

    def winfo_viewable(self) -> bool:
        return self.viewable

    def grab_current(self):
        return self.grab

    def clipboard_clear(self):
        self.clipboard = ""

    def clipboard_append(self, text: str):
        self.clipboard += text


class RatingPromptTest(TestCase):
    """The rating prompt only speaks up on the launches it was scheduled for, never over
    another dialog or a running action, and a user who says no for good is not asked
    again."""

    PROJECT = os_path.dirname(os_path.dirname(os_path.dirname(os_path.dirname(os_path.abspath(__file__)))))
    RELEASE_WORKFLOW = os_path.join(".github", "workflows", "release.yml")

    def setUp(self):
        self.schedule = Mock(ScheduleRating)
        self.schedule.count_launch.return_value = True
        self.task_runner = Mock(TaskRunner)
        self.task_runner.is_running.return_value = False
        self.theme = Theme()
        theme_provider = Mock(ThemeProvider)
        theme_provider.get.return_value = self.theme

        self.window = FakeWindow()
        self.prompt = RatingPrompt(self.schedule, theme_provider, self.task_runner)

        for target, name in (
            ("src.application.service.RatingPrompt.SMSRatingDialog.ask", "dialog"),
            ("src.application.service.RatingPrompt.SMSMessageDialog", "message_dialog"),
            ("src.application.service.RatingPrompt.open_new_tab", "open_new_tab"),
        ):
            patcher = patch(target)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

        self.dialog.return_value = SMSRatingDialog.LATER
        self.open_new_tab.return_value = True

    def test_given_a_launch_that_does_not_ask_when_starting_then_nothing_is_scheduled(self):
        self.schedule.count_launch.return_value = False

        self.prompt.check_on_startup(self.window)

        self.assertEqual(self.window.scheduled, [])

    def test_given_a_launch_that_asks_when_starting_then_the_question_waits_before_being_put(self):
        self.prompt.check_on_startup(self.window)

        self.dialog.assert_not_called()
        self.assertEqual(self.window.run_scheduled(), RatingPrompt.STARTUP_DELAY_IN_MS)
        self.dialog.assert_called_once_with(self.window, self.theme)

    def test_given_an_action_running_when_the_question_is_due_then_it_waits_for_the_action_to_end(self):
        self.task_runner.is_running.return_value = True
        self.prompt.check_on_startup(self.window)
        self.window.run_scheduled()

        self.dialog.assert_not_called()

        self.task_runner.is_running.return_value = False

        self.assertEqual(self.window.run_scheduled(), RatingPrompt.RETRY_DELAY_IN_MS)
        self.dialog.assert_called_once()

    def test_given_another_dialog_open_when_the_question_is_due_then_it_waits_for_it_to_close(self):
        """The update prompt or a confirmation holds the grab, and two modals stacked
        over each other is one too many."""
        self.window.grab = object()
        self.prompt.check_on_startup(self.window)
        self.window.run_scheduled()

        self.dialog.assert_not_called()

        self.window.grab = None
        self.window.run_scheduled()

        self.dialog.assert_called_once()

    def test_given_the_window_is_not_on_screen_when_the_question_is_due_then_it_waits_for_the_window(self):
        self.window.viewable = False
        self.prompt.check_on_startup(self.window)
        self.window.run_scheduled()

        self.dialog.assert_not_called()

        self.window.viewable = True
        self.window.run_scheduled()

        self.dialog.assert_called_once()

    def test_given_the_user_ticks_never_again_when_closing_the_question_then_it_is_never_asked_again(self):
        self.dialog.return_value = SMSRatingDialog.NEVER

        self.__answer()

        self.schedule.stop_asking.assert_called_once()
        self.schedule.asked.assert_not_called()
        self.open_new_tab.assert_not_called()

    def test_given_the_user_answers_not_now_when_closing_the_question_then_a_fresh_countdown_starts(self):
        self.__answer()

        self.schedule.asked.assert_called_once()
        self.schedule.stop_asking.assert_not_called()
        self.open_new_tab.assert_not_called()

    def test_given_the_user_rates_when_the_browser_opens_then_the_review_page_is_shown_and_the_questions_end(self):
        self.dialog.return_value = SMSRatingDialog.RATE

        self.__answer()

        self.open_new_tab.assert_called_once_with(RatingPrompt.REVIEW_URL)
        self.schedule.stop_asking.assert_called_once()
        self.schedule.asked.assert_not_called()

    def test_given_the_user_rates_when_no_browser_opens_then_the_link_is_copied_and_the_questions_end(self):
        """The click is what ends the questions, not the page opening: the link is on
        the clipboard, and asking again would be asking someone who already said yes."""
        for refusal in ({"return_value": False}, {"side_effect": BrowserError("no browser")}, {"side_effect": OSError()}):
            with self.subTest(refusal=refusal):
                self.open_new_tab.reset_mock(return_value=True, side_effect=True)
                self.open_new_tab.configure_mock(**refusal)
                self.schedule.reset_mock()
                self.dialog.return_value = SMSRatingDialog.RATE

                self.__answer()

                self.assertEqual(self.window.clipboard, RatingPrompt.REVIEW_URL)
                self.message_dialog.inform.assert_called()
                self.schedule.stop_asking.assert_called_once()
                self.schedule.asked.assert_not_called()

    def test_given_the_review_link_when_reading_it_then_it_is_served_over_https(self):
        self.assertTrue(RatingPrompt.REVIEW_URL.startswith("https://sourceforge.net/projects/"))

    def test_given_the_release_workflow_when_reading_its_mirror_then_it_is_the_project_the_review_link_points_at(self):
        """The releases are mirrored to one SourceForge project and the link sends users
        to rate one: nothing breaks when the two drift, the ratings simply land on
        somebody else's project."""
        with open(os_path.join(self.PROJECT, self.RELEASE_WORKFLOW), encoding="utf-8") as workflow:
            projects = [
                line.split(":", 1)[1].strip()
                for line in workflow
                if line.strip().startswith("SOURCEFORGE_PROJECT:")
            ]

        self.assertEqual(projects, [RatingPrompt.PROJECT])

    def __answer(self):
        self.prompt.check_on_startup(self.window)
        self.window.run_scheduled()
