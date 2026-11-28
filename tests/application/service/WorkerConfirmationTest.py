from threading import Thread
from time import monotonic, sleep
from unittest import TestCase
from unittest.mock import patch

from src.application.service.MainThread import MainThread
from src.application.service.WorkerConfirmation import WorkerConfirmation
from src.domain.entity.Theme import Theme
from tests.application.service.FakeRoot import FakeRoot


class WorkerConfirmationTest(TestCase):
    """What Claude proposes is put to the user from the worker the conversation runs
    in, and nothing runs without a yes."""

    TIMEOUT_SECONDS = 5

    def setUp(self):
        self.root = FakeRoot()
        self.main_thread = MainThread()
        self.main_thread.attach(self.root)
        self.confirmation = WorkerConfirmation(self.main_thread)

        dialog = patch("src.application.service.WorkerConfirmation.SMSMessageDialog")
        self.dialog = dialog.start()
        self.addCleanup(dialog.stop)
        self.dialog.ask.return_value = True

    def test_given_the_user_agrees_when_asked_from_a_worker_then_the_worker_hears_yes(self):
        answers = self.__ask_from_worker()

        self.__tick_until(lambda: answers)

        self.assertEqual(answers, [True])

    def test_given_the_user_declines_when_asked_from_a_worker_then_the_worker_hears_no(self):
        self.dialog.ask.return_value = False
        answers = self.__ask_from_worker()

        self.__tick_until(lambda: answers)

        self.assertEqual(answers, [False])

    def test_given_the_window_closed_before_the_question_was_put_then_the_worker_hears_no(self):
        answers = self.__ask_from_worker()

        self.root.destroy()
        self.__wait_until(lambda: answers)

        self.assertEqual(answers, [False])
        self.dialog.ask.assert_not_called()

    def test_given_more_items_than_fit_when_asking_then_the_rest_is_counted(self):
        answers = self.__ask_from_worker([f"file {index}" for index in range(WorkerConfirmation.DETAILS_LIMIT + 3)])

        self.__tick_until(lambda: answers)

        details = self.dialog.ask.call_args.kwargs["details"]
        self.assertEqual(len(details), WorkerConfirmation.DETAILS_LIMIT + 1)
        self.assertEqual(details[-1], "and 3 more")

    def __ask_from_worker(self, details=None) -> list:
        answers = []
        Thread(
            target=lambda: answers.append(self.confirmation.ask(None, Theme(), "Ask Claude", "Delete?", details or [])),
            daemon=True,
        ).start()
        return answers

    def __tick_until(self, condition):
        self.__wait_until(lambda: self.main_thread.pending or condition())
        self.root.tick()
        self.__wait_until(condition)

    def __wait_until(self, condition):
        deadline = monotonic() + self.TIMEOUT_SECONDS

        while not condition():
            self.assertLess(monotonic(), deadline, "the worker never got its answer")
            sleep(0.001)
