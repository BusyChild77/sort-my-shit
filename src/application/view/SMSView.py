from abc import ABC, abstractmethod
from tkinter import Frame, StringVar
from typing import Callable

from src.application.component.SMSButton import SMSButton
from src.application.component.SMSButtonContainer import SMSButtonContainer
from src.application.component.SMSFolderList import SMSFolderList
from src.application.component.SMSInputWithLabel import SMSInputWithLabel
from src.application.component.SMSLabel import SMSLabel
from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.component.SMSPager import SMSPager
from src.application.component.SMSScrollableFrame import SMSScrollableFrame
from src.application.component.SMSSelectableCard import SMSSelectableCard
from src.application.component.SMSSeparator import SMSSeparator
from src.application.service.EventBridge import EventBridge
from src.application.service.MainThread import MainThread
from src.application.service.Pagination import Pagination
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.service.Typography import Typography
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface


class SMSView(ABC, Frame):
    """Shared skeleton of every screen: a title, the folders it works on, a toolbar, a
    notice, a body, and the status line at the very bottom.

    Subclasses call the render_* helpers they need from create_view().
    """

    ROW_TITLE = 0
    ROW_TITLE_RULE = 1
    ROW_FOLDERS = 2
    ROW_FOLDERS_RULE = 3
    ROW_TOOLBAR = 4
    ROW_NOTICE = 5
    ROW_BODY = 6
    ROW_PAGER = 7
    ROW_STATUS = 8

    STATUS_MAX_LENGTH = 150
    PADDING = 32
    SECTION_GUTTER = 40

    CANCEL_LABEL = "Cancel"

    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner = None,
    ):
        """task_runner is passed by the screens whose buttons start a long action, and
        left out by the ones that only draw — Settings, Appearance, Console. The event
        bridge is built once the Frame exists: it is the widget whose listeners it holds
        events for."""
        self.theme = theme_provider.get()
        self.event_manager = event_manager
        self.task_runner = task_runner
        self.subscriptions = []
        self.current_state = None
        self.body = None
        self.body_empty_message = None
        self.pager = None
        self.pagination = None
        self.results = []
        self.create_card = None
        self.selection = set()
        self.folders = None
        self.folder_settings = {}
        self.folder_settings_repository = None
        self.sections = []
        self.sections_body = None
        self.section_columns = 0
        self.action_buttons = []
        self.cancel_button = None

        super().__init__(
            container,
            padx=self.PADDING,
            pady=26,
            background=self.theme.background,
        )
        self.columnconfigure(0, weight=1)
        self.rowconfigure(self.ROW_BODY, weight=1)

        self.event_bridge = EventBridge(self, main_thread)

    @abstractmethod
    def create_view(self):
        pass

    def render_title(self, text: str):
        SMSLabel(
            container=self,
            text=Typography.in_title_case(text),
            bg=self.theme.background,
            fg=self.theme.text,
            font=Typography.TITLE,
        ).grid(row=self.ROW_TITLE, column=0, sticky="w")

    def render_folders(self, settings_repository: SettingsRepositoryInterface, settings: dict):
        """The folders this screen works on, edited here rather than in the settings.

        settings maps a setting name to its label. A setting holding a list of folders
        is rendered as an editable list, a single folder as a field with a browse button.
        The two rules around it are drawn here, see
        .claude/recipes/application-layer.md:74.
        """
        self.folder_settings_repository = settings_repository
        self.folder_settings = settings

        SMSSeparator(self, self.theme).grid(row=self.ROW_TITLE_RULE, column=0, sticky="ew", pady=(18, 0))

        self.folders = Frame(self, background=self.theme.background)
        self.folders.grid(row=self.ROW_FOLDERS, column=0, sticky="ew", pady=(18, 0))

        SMSSeparator(self, self.theme).grid(row=self.ROW_FOLDERS_RULE, column=0, sticky="ew", pady=(20, 0))

        self.__render_folder_settings()

    def refresh(self):
        """Re-read what another screen may have changed since this one was built."""
        if self.folders is None:
            return

        for child in list(self.folders.children.values()):
            child.destroy()

        self.__render_folder_settings()

    def render_toolbar(self, buttons: list, direction: str = "horizontal") -> SMSButtonContainer:
        """buttons: a list of (label, command, variant) tuples, laid in a row or, with
        direction "vertical", one under the other.

        A screen holding a task runner gets a Cancel button after them, enabled only
        while one of its actions is running.
        """
        toolbar = SMSButtonContainer(container=self, theme=self.theme, direction=direction)

        self.action_buttons = [
            SMSButton(
                container=toolbar,
                theme=self.theme,
                text=label,
                command=command,
                variant=variant,
                width=len(label) + 2,
            )
            for label, command, variant in buttons
        ]

        if self.task_runner is not None:
            self.cancel_button = SMSButton(
                container=toolbar,
                theme=self.theme,
                text=self.CANCEL_LABEL,
                command=self.__cancel,
                variant="ghost",
                width=len(self.CANCEL_LABEL) + 2,
            )
            self.cancel_button.config(state="disabled")

        toolbar.set_buttons(self.action_buttons + ([] if self.cancel_button is None else [self.cancel_button]))
        toolbar.grid(row=self.ROW_TOOLBAR, column=0, sticky="w", pady=(20, 14))

        return toolbar

    def run_in_background(self, work: Callable, done: Callable):
        """Run a scan or a removal in a worker, and call done with what it returned once
        it is back on the Tk thread. The toolbar is disabled meanwhile, and Cancel is
        not: the folders may be on a share that answers slowly or not at all, and the
        window has to stay usable for as long as that takes."""
        if not self.task_runner.run(work, lambda result: self.__ran(done, result), self.__failed):
            SMSMessageDialog.inform(
                self,
                self.theme,
                "Already running",
                "Another action is still running. Cancel it, or wait for it to finish.",
            )
            return

        self.__set_busy(True)

    def render_sections(self, create_sections: list) -> Frame:
        """Lay out setting sections side by side, falling back to a single column when
        the window is too narrow to hold two without cutting their labels.

        create_sections is a list of callables taking the container and returning a section.

        They are laid inside a scrolling area: a single column of sections is taller than
        the window at its minimum height, and without one the last of them is simply cut
        off with no way of reaching it.

        The re-flow is bound on the scrolled area and not on the view, see
        .claude/recipes/application-layer.md:153, with add="+" so the frame keeps the
        handler holding its own scroll region.
        """
        scroller = SMSScrollableFrame(self, self.theme)
        scroller.grid(row=self.ROW_BODY, column=0, sticky="nsew", pady=(22, 0))

        body = scroller.get_interior()

        self.sections = [create_section(body) for create_section in create_sections]
        self.sections_body = body
        self.section_columns = 0

        body.bind("<Configure>", lambda event: self.__reflow_sections(), add="+")
        self.__reflow_sections()

        return body

    def render_notice(self, text: str):
        """A line under the toolbar that has to be read before acting, in the accent
        color. It wraps rather than widening the screen."""
        notice = SMSLabel(
            container=self,
            text=text,
            bg=self.theme.background,
            fg=self.theme.accent,
            font=Typography.SMALL,
        )
        notice.grid(row=self.ROW_NOTICE, column=0, sticky="ew", pady=(0, 12))
        notice.bind("<Configure>", lambda event: notice.config(wraplength=event.width))

    def render_status(self):
        """The last row of the screen, under the results and their pager."""
        self.current_state = SMSLabel(
            container=self,
            text="Idle",
            bg=self.theme.background,
            fg=self.theme.muted,
            font=Typography.SMALL,
        )
        self.current_state.grid(row=self.ROW_STATUS, column=0, sticky="ew", pady=(14, 0))

        self.subscribe("status", self.__change_current_state)

    def render_body(self, empty_message: str) -> SMSScrollableFrame:
        """The result list, filling the room left below the toolbar, with the pager
        under it. Until an action fills it, it shows empty_message rather than a blank
        area."""
        self.body_empty_message = empty_message

        self.body = SMSScrollableFrame(self, self.theme)
        self.body.grid(row=self.ROW_BODY, column=0, sticky="nsew")

        self.pager = SMSPager(self, self.theme, on_change=self.__show_page)
        self.pager.grid(row=self.ROW_PAGER, column=0, sticky="ew", pady=(12, 0))

        self.render_results([], None)

        return self.body

    def render_results(self, items: list, create_card):
        """Show items as cards, one page of them at a time, or the empty message when
        there is nothing to show. create_card takes an item and returns the card.

        The whole list is kept, but only the page on screen is built: an analysis over a
        big folder comes back with tens of thousands of results, and a card for every
        one of them is minutes of widget building with the window frozen for all of it.
        The pager below the body is what walks the rest -- see Pagination.
        """
        self.results = items
        self.create_card = create_card
        self.selection = set()
        self.pagination = Pagination(len(items))

        self.__show_page()

    def render_selectable_results(self, items: list, describe: Callable):
        """render_results with a box to tick on each card. describe takes an item and
        returns its text and its badge. What is ticked is kept across pages, see
        selected()."""
        self.render_results(items, lambda item: self.__create_selectable_card(item, describe))

    def selected(self) -> list:
        return [item for item in self.results if id(item) in self.selection]

    def select_all(self):
        """Ticks every result, or unticks them all when they already are."""
        everything = {id(item) for item in self.results}
        self.selection = set() if self.selection == everything else everything
        self.__show_page()

    def subscribe(self, event_name: str, listener):
        """Subscribe for as long as the view lives, listeners are dropped on destroy.

        What is registered is the bridge's listener, not the one given: an action runs
        in a worker, and a listener drawing into a widget from there would be touching
        Tk off its own thread.
        """
        bridged = self.event_bridge.listener_for(event_name, listener)

        self.event_manager.subscribe(event_name, bridged)
        self.subscriptions.append((event_name, bridged))

    def destroy(self):
        for event_name, listener in self.subscriptions:
            self.event_manager.unsubscribe(event_name, listener)
        self.subscriptions.clear()

        super().destroy()

    def __show_page(self):
        """Rebuild the body from the page the pagination is on. Called again on every
        move, so it starts by emptying what the previous page left."""
        self.body.reload()

        if not self.results:
            self.pager.grid_remove()
            SMSLabel(
                container=self.body.get_interior(),
                text=self.body_empty_message,
                bg=self.theme.background,
                fg=self.theme.muted,
                font=Typography.SMALL,
            ).grid(row=0, column=0, sticky="w", pady=14)
            return

        for row, item in enumerate(self.pagination.page_of(self.results)):
            self.create_card(item).grid(row=row, column=0, sticky="ew", pady=3)

        self.pager.show(self.pagination)
        self.pager.grid()

    def __create_selectable_card(self, item, describe: Callable) -> SMSSelectableCard:
        text, badge = describe(item)

        return SMSSelectableCard(
            self.body.get_interior(),
            theme=self.theme,
            text=text,
            badge=badge,
            selected=id(item) in self.selection,
            on_toggle=lambda checked: self.__toggle(id(item), checked),
        )

    def __toggle(self, key: int, checked: bool):
        if checked:
            self.selection.add(key)
        else:
            self.selection.discard(key)

    def __cancel(self):
        self.task_runner.cancel()
        self.event_manager.trigger("status", "Cancelling, finishing the file in hand...")
        self.cancel_button.config(state="disabled")

    def __ran(self, done: Callable, result):
        self.__set_busy(False)

        if self.winfo_exists():
            done(result)

    def __failed(self, failure: Exception):
        self.__set_busy(False)
        self.event_manager.trigger("output", f"The action stopped: {failure}")
        SMSMessageDialog.inform(
            self, self.theme, "Action failed", f"The action could not be completed.\n\n{failure}", SMSMessageDialog.ERROR
        )

    def __set_busy(self, busy: bool):
        if not self.winfo_exists():
            return

        for button in self.action_buttons:
            button.config(state="disabled" if busy else "normal")

        self.cancel_button.config(state="normal" if busy else "disabled")

    def __reflow_sections(self):
        columns = self.__section_columns_that_fit()

        if columns == self.section_columns:
            return

        self.section_columns = columns
        self.sections_body.columnconfigure(1, weight=1 if columns > 1 else 0)

        for index, section in enumerate(self.sections):
            row, column = divmod(index, columns)
            section.grid(
                row=row,
                column=column,
                sticky="new",
                padx=(0, self.SECTION_GUTTER) if columns > 1 and column == 0 else 0,
                pady=(0 if row == 0 else self.SECTION_GUTTER, 0),
            )

    def __section_columns_that_fit(self) -> int:
        widest_section = max(section.winfo_reqwidth() for section in self.sections)
        available = self.sections_body.winfo_width()

        return 2 if available >= 2 * widest_section + self.SECTION_GUTTER else 1

    def __render_folder_settings(self):
        for column, (setting_name, label) in enumerate(self.folder_settings.items()):
            self.folders.columnconfigure(column, weight=1, uniform="folder")
            self.__create_folder_setting(setting_name, label).grid(
                row=0, column=column, sticky="new", padx=(0, 40 if column < len(self.folder_settings) - 1 else 0)
            )

    def __create_folder_setting(self, setting_name: str, label: str) -> Frame:
        value = self.folder_settings_repository.fetch_one(setting_name)

        if isinstance(value, list):
            return SMSFolderList(
                container=self.folders,
                theme=self.theme,
                text=label,
                folders=value,
                on_change=lambda folders: self.folder_settings_repository.save_one(setting_name, folders),
            )

        setting_var = StringVar(value=value)
        setting_var.trace_add(
            "write",
            lambda name, index, mode: self.folder_settings_repository.save_one(setting_name, setting_var.get()),
        )

        return SMSInputWithLabel(
            container=self.folders,
            theme=self.theme,
            text=label,
            setting_var=setting_var,
        )

    def __change_current_state(self, text: str):
        if len(text) > self.STATUS_MAX_LENGTH:
            text = text[:self.STATUS_MAX_LENGTH - 3] + "..."

        self.current_state.set_text(text)
