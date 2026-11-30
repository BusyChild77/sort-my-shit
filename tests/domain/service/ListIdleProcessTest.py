from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.service.list.ListIdleProcess import ListIdleProcess
from src.domain.service.watch.WatchProcess import WatchProcess


class ListIdleProcessTest(TestCase):
    OWN_PID = 50
    USER = "ness"
    NOW = 1_800_000_000.0
    HOUR = 60 * 60
    LONG_AGO = NOW - 30 * 24 * HOUR

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.process_repository = Mock(ProcessRepositoryInterface)
        self.process_repository.own_pid.return_value = self.OWN_PID
        self.process_repository.current_user.return_value = self.USER
        self.watch_process = Mock(WatchProcess)

        self.list_idle_process = ListIdleProcess(self.event_manager, self.process_repository, self.watch_process)

        clock_patch = patch("src.domain.service.list.ListIdleProcess.time", return_value=self.NOW)
        clock_patch.start()
        self.addCleanup(clock_patch.stop)

    def test_given_processes_quiet_for_more_and_for_less_than_an_hour_when_listing_then_only_the_first_are_listed(self):
        self.__given([
            (self.__process(1, "editor"), self.__idle_since(self.NOW - self.HOUR - 1)),
            (self.__process(2, "compiler"), self.__busy()),
        ])

        self.assertEqual(self.__listed(), ["editor"])

    def test_given_a_process_quiet_for_exactly_an_hour_when_listing_then_it_is_listed(self):
        self.__given([(self.__process(1, "editor"), self.__idle_since(self.NOW - self.HOUR))])

        self.assertEqual(self.__listed(), ["editor"])

    def test_given_idle_processes_when_listing_then_the_one_holding_most_memory_comes_first(self):
        self.__given([
            (self.__process(1, "small", memory=10), self.__idle_since(self.LONG_AGO)),
            (self.__process(2, "big", memory=500), self.__idle_since(self.LONG_AGO)),
        ])

        self.assertEqual(self.__listed(), ["big", "small"])

    def test_given_idle_processes_when_listing_then_the_status_counts_them_and_the_memory_they_hold(self):
        self.__given([(self.__process(1, "editor", memory=300 * 1024 * 1024), self.__idle_since(self.LONG_AGO))])

        self.list_idle_process.list_idle_processes()

        self.event_manager.trigger.assert_called_with("status", "Done. 1 process(es) idle for an hour or more, holding 300 MB.")

    def test_given_another_users_process_when_listing_then_it_is_left_out(self):
        self.__given([(self.__process(1, "postgres", user="postgres"), self.__idle_since(self.LONG_AGO))])

        self.assertEqual(self.__listed(), [])

    def test_given_this_application_and_what_started_it_when_listing_then_neither_is_offered(self):
        """Ending the terminal or the launcher the app runs under ends the app."""
        self.__given([
            (self.__process(self.OWN_PID, "sortmyshit", parent=40), self.__idle_since(self.LONG_AGO)),
            (self.__process(40, "bash", parent=30), self.__idle_since(self.LONG_AGO)),
            (self.__process(30, "gnome-terminal-server", parent=1), self.__idle_since(self.LONG_AGO)),
            (self.__process(60, "editor", parent=1), self.__idle_since(self.LONG_AGO)),
        ])

        self.assertEqual(self.__listed(), ["editor"])

    def test_given_a_desktop_session_process_when_listing_then_it_is_protected_whatever_its_case(self):
        self.__given([
            (self.__process(1, "gnome-shell"), self.__idle_since(self.LONG_AGO)),
            (self.__process(2, "Explorer.EXE"), self.__idle_since(self.LONG_AGO)),
            (self.__process(3, "editor"), self.__idle_since(self.LONG_AGO)),
        ])

        self.assertEqual(self.__listed(), ["editor"])

    def test_given_a_process_quiet_since_first_seen_minutes_ago_when_listing_then_it_is_not_listed_and_the_status_says_when_to_look_again(self):
        """The first look the app ever takes cannot tell an idle process from a busy one,
        and a count of none must not read as nothing idle."""
        first_seen = self.NOW - 10 * 60 - 30
        self.__given([(self.__process(1, "editor"), ProcessSighting(1, self.LONG_AGO, 1.0, self.NOW, self.LONG_AGO, first_seen))])

        self.assertEqual(self.__listed(), [])
        look_again = datetime.fromtimestamp(first_seen + self.HOUR + 30).strftime("%H:%M")
        self.event_manager.trigger.assert_called_with(
            "status",
            f"Done. 0 process(es) idle for an hour or more, holding 0 MB. 1 more may be: look again at {look_again} with the app still open.",
        )

    def test_given_processes_seen_at_different_times_when_listing_then_the_time_to_look_again_is_when_the_last_has_been_watched_an_hour(self):
        first_seen = self.NOW - 50 * 60
        seen_moving = self.NOW - 5 * 60
        self.__given([
            (self.__process(1, "editor"), ProcessSighting(1, self.LONG_AGO, 1.0, self.NOW, self.LONG_AGO, first_seen)),
            (self.__process(2, "chat"), ProcessSighting(2, self.LONG_AGO, 1.0, self.NOW, self.LONG_AGO, seen_moving)),
        ])

        self.list_idle_process.list_idle_processes()

        look_again = datetime.fromtimestamp(seen_moving + self.HOUR).strftime("%H:%M")
        self.assertIn(f"2 more may be: look again at {look_again}", self.event_manager.trigger.call_args.args[1])

    def test_given_a_process_that_ran_within_the_hour_when_listing_then_it_is_neither_listed_nor_counted_as_one_that_may_be(self):
        self.__given([(self.__process(1, "compiler"), self.__busy())])

        self.list_idle_process.list_idle_processes()

        self.event_manager.trigger.assert_called_with("status", "Done. 0 process(es) idle for an hour or more, holding 0 MB.")

    def test_given_a_process_started_ten_minutes_ago_when_listing_then_it_is_known_not_to_have_been_idle_for_an_hour(self):
        started = self.NOW - 10 * 60
        self.__given([(self.__process(1, "newcomer", created=started), ProcessSighting(1, started, 0.5, self.NOW, started, started))])

        self.list_idle_process.list_idle_processes()

        self.event_manager.trigger.assert_called_with("status", "Done. 0 process(es) idle for an hour or more, holding 0 MB.")

    def __given(self, watched: list[tuple[RunningProcess, ProcessSighting]]):
        processes = [process for process, sighting in watched]
        sightings = {process.pid: sighting for process, sighting in watched}

        for pid, sighting in sightings.items():
            sighting.pid = pid

        self.watch_process.look.return_value = (processes, sightings)

    def __listed(self) -> list[str]:
        return [process.name for process in self.list_idle_process.list_idle_processes()]

    def __idle_since(self, quiet_since: float) -> ProcessSighting:
        return ProcessSighting(0, self.LONG_AGO, 1.0, self.NOW, self.LONG_AGO, quiet_since)

    def __busy(self) -> ProcessSighting:
        """Seen moving between the last two looks, both within the hour."""
        return ProcessSighting(0, self.LONG_AGO, 1.0, self.NOW, self.NOW - 10 * 60, self.NOW - 5 * 60)

    def __process(self, pid: int, name: str, memory: int = 100, user: str = USER, created: float = LONG_AGO,
                  parent: int = 1) -> RunningProcess:
        return RunningProcess(pid, name, user, memory, 1.0, created, parent)
