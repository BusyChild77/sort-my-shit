from threading import Event, current_thread
from time import monotonic, sleep
from unittest import TestCase
from unittest.mock import Mock

from src.application.service.MainThread import MainThread
from src.application.service.TaskRunner import TaskRunner
from tests.application.service.FakeRoot import FakeRoot


class TaskRunnerTest(TestCase):
    TIMEOUT_SECONDS = 5

    def setUp(self):
        self.root = FakeRoot()
        self.main_thread = MainThread()
        self.main_thread.attach(self.root)
        self.task_runner = TaskRunner(self.main_thread)
        self.done = Mock()
        self.failed = Mock()

    def test_given_work_when_it_is_run_then_done_gets_its_result_back_on_the_tk_thread(self):
        threads = []
        self.done.side_effect = lambda result: threads.append(current_thread())

        self.task_runner.run(lambda: "scanned", self.done, self.failed)
        self.__wait_for_hand_back()
        self.root.tick()

        self.done.assert_called_once_with("scanned")
        self.assertEqual(threads, [current_thread()])
        self.assertFalse(self.task_runner.is_running())

    def test_given_work_that_raises_when_it_is_run_then_failed_gets_the_failure(self):
        failure = OSError("host is down")

        def work():
            raise failure

        self.task_runner.run(work, self.done, self.failed)
        self.__wait_for_hand_back()
        self.root.tick()

        self.failed.assert_called_once_with(failure)
        self.done.assert_not_called()

    def test_given_work_running_when_another_is_asked_for_then_it_is_refused(self):
        """Two scans deleting out of the same folders would each read a list the other
        is emptying."""
        release = Event()
        self.task_runner.run(release.wait, self.done, self.failed)

        try:
            self.assertFalse(self.task_runner.run(lambda: None, self.done, self.failed))
        finally:
            release.set()

    def test_given_the_window_closed_while_work_ran_when_it_ends_then_the_runner_is_free_again(self):
        release = Event()
        self.task_runner.run(release.wait, self.done, self.failed)

        self.root.destroy()
        release.set()
        self.__wait_until(lambda: not self.task_runner.is_running())

        self.done.assert_not_called()

    def test_given_a_cancelled_run_when_a_new_one_starts_then_it_is_not_cancelled(self):
        self.task_runner.cancel()
        self.assertTrue(self.task_runner.is_cancelled())

        self.task_runner.run(lambda: None, self.done, self.failed)

        self.assertFalse(self.task_runner.is_cancelled())

    def __wait_for_hand_back(self):
        self.__wait_until(lambda: self.main_thread.pending)

    def __wait_until(self, condition):
        deadline = monotonic() + self.TIMEOUT_SECONDS

        while not condition():
            self.assertLess(monotonic(), deadline, "the worker never handed back")
            sleep(0.001)
