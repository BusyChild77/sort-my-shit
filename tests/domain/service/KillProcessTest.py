from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.task.CancellationInterface import CancellationInterface


class KillProcessTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.process_repository = Mock(ProcessRepositoryInterface)
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.kill_process = KillProcess(self.event_manager, self.process_repository, self.cancellation)

    def test_given_processes_when_killing_then_each_is_terminated_and_the_failures_counted(self):
        editor, locked = self.__process(1, "editor"), self.__process(2, "locked")
        self.process_repository.terminate.side_effect = lambda process: process is editor

        self.assertEqual(self.kill_process.kill([editor, locked]), 1)

        self.event_manager.trigger.assert_any_call("output", "Ended editor (1)")
        self.event_manager.trigger.assert_called_with("status", "Done, 1 process(es) could not be ended")

    def test_given_a_cancelled_run_when_killing_then_no_process_after_the_one_in_hand_is_touched(self):
        first, second = self.__process(1, "first"), self.__process(2, "second")
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.kill_process.kill([first, second])

        self.process_repository.terminate.assert_called_once_with(first)

    @staticmethod
    def __process(pid: int, name: str) -> RunningProcess:
        return RunningProcess(pid, name, "ness", 100, 1.0, 100, 1)
