from tkinter import StringVar, constants as tk_constants

from src.application.component.SMSInputWithLabel import SMSInputWithLabel
from src.application.component.SMSTextBox import SMSTextBox
from src.application.service.EventManager import EventManager
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.service.Typography import Typography
from src.application.service.WorkerConfirmation import WorkerConfirmation
from src.application.view.SMSView import SMSView
from src.domain.service.assist.AskClaude import AskClaude
from src.infrastructure.repository.SettingsRepository import SettingsRepository


class ClaudeView(SMSView):
    """The predefined requests, one under the other, the last finished by the folder it
    is about, and what Claude answers below them, see .claude/recipes/assistant.md.

    Each request starts a conversation of its own, so the answer to the previous one is
    cleared first. Every action Claude proposes is put to the user in a dialog.
    """

    TITLE = "Ask Claude"
    SORT_ROW = 2

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        settings_repository: SettingsRepository,
        ask_claude: AskClaude,
        event_manager: EventManager,
        task_runner: TaskRunner,
    ):
        self.settings_repository = settings_repository
        self.ask_claude = ask_claude
        self.answer = None

        super().__init__(container, theme_provider, event_manager, task_runner)

        self.create_view()

    def create_view(self):
        self.render_title(self.TITLE)

        toolbar = self.render_toolbar([
            (AskClaude.OPTIMIZE_MEMORY, lambda: self.__ask(AskClaude.OPTIMIZE_MEMORY, self.ask_claude.optimize_memory), "ghost"),
            (AskClaude.CLEAR_SPACE, lambda: self.__ask(AskClaude.CLEAR_SPACE, self.ask_claude.clear_space), "ghost"),
            (AskClaude.SORT_FOLDER, self.__ask_to_sort, "ghost"),
        ], direction="vertical")

        width = max(len(button["text"]) for button in self.action_buttons) + 2
        for button in self.action_buttons:
            button.config(width=width)

        toolbar.grid_configure(sticky="ew")
        toolbar.columnconfigure(1, weight=1)
        self.__create_folder_field(toolbar).grid(row=self.SORT_ROW, column=1, sticky="ew", padx=(12, 0))

        self.answer = SMSTextBox(container=self, theme=self.theme)
        self.answer.config(wrap="word", font=Typography.BODY)
        self.answer.grid(row=self.ROW_BODY, column=0, sticky="nsew")

        self.render_status()
        self.subscribe("assistant", self.__write)

    def __create_folder_field(self, toolbar) -> SMSInputWithLabel:
        folder = StringVar(self, value=self.settings_repository.fetch_one("assistant_sort_folder"))
        folder.trace_add(
            "write",
            lambda name, index, mode: self.settings_repository.save_one("assistant_sort_folder", folder.get()),
        )

        return SMSInputWithLabel(container=toolbar, theme=self.theme, text=None, setting_var=folder)

    def __ask_to_sort(self):
        self.__ask(
            f"{AskClaude.SORT_FOLDER} {self.settings_repository.fetch_one('assistant_sort_folder')}",
            self.ask_claude.sort_folder,
        )

    def __ask(self, prompt: str, request):
        """The previous answer stays on screen when another action is still running and
        this request is turned down."""
        if not self.task_runner.is_running():
            self.__clear()
            self.__write(f"› {prompt}\n\n")

        self.run_in_background(lambda: request(self.__confirm), lambda result: None)

    def __confirm(self, question: str, details: list[str]) -> bool:
        """Called from the worker the conversation runs in."""
        return WorkerConfirmation.ask(self, self.theme, self.TITLE, question, details)

    def __write(self, text: str):
        self.answer.config(state=tk_constants.NORMAL)
        self.answer.insert(tk_constants.END, text)
        self.answer.see(tk_constants.END)
        self.answer.config(state=tk_constants.DISABLED)

    def __clear(self):
        self.answer.config(state=tk_constants.NORMAL)
        self.answer.delete("1.0", tk_constants.END)
        self.answer.config(state=tk_constants.DISABLED)
