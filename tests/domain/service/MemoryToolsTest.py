from json import loads
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.service.assist.MemoryTools import MemoryTools
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.service.list.ListIdleProcess import ListIdleProcess


class MemoryToolsTest(TestCase):
    EDITOR = RunningProcess(10, "editor", "ness", 300 * 1024 * 1024, 1.0, 100, 1)
    CHAT = RunningProcess(11, "chat", "ness", 100 * 1024 * 1024, 1.0, 100, 1)

    def setUp(self):
        self.list_idle_process = Mock(ListIdleProcess)
        self.list_idle_process.list_idle_processes.return_value = [self.EDITOR, self.CHAT]
        self.kill_process = Mock(KillProcess)
        self.kill_process.kill.return_value = (0, 0)
        self.confirm = Mock(return_value=True)

        self.tools = {tool.name: tool for tool in MemoryTools(self.list_idle_process, self.kill_process).build(self.confirm)}

    def test_given_idle_processes_when_listing_then_claude_reads_their_pid_name_and_memory(self):
        listed = loads(self.tools["list_idle_processes"].run({}))

        self.assertEqual(listed["idle_processes"][0], {"pid": 10, "name": "editor", "memory_mb": 300})
        self.assertEqual(listed["total"], 2)

    def test_given_listed_processes_the_user_agrees_to_end_when_killing_then_they_are_ended(self):
        self.tools["list_idle_processes"].run({})

        answer = self.tools["kill_processes"].run({"pids": [10]})

        self.kill_process.kill.assert_called_once_with([self.EDITOR])
        self.assertEqual(answer, "1 process(es) ended, 0 kept because they ran since they were listed, 0 could not be ended.")
        self.assertEqual(self.confirm.call_args.args[1], ["editor (10), 300 MB"])

    def test_given_a_listed_process_that_ran_since_when_killing_then_claude_is_told_it_was_kept(self):
        self.tools["list_idle_processes"].run({})
        self.kill_process.kill.return_value = (1, 0)

        answer = self.tools["kill_processes"].run({"pids": [10, 11]})

        self.assertEqual(answer, "1 process(es) ended, 1 kept because they ran since they were listed, 0 could not be ended.")

    def test_given_the_user_declines_when_killing_then_nothing_is_ended(self):
        self.tools["list_idle_processes"].run({})
        self.confirm.return_value = False

        answer = self.tools["kill_processes"].run({"pids": [10]})

        self.kill_process.kill.assert_not_called()
        self.assertIn("declined", answer)

    def test_given_a_pid_the_listing_did_not_return_when_killing_then_it_is_refused_before_asking(self):
        """Claude only ever ends what the app itself found idle."""
        self.tools["list_idle_processes"].run({})

        with self.assertRaises(ValueError):
            self.tools["kill_processes"].run({"pids": [10, 1]})

        self.confirm.assert_not_called()
        self.kill_process.kill.assert_not_called()

    def test_given_nothing_listed_yet_when_killing_then_it_is_refused(self):
        with self.assertRaises(ValueError):
            self.tools["kill_processes"].run({"pids": [10]})

    def test_given_arguments_that_are_not_a_list_of_pids_when_killing_then_they_are_refused(self):
        self.tools["list_idle_processes"].run({})

        for arguments in ({}, {"pids": "10"}, {"pids": []}, {"pids": ["10"]}):
            with self.assertRaises(ValueError):
                self.tools["kill_processes"].run(arguments)

    def test_given_two_conversations_when_listing_then_one_does_not_see_what_the_other_listed(self):
        self.tools["list_idle_processes"].run({})
        other = {tool.name: tool for tool in MemoryTools(self.list_idle_process, self.kill_process).build(self.confirm)}

        with self.assertRaises(ValueError):
            other["kill_processes"].run({"pids": [10]})
