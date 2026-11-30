from unittest import TestCase
from unittest.mock import Mock

from src.application.service.IdleWatch import IdleWatch
from src.domain.service.watch.WatchProcess import WatchProcess


class IdleWatchTest(TestCase):
    JOIN_SECONDS = 5

    def setUp(self):
        self.watch_process = Mock(WatchProcess)
        self.idle_watch = IdleWatch(self.watch_process)
        self.addCleanup(self.idle_watch.stop)

    def test_given_the_window_open_when_the_watch_runs_then_it_looks_again_every_interval_until_stopped(self):
        self.idle_watch.STARTUP_DELAY_SECONDS = 0
        self.idle_watch.INTERVAL_SECONDS = 0
        self.watch_process.look.side_effect = lambda: self.__stop_after(3)

        self.idle_watch.start()
        self.idle_watch.thread.join(self.JOIN_SECONDS)

        self.assertFalse(self.idle_watch.thread.is_alive())
        self.assertEqual(self.watch_process.look.call_count, 3)

    def test_given_the_window_closed_before_the_first_look_when_stopping_then_nothing_is_looked_at_and_the_watch_ends_at_once(self):
        self.idle_watch.STARTUP_DELAY_SECONDS = 60

        self.idle_watch.start()
        self.idle_watch.stop()
        self.idle_watch.thread.join(self.JOIN_SECONDS)

        self.assertFalse(self.idle_watch.thread.is_alive())
        self.watch_process.look.assert_not_called()

    def __stop_after(self, looks: int):
        if self.watch_process.look.call_count >= looks:
            self.idle_watch.stop()
