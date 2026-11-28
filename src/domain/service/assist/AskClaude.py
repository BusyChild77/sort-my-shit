from typing import Callable

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.AssistantRepositoryInterface import AssistantRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.assist.FolderSortTools import FolderSortTools
from src.domain.service.assist.MemoryTools import MemoryTools
from src.domain.service.assist.SpaceTools import SpaceTools
from src.domain.service.folder.CheckFolder import CheckFolder


class AskClaude:
    """The predefined requests the user can send Claude, each with the tools it may use,
    see .claude/recipes/assistant.md.

    Claude's text goes out on the "assistant" event as it arrives. confirm is handed to
    every tool that changes anything: it asks the user, and nothing runs on a no.
    """

    OPTIMIZE_MEMORY = "Help me optimize memory"
    CLEAR_SPACE = "Help me clear some space"
    SORT_FOLDER = "Help me sort my files in"

    SYSTEM = (
        "You are the assistant built into SortMyShit, a desktop app that tidies up a computer. The user clicked "
        "one of the app's predefined requests and cannot type a reply, so never ask them anything.\n\n"
        "Work in this order: call the listing tools to see the actual situation, decide what is worth doing, "
        "then propose it through the action tool. The app shows the user a confirmation dialog for every action; "
        "an action they decline is final for this conversation, so do not propose it again. Only act on items a "
        "listing returned.\n\n"
        "Be conservative. Leave out anything the user is likely to be using or to miss: an editor or a terminal, "
        "a browser, a document that may be the only copy of something. Prefer the largest gains: big duplicates "
        "and big old files, idle processes holding the most memory.\n\n"
        "When you are done, reply with a short summary of what was done and what is left, in a few sentences. "
        "Write plain text without Markdown: the app shows your text as it is."
    )

    SORT_SYSTEM = (
        "\n\nWhen sorting a folder: only the files directly inside it are moved, into folders inside it. Group "
        "them by what they are about — a project, a kind of document, an event, a year for photos — rather than by "
        "extension alone, and reuse the folders already there when they fit. Use short folder names in the language "
        "the file names are written in. Leave a file where it is when you cannot place it with confidence."
    )

    def __init__(
        self,
        event_manager: EventManagerInterface,
        settings_repository: SettingsRepositoryInterface,
        assistant_repository: AssistantRepositoryInterface,
        folder_check: CheckFolder,
        memory_tools: MemoryTools,
        space_tools: SpaceTools,
        folder_sort_tools: FolderSortTools,
    ):
        self.event_manager = event_manager
        self.settings_repository = settings_repository
        self.assistant_repository = assistant_repository
        self.folder_check = folder_check
        self.memory_tools = memory_tools
        self.space_tools = space_tools
        self.folder_sort_tools = folder_sort_tools

    def optimize_memory(self, confirm: Callable[[str, list[str]], bool]) -> None:
        self.__ask(self.SYSTEM, self.OPTIMIZE_MEMORY, self.memory_tools.build(confirm))

    def clear_space(self, confirm: Callable[[str, list[str]], bool]) -> None:
        self.__ask(self.SYSTEM, self.CLEAR_SPACE, self.space_tools.build(confirm))

    def sort_folder(self, confirm: Callable[[str, list[str]], bool]) -> None:
        """A folder that did not answer is not sent, see .claude/recipes/domain-layer.md:71."""
        folders, unreadable = self.folder_check.readable([self.settings_repository.fetch_one("assistant_sort_folder")])

        if not folders:
            self.event_manager.trigger("status", "Pick a folder to sort first." + self.folder_check.warning(unreadable))
            return

        self.__ask(
            self.SYSTEM + self.SORT_SYSTEM,
            f"{self.SORT_FOLDER} {folders[0]}",
            self.folder_sort_tools.build(folders[0], confirm),
        )

    def __ask(self, system: str, prompt: str, tools: list) -> None:
        self.event_manager.trigger("status", "Asking Claude")

        if self.assistant_repository.converse(system, prompt, tools, lambda text: self.event_manager.trigger("assistant", text)):
            self.event_manager.trigger("status", "Done")
