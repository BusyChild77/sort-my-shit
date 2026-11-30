from subprocess import Popen
from sys import executable
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.repository.ProcessRepository import ProcessRepository


class ProcessRepositoryTest(TestCase):
    """Against a process of its own, started here and always ended in tearDown."""

    def setUp(self):
        self.child = Popen([executable, "-c", "import time; time.sleep(60)"])
        self.repository = ProcessRepository(Mock(EventManagerInterface))

    def tearDown(self):
        if self.child.poll() is None:
            self.child.kill()
        self.child.wait()

    def test_given_a_running_process_when_fetching_all_then_it_is_listed_with_its_parent_and_owner(self):
        child = self.__child()

        self.assertEqual(child.parent_pid, self.repository.own_pid())
        self.assertEqual(child.username, self.repository.current_user())
        self.assertGreater(child.memory, 0)

    def test_given_a_listed_process_when_fetching_it_again_then_it_reads_back_as_it_was_listed(self):
        """An ending compares the processor time read here with the one listed: two ways
        of reading it that disagreed would keep every process as one that ran."""
        listed = self.__child()

        fetched = self.repository.fetch_one(listed.pid)

        self.assertEqual(
            (fetched.pid, fetched.name, fetched.created, fetched.cpu_time, fetched.parent_pid),
            (listed.pid, listed.name, listed.created, listed.cpu_time, listed.parent_pid),
        )

    def test_given_a_process_that_has_ended_when_fetching_it_then_there_is_none(self):
        pid = self.child.pid
        self.child.kill()
        self.child.wait()

        self.assertIsNone(self.repository.fetch_one(pid))

    def test_given_a_running_process_when_terminating_it_then_it_ends(self):
        self.assertTrue(self.repository.terminate(self.__child()))

        self.assertIsNotNone(self.child.poll())

    def test_given_a_pid_now_held_by_another_process_when_terminating_then_that_process_is_left_alone(self):
        """A pid handed to a new process since it was listed is not the process the
        user picked. That one has ended already, which is what was asked for."""
        listed = self.__child()
        earlier = RunningProcess(listed.pid, listed.name, listed.username, listed.memory, 0, listed.created - 100, 1)

        self.assertTrue(self.repository.terminate(earlier))

        self.assertIsNone(self.child.poll())

    def __child(self) -> RunningProcess:
        return next(process for process in self.repository.fetch_all() if process.pid == self.child.pid)
