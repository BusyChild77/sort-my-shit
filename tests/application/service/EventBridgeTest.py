from threading import Thread
from unittest import TestCase

from src.application.service.EventBridge import EventBridge
from src.application.service.MainThread import MainThread
from tests.application.service.FakeRoot import FakeRoot


class EventBridgeTest(TestCase):
    def setUp(self):
        self.root = FakeRoot()
        self.main_thread = MainThread()
        self.main_thread.attach(self.root)

        self.view = type("View", (), {"exists": True, "winfo_exists": lambda view: view.exists})()
        self.bridge = EventBridge(self.view, self.main_thread)
        self.drawn = []

    def test_given_status_lines_from_a_worker_when_the_window_draws_them_then_only_the_latest_is_drawn(self):
        """A binary comparison reports a status per file: only the last one is worth a
        frame."""
        status = self.bridge.listener_for("status", self.drawn.append)

        self.__from_worker(lambda: [status(f"Reading {index}.jpg") for index in range(500)])
        self.root.tick()

        self.assertEqual(self.drawn, ["Reading 499.jpg"])

    def test_given_output_lines_from_a_worker_when_the_window_draws_them_then_every_one_is_drawn_in_order(self):
        """An output line is the record of something that happened to a file."""
        output = self.bridge.listener_for("output", self.drawn.append)

        self.__from_worker(lambda: [output(f"Removed {index}.jpg") for index in range(500)])
        self.root.tick()

        self.assertEqual(self.drawn, [f"Removed {index}.jpg" for index in range(500)])

    def test_given_an_event_on_the_tk_thread_then_it_is_drawn_at_once(self):
        self.bridge.listener_for("status", self.drawn.append)("Cancelling")

        self.assertEqual(self.drawn, ["Cancelling"])

    def test_given_lines_from_a_worker_then_a_line_on_the_tk_thread_then_they_are_drawn_in_the_order_they_came(self):
        output = self.bridge.listener_for("output", self.drawn.append)

        self.__from_worker(lambda: output("from the worker"))
        output("from the tk thread")

        self.assertEqual(self.drawn, ["from the worker", "from the tk thread"])

    def test_given_a_view_destroyed_before_the_window_draws_when_it_does_then_nothing_is_drawn(self):
        """A theme change rebuilds every view, and a listener of the old one would draw
        into widgets that are gone."""
        output = self.bridge.listener_for("output", self.drawn.append)

        self.__from_worker(lambda: output("for a view about to go"))
        self.view.exists = False
        self.root.tick()

        self.assertEqual(self.drawn, [])

    def test_given_the_window_closed_when_a_worker_reports_then_nothing_is_kept_for_it(self):
        output = self.bridge.listener_for("output", self.drawn.append)
        self.root.destroy()

        self.__from_worker(lambda: output("after closing"))

        self.assertFalse(self.bridge.scheduled)

    @staticmethod
    def __from_worker(work):
        worker = Thread(target=work)
        worker.start()
        worker.join()
