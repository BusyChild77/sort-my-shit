from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.service.list.ListIdleProcess import ListIdleProcess
from src.domain.task.CancellationInterface import CancellationInterface


class ListIdleProcessTest(TestCase):
    OWN_PID = 50
    USER = "ness"

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.process_repository = Mock(ProcessRepositoryInterface)
        self.process_repository.own_pid.return_value = self.OWN_PID
        self.process_repository.current_user.return_value = self.USER
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.list_idle_process = ListIdleProcess(self.event_manager, self.process_repository, self.cancellation)

        sleep_patch = patch("src.domain.service.list.ListIdleProcess.sleep")
        self.sleep = sleep_patch.start()
        self.addCleanup(sleep_patch.stop)

        self.clock = iter(range(1000))
        clock_patch = patch("src.domain.service.list.ListIdleProcess.monotonic", side_effect=lambda: next(self.clock))
        clock_patch.start()
        self.addCleanup(clock_patch.stop)

    def test_given_processes_that_did_and_did_not_work_when_listing_then_only_the_idle_ones_are_listed(self):
        self.__given_samples(
            [self.__process(1, "editor", cpu=5.0), self.__process(2, "compiler", cpu=5.0)],
            [self.__process(1, "editor", cpu=5.0), self.__process(2, "compiler", cpu=9.0)],
        )

        self.assertEqual([process.name for process in self.list_idle_process.list_idle_processes()], ["editor"])

    def test_given_idle_processes_when_listing_then_the_one_holding_most_memory_comes_first(self):
        processes = [self.__process(1, "small", memory=10), self.__process(2, "big", memory=500)]
        self.__given_samples(processes, processes)

        self.assertEqual([process.name for process in self.list_idle_process.list_idle_processes()], ["big", "small"])

    def test_given_another_users_process_when_listing_then_it_is_left_out(self):
        processes = [self.__process(1, "postgres", user="postgres")]
        self.__given_samples(processes, processes)

        self.assertEqual(self.list_idle_process.list_idle_processes(), [])

    def test_given_this_application_and_what_started_it_when_listing_then_neither_is_offered(self):
        """Ending the terminal or the launcher the app runs under ends the app."""
        processes = [
            self.__process(self.OWN_PID, "sortmyshit", parent=40),
            self.__process(40, "bash", parent=30),
            self.__process(30, "gnome-terminal-server", parent=1),
            self.__process(60, "editor", parent=1),
        ]
        self.__given_samples(processes, processes)

        self.assertEqual([process.name for process in self.list_idle_process.list_idle_processes()], ["editor"])

    def test_given_a_desktop_session_process_when_listing_then_it_is_protected_whatever_its_case(self):
        processes = [self.__process(1, "gnome-shell"), self.__process(2, "Explorer.EXE"), self.__process(3, "editor")]
        self.__given_samples(processes, processes)

        self.assertEqual([process.name for process in self.list_idle_process.list_idle_processes()], ["editor"])

    def test_given_a_pid_handed_to_a_new_process_during_the_watch_when_listing_then_it_is_left_out(self):
        self.__given_samples([self.__process(1, "old", created=100)], [self.__process(1, "new", created=200)])

        self.assertEqual(self.list_idle_process.list_idle_processes(), [])

    def test_given_a_process_started_during_the_watch_when_listing_then_it_is_left_out(self):
        self.__given_samples([], [self.__process(1, "newcomer")])

        self.assertEqual(self.list_idle_process.list_idle_processes(), [])

    def test_given_a_cancelled_watch_when_listing_then_nothing_is_listed_and_processes_are_not_read_again(self):
        self.cancellation.is_cancelled.return_value = True
        self.process_repository.fetch_all.return_value = [self.__process(1, "editor")]

        self.assertEqual(self.list_idle_process.list_idle_processes(), [])
        self.process_repository.fetch_all.assert_called_once()

    def __given_samples(self, before: list, after: list):
        self.process_repository.fetch_all.side_effect = [before, after]

    def __process(self, pid: int, name: str, cpu: float = 1.0, memory: int = 100, user: str = USER,
                  created: float = 100, parent: int = 1) -> RunningProcess:
        return RunningProcess(pid, name, user, memory, cpu, created, parent)
