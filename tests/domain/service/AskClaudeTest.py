from unittest import TestCase
from unittest.mock import Mock

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.AssistantRepositoryInterface import AssistantRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.assist.AskClaude import AskClaude
from src.domain.service.assist.FolderSortTools import FolderSortTools
from src.domain.service.assist.MemoryTools import MemoryTools
from src.domain.service.assist.SpaceTools import SpaceTools
from src.domain.service.folder.CheckFolder import CheckFolder


class AskClaudeTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.settings_repository.fetch_one.return_value = "/home/ness/Downloads"
        self.assistant_repository = Mock(AssistantRepositoryInterface)
        self.assistant_repository.converse.return_value = True
        self.folder_check = Mock(CheckFolder)
        self.folder_check.readable.side_effect = lambda folders: (folders, [])
        self.folder_check.warning.return_value = ""
        self.memory_tools = Mock(MemoryTools)
        self.space_tools = Mock(SpaceTools)
        self.folder_sort_tools = Mock(FolderSortTools)
        self.confirm = Mock()

        self.ask_claude = AskClaude(
            self.event_manager,
            self.settings_repository,
            self.assistant_repository,
            self.folder_check,
            self.memory_tools,
            self.space_tools,
            self.folder_sort_tools,
        )

    def test_given_the_memory_request_when_asking_then_claude_gets_the_memory_tools_and_nothing_else(self):
        self.ask_claude.optimize_memory(self.confirm)

        system, prompt, tools, on_text = self.assistant_repository.converse.call_args.args
        self.assertEqual(prompt, AskClaude.OPTIMIZE_MEMORY)
        self.assertIs(tools, self.memory_tools.build.return_value)
        self.memory_tools.build.assert_called_once_with(self.confirm)
        self.space_tools.build.assert_not_called()

    def test_given_the_space_request_when_asking_then_claude_gets_the_space_tools(self):
        self.ask_claude.clear_space(self.confirm)

        self.assertEqual(self.assistant_repository.converse.call_args.args[1], AskClaude.CLEAR_SPACE)
        self.space_tools.build.assert_called_once_with(self.confirm)

    def test_given_the_sort_request_when_asking_then_the_prompt_and_the_tools_name_the_chosen_folder(self):
        self.ask_claude.sort_folder(self.confirm)

        self.assertEqual(
            self.assistant_repository.converse.call_args.args[1],
            "Help me sort my files in /home/ness/Downloads",
        )
        self.folder_sort_tools.build.assert_called_once_with("/home/ness/Downloads", self.confirm)

    def test_given_a_folder_that_did_not_answer_when_asking_to_sort_it_then_claude_is_not_asked(self):
        self.folder_check.readable.side_effect = lambda folders: ([], folders)

        self.ask_claude.sort_folder(self.confirm)

        self.assistant_repository.converse.assert_not_called()

    def test_given_claude_writing_when_asking_then_its_text_goes_out_on_the_assistant_event(self):
        self.ask_claude.optimize_memory(self.confirm)

        on_text = self.assistant_repository.converse.call_args.args[3]
        on_text("Hello")

        self.event_manager.trigger.assert_any_call("assistant", "Hello")

    def test_given_a_conversation_that_stopped_early_when_asking_then_its_reason_is_left_on_the_status_line(self):
        self.assistant_repository.converse.return_value = False

        self.ask_claude.clear_space(self.confirm)

        self.assertNotIn(("status", "Done"), [call.args for call in self.event_manager.trigger.call_args_list])
