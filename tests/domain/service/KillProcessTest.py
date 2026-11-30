from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.task.CancellationInterface import CancellationInterface


class KillProcessTest(TestCase):
    CREATED = 100.0

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.process_repository = Mock(ProcessRepositoryInterface)
        self.process_repository.terminate.return_value = True
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False
        self.running = {}
        self.process_repository.fetch_one.side_effect = lambda pid: self.running.get(pid)

        self.kill_process = KillProcess(self.event_manager, self.process_repository, self.cancellation)

    def test_given_processes_when_killing_then_each_is_terminated_and_the_failures_counted(self):
        editor, locked = self.__still_running(self.__process(1, "editor")), self.__still_running(self.__process(2, "locked"))
        self.process_repository.terminate.side_effect = lambda process: process is editor

        self.assertEqual(self.kill_process.kill([editor, locked]), (0, 1))

        self.event_manager.trigger.assert_any_call("output", "Ended editor (1)")
        self.event_manager.trigger.assert_called_with("status", "Done, 1 process(es) could not be ended")

    def test_given_a_process_that_ran_since_it_was_listed_when_killing_then_it_is_kept_and_not_counted_as_a_failure(self):
        """Idle for an hour when listed, used again since: whatever it now holds would be
        lost."""
        listed = self.__process(1, "editor", cpu=4.0)
        self.running[1] = self.__process(1, "editor", cpu=4.5)

        self.assertEqual(self.kill_process.kill([listed]), (1, 0))

        self.process_repository.terminate.assert_not_called()
        self.event_manager.trigger.assert_any_call("output", "Kept editor (1), it has run since it was listed")
        self.event_manager.trigger.assert_called_with("status", "Done, 1 process(es) kept, having run since they were listed")

    def test_given_a_process_that_ended_since_it_was_listed_when_killing_then_nothing_is_sent_and_it_is_not_a_failure(self):
        listed = self.__process(1, "editor")

        self.assertEqual(self.kill_process.kill([listed]), (0, 0))

        self.process_repository.terminate.assert_not_called()
        self.event_manager.trigger.assert_called_with("status", "Done")

    def test_given_a_pid_now_held_by_another_process_when_killing_then_that_process_is_left_alone(self):
        listed = self.__process(1, "editor")
        self.running[1] = RunningProcess(1, "compiler", "ness", 100, 1.0, self.CREATED + 60, 1)

        self.kill_process.kill([listed])

        self.process_repository.terminate.assert_not_called()
        self.event_manager.trigger.assert_any_call("output", "Left editor (1) alone, it is no longer running")

    def test_given_processes_of_one_application_when_ending_the_first_wakes_the_others_then_they_are_ended_too(self):
        """Every process is asked again before any is ended: a helper waking up to its
        parent ending is not someone using it."""
        parent, helper = self.__still_running(self.__process(1, "parent")), self.__still_running(self.__process(2, "helper"))
        self.process_repository.terminate.side_effect = lambda process: self.__wake(helper)

        self.kill_process.kill([parent, helper])

        self.assertEqual([call.args[0] for call in self.process_repository.terminate.call_args_list], [parent, helper])

    def test_given_a_cancelled_run_when_killing_then_no_process_after_the_one_in_hand_is_touched(self):
        first, second = self.__still_running(self.__process(1, "first")), self.__still_running(self.__process(2, "second"))
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.kill_process.kill([first, second])

        self.process_repository.terminate.assert_called_once_with(first)

    def __still_running(self, process: RunningProcess) -> RunningProcess:
        self.running[process.pid] = RunningProcess(
            process.pid, process.name, process.username, process.memory, process.cpu_time, process.created, process.parent_pid
        )

        return process

    def __wake(self, process: RunningProcess) -> bool:
        self.running[process.pid].cpu_time += 0.5

        return True

    def __process(self, pid: int, name: str, cpu: float = 1.0) -> RunningProcess:
        return RunningProcess(pid, name, "ness", 100, cpu, self.CREATED, 1)
