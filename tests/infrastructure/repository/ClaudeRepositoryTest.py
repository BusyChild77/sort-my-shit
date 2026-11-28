from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import anthropic
import httpx2

from src.domain.entity.AssistantTool import AssistantTool
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface
from src.infrastructure.repository.ClaudeRepository import ClaudeRepository


class FakeStream:
    """What client.beta.messages.stream hands back: text events, then the whole
    message. error is raised while iterating, the way the SDK raises on a tool input it
    cannot parse."""

    def __init__(self, response, texts: tuple = (), error: Exception | None = None):
        self.response = response
        self.texts = texts
        self.error = error

    def __enter__(self):
        return self

    def __exit__(self, *exception):
        return False

    def __iter__(self):
        if self.error is not None:
            raise self.error

        return iter([SimpleNamespace(type="text", text=text) for text in self.texts])

    def get_final_message(self):
        return self.response


class ClaudeRepositoryTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.settings_repository.fetch_one.return_value = "sk-test"
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.client = Mock()
        self.anthropic_client = patch("anthropic.Anthropic", return_value=self.client).start()
        self.addCleanup(patch.stopall)

        self.listing = Mock(return_value='{"idle_processes": []}')
        self.tool = AssistantTool("list_idle_processes", "List them.", {"type": "object", "properties": {}}, self.listing)
        self.texts = []

        self.repository = ClaudeRepository(self.event_manager, self.settings_repository, self.cancellation)

    def test_given_claude_calling_a_tool_when_conversing_then_the_tool_runs_and_its_answer_is_sent_back(self):
        self.__given_turns(
            FakeStream(self.__message("tool_use", self.__tool_use("toolu_1", {})), texts=("Let me look.",)),
            FakeStream(self.__message("end_turn", self.__text("Nothing is idle.")), texts=("Nothing is idle.",)),
        )

        self.assertTrue(self.__converse())

        self.listing.assert_called_once_with({})
        sent = self.client.beta.messages.stream.call_args_list[1].kwargs["messages"]
        self.assertEqual(sent[-1], {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "toolu_1", "content": '{"idle_processes": []}'},
        ]})
        self.assertEqual("".join(self.texts), "Let me look.\n\nNothing is idle.\n\n")

    def test_given_a_request_when_conversing_then_tools_stream_their_input_and_refusals_fall_back(self):
        self.__given_turns(FakeStream(self.__message("end_turn", self.__text("Done."))))

        self.__converse()

        request = self.client.beta.messages.stream.call_args.kwargs
        self.assertEqual(request["model"], "claude-opus-5-5")
        self.assertEqual(request["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", request["betas"])
        self.assertTrue(request["tools"][0]["eager_input_streaming"])

    def test_given_a_tool_refusing_its_arguments_when_conversing_then_claude_gets_an_error_to_correct(self):
        self.listing.side_effect = ValueError("pids must be a list")
        self.__given_turns(
            FakeStream(self.__message("tool_use", self.__tool_use("toolu_1", {"pids": "1"}))),
            FakeStream(self.__message("end_turn", self.__text("Sorry."))),
        )

        self.assertTrue(self.__converse())

        result = self.client.beta.messages.stream.call_args_list[1].kwargs["messages"][-1]["content"][0]
        self.assertTrue(result["is_error"])
        self.assertIn("pids must be a list", result["content"])

    def test_given_a_refusal_when_conversing_then_the_tools_of_that_turn_never_run(self):
        """A refusal can cut a tool call off halfway through its arguments."""
        self.__given_turns(FakeStream(self.__message("refusal", self.__tool_use("toolu_1", {}))))

        self.assertFalse(self.__converse())

        self.listing.assert_not_called()
        self.event_manager.trigger.assert_called_with("status", "Claude declined this request.")

    def test_given_an_answer_cut_off_while_calling_a_tool_when_conversing_then_the_tool_never_runs(self):
        self.__given_turns(FakeStream(self.__message("max_tokens", self.__tool_use("toolu_1", {}))))

        self.assertFalse(self.__converse())

        self.listing.assert_not_called()

    def test_given_a_tool_input_that_cannot_be_parsed_when_conversing_then_the_turn_is_asked_again(self):
        self.__given_turns(
            FakeStream(None, error=ValueError("Unable to parse tool parameter JSON")),
            FakeStream(self.__message("end_turn", self.__text("Done."))),
        )

        self.assertTrue(self.__converse())
        self.assertEqual(self.client.beta.messages.stream.call_count, 2)

    def test_given_tool_inputs_that_never_parse_when_conversing_then_it_gives_up_after_a_few_tries(self):
        self.client.beta.messages.stream.side_effect = lambda **kwargs: FakeStream(None, error=ValueError("bad JSON"))

        self.assertFalse(self.__converse())
        self.assertEqual(self.client.beta.messages.stream.call_count, ClaudeRepository.MAX_UNPARSEABLE_TURNS + 1)

    def test_given_a_paused_turn_when_conversing_then_it_is_sent_back_to_continue_without_running_anything(self):
        self.__given_turns(
            FakeStream(self.__message("pause_turn", self.__text("Thinking."))),
            FakeStream(self.__message("end_turn", self.__text("Done."))),
        )

        self.assertTrue(self.__converse())

        self.listing.assert_not_called()
        self.assertEqual(self.client.beta.messages.stream.call_args_list[1].kwargs["messages"][-1]["role"], "assistant")

    def test_given_a_cancelled_run_when_conversing_then_claude_is_not_asked_again(self):
        self.cancellation.is_cancelled.side_effect = [False, True]
        self.__given_turns(FakeStream(self.__message("tool_use", self.__tool_use("toolu_1", {}))))

        self.assertFalse(self.__converse())
        self.client.beta.messages.stream.assert_called_once()

    def test_given_a_key_in_the_settings_when_conversing_then_it_is_the_one_used(self):
        self.__given_turns(FakeStream(self.__message("end_turn", self.__text("Done."))))

        self.__converse()

        self.anthropic_client.assert_called_once_with(api_key="sk-test")

    def test_given_no_key_in_the_settings_when_conversing_then_the_sdk_looks_for_its_own(self):
        self.settings_repository.fetch_one.return_value = "  "
        self.__given_turns(FakeStream(self.__message("end_turn", self.__text("Done."))))

        self.__converse()

        self.anthropic_client.assert_called_once_with()

    def test_given_no_credentials_anywhere_when_conversing_then_the_user_is_sent_to_the_settings(self):
        self.anthropic_client.side_effect = anthropic.CredentialsError("no credentials")

        self.assertFalse(self.__converse())
        self.event_manager.trigger.assert_called_with("status", "Add your Claude API key in Settings.")

    def test_given_a_key_claude_refuses_when_conversing_then_the_status_says_so(self):
        response = httpx2.Response(401, request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
        self.client.beta.messages.stream.side_effect = anthropic.AuthenticationError("invalid x-api-key", response=response, body=None)

        self.assertFalse(self.__converse())
        self.event_manager.trigger.assert_called_with("status", "Claude did not accept the API key set in Settings.")

    def __converse(self) -> bool:
        return self.repository.converse("system", "Help me optimize memory", [self.tool], self.texts.append)

    def __given_turns(self, *streams):
        self.client.beta.messages.stream.side_effect = list(streams)

    @staticmethod
    def __message(stop_reason: str, *content):
        return SimpleNamespace(stop_reason=stop_reason, content=list(content))

    @staticmethod
    def __text(text: str):
        return SimpleNamespace(type="text", text=text)

    @staticmethod
    def __tool_use(identifier: str, arguments):
        return SimpleNamespace(type="tool_use", id=identifier, name="list_idle_processes", input=arguments)
