from json import dumps as json_dumps
from typing import Callable

from src.domain.entity.AssistantTool import AssistantTool
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.AssistantRepositoryInterface import AssistantRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class ClaudeRepository(AssistantRepositoryInterface):
    """Talks to Claude through the Messages API, streaming, and runs the conversation
    loop here on the user's computer: the tools act on this computer, see
    .claude/recipes/assistant.md.

    The key set in Settings is used when there is one; otherwise the SDK looks for its
    own -- ANTHROPIC_API_KEY, or a profile left by `ant auth login`. The SDK is imported
    on the first request rather than with the app: it takes most of a second to load,
    which every start would pay for, used or not.

    A turn is checked before its tools run: a refusal, or an answer cut off by
    MAX_TOKENS, can leave a tool call half written. Tool inputs stream as they are
    generated, and are validated by the tool itself, which raises ValueError rather
    than run on anything it did not expect. An input the SDK could not parse at all
    raises from the stream instead, and the turn is asked again, a bounded number of
    times.
    """

    MODEL = "claude-opus-5-5"
    MAX_TOKENS = 64000
    EFFORT = "medium"
    MAX_TURNS = 25
    MAX_UNPARSEABLE_TURNS = 2
    BETAS = ["server-side-fallback-2026-07-01"]

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.cancellation = cancellation

    def converse(self, system: str, prompt: str, tools: list[AssistantTool], on_text: Callable[[str], None]) -> bool:
        import anthropic

        try:
            return self.__converse(self.__client(anthropic), system, prompt, tools, on_text)
        except anthropic.CredentialsError:
            return self.__stopped("Add your Claude API key in Settings.")
        except anthropic.AuthenticationError:
            return self.__stopped("Claude did not accept the API key set in Settings.")
        except anthropic.PermissionDeniedError:
            return self.__stopped("This API key is not allowed to use Claude.")
        except anthropic.RateLimitError:
            return self.__stopped("Claude is busy, or the account reached its limit. Try again later.")
        except anthropic.APIConnectionError:
            return self.__stopped("Claude could not be reached. Check the internet connection.")
        except anthropic.APIStatusError as failure:
            return self.__stopped(f"Claude answered with an error ({failure.status_code}).")

    def __client(self, anthropic):
        api_key = str(self.settings_repository.fetch_one("claude_api_key") or "").strip()

        return anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def __converse(self, client, system: str, prompt: str, tools: list[AssistantTool], on_text: Callable) -> bool:
        messages: list[dict] = [{"role": "user", "content": prompt}]
        definitions = [self.__definition(tool) for tool in tools]
        tools_by_name = {tool.name: tool for tool in tools}
        unparseable_turns = 0

        for _ in range(self.MAX_TURNS):
            if self.cancellation.is_cancelled():
                return self.__stopped("Cancelled")

            try:
                response = self.__turn(client, system, messages, definitions, on_text)
            except ValueError:
                unparseable_turns += 1
                if unparseable_turns > self.MAX_UNPARSEABLE_TURNS:
                    return self.__stopped("Claude's answer could not be read.")
                continue

            unparseable_turns = 0
            outcome = self.__outcome(response)

            if outcome is not None:
                return outcome

            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "pause_turn":
                tool_uses = [block for block in response.content if block.type == "tool_use"]
                messages.append({"role": "user", "content": [self.__run(tools_by_name, block) for block in tool_uses]})

        return self.__stopped(f"Stopped after {self.MAX_TURNS} steps.")

    def __turn(self, client, system: str, messages: list, definitions: list, on_text: Callable):
        """Claude's text goes to on_text as it arrives, with a blank line closing a turn
        that wrote any, so two turns do not run into each other."""
        wrote = False

        with client.beta.messages.stream(
            model=self.MODEL,
            max_tokens=self.MAX_TOKENS,
            system=system,
            messages=messages,
            tools=definitions,
            output_config={"effort": self.EFFORT},
            cache_control={"type": "ephemeral"},
            betas=self.BETAS,
            fallbacks="default",
        ) as stream:
            for event in stream:
                if event.type == "text":
                    on_text(event.text)
                    wrote = True

            response = stream.get_final_message()

        if wrote:
            on_text("\n\n")

        return response

    def __outcome(self, response) -> bool | None:
        """How the conversation ends after this turn, or None when it goes on."""
        if response.stop_reason == "pause_turn":
            return None

        if response.stop_reason == "refusal":
            return self.__stopped("Claude declined this request.")

        if not any(block.type == "tool_use" for block in response.content):
            return True

        if response.stop_reason == "max_tokens":
            return self.__stopped("Claude's answer was cut off, nothing was run.")

        return None

    def __run(self, tools_by_name: dict, block) -> dict:
        tool = tools_by_name.get(block.name)
        self.event_manager.trigger("status", f"Claude is running {block.name}")

        try:
            if tool is None:
                raise ValueError(f"There is no tool named {block.name}")

            if not isinstance(block.input, dict):
                raise ValueError("The arguments must be a JSON object")

            content = tool.run(block.input)
        except ValueError as failure:
            return {
                "type": "tool_result",
                "tool_use_id": block.id,
                "is_error": True,
                "content": json_dumps({"INVALID_INPUT": str(failure)}),
            }

        return {"type": "tool_result", "tool_use_id": block.id, "content": content}

    @staticmethod
    def __definition(tool: AssistantTool) -> dict:
        return {
            "name": tool.name,
            "description": tool.description,
            "input_schema": tool.input_schema,
            "eager_input_streaming": True,
        }

    def __stopped(self, reason: str) -> bool:
        self.event_manager.trigger("status", reason)
        return False
