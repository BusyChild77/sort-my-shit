from threading import Thread, current_thread
from unittest import TestCase

from src.application.service.MainThread import MainThread
from tests.application.service.FakeRoot import FakeRoot


class MainThreadTest(TestCase):
    def setUp(self):
        self.root = FakeRoot()
        self.main_thread = MainThread()
        self.main_thread.attach(self.root)
        self.ran = []

    def test_given_a_call_made_from_a_worker_when_the_window_has_not_ticked_yet_then_it_has_not_run(self):
        self.__from_worker(lambda: self.main_thread.call(self.ran.append, "worker"))

        self.assertEqual(self.ran, [])

        self.root.tick()

        self.assertEqual(self.ran, ["worker"])

    def test_given_a_call_made_from_a_worker_when_it_runs_then_it_runs_on_the_tk_thread(self):
        self.__from_worker(lambda: self.main_thread.call(lambda: self.ran.append(current_thread())))

        self.root.tick()

        self.assertEqual(self.ran, [current_thread()])

    def test_given_a_worker_handing_a_call_over_then_it_never_touches_tk(self):
        """A call into Tk from another thread waits for the Tk thread to run it, which is
        what held a scan up for every line it reported."""
        self.root.threads.clear()

        self.__from_worker(lambda: [self.main_thread.call(self.ran.append, index) for index in range(100)])

        self.assertEqual(self.root.threads, [])

    def test_given_a_call_made_on_the_tk_thread_then_it_runs_at_once_after_what_was_left_before_it(self):
        self.__from_worker(lambda: self.main_thread.call(self.ran.append, "left by the worker"))

        self.main_thread.call(self.ran.append, "made on the tk thread")

        self.assertEqual(self.ran, ["left by the worker", "made on the tk thread"])

    def test_given_a_tick_when_it_has_run_then_the_next_one_is_scheduled(self):
        self.root.tick()

        self.assertEqual(self.root.scheduled, [("after", MainThread.POLL_MS, self.main_thread.tick)])

    def test_given_a_call_that_raises_when_ticking_then_the_next_tick_is_scheduled_all_the_same(self):
        self.__from_worker(lambda: self.main_thread.call(lambda: 1 / 0))

        with self.assertRaises(ZeroDivisionError):
            self.root.tick()

        self.assertEqual(len(self.root.scheduled), 1)

    def test_given_the_window_destroyed_when_a_worker_calls_then_it_is_refused_and_what_was_left_never_runs(self):
        self.__from_worker(lambda: self.main_thread.call(self.ran.append, "left before closing"))
        self.root.destroy()

        refused = []
        self.__from_worker(lambda: refused.append(self.main_thread.call(self.ran.append, "after closing")))
        self.main_thread.run_pending()

        self.assertEqual(refused, [False])
        self.assertFalse(self.main_thread.is_open())
        self.assertEqual(self.ran, [])

    def test_given_no_window_yet_when_calling_then_it_is_refused(self):
        self.assertFalse(MainThread().call(self.ran.append, "too early"))

    @staticmethod
    def __from_worker(work):
        worker = Thread(target=work)
        worker.start()
        worker.join()
