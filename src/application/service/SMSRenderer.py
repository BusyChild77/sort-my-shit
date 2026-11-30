from time import monotonic
from tkinter import Tk, Frame, Menu, font as tk_font

from src.application.component.SMSScrollableFrame import SMSScrollableFrame
from src.application.component.SMSSidebar import SMSSidebar
from src.application.service.FontProvider import FontProvider
from src.application.service.IconProvider import IconProvider
from src.application.service.IdleWatch import IdleWatch
from src.application.service.MainThread import MainThread
from src.application.service.RatingPrompt import RatingPrompt
from src.application.service.Shortcut import Shortcut
from src.application.service.TaglineProvider import TaglineProvider
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.service.UpdatePrompt import UpdatePrompt
from src.application.service.Typography import Typography
from src.application.view.SMSView import SMSView
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.manager.ViewManager import ViewManager


class SMSRenderer:
    """Owns the window chrome: side bar, menu, shortcuts, and the visible view.

    Below WINDOW_MINIMUM_WIDTH the toolbars and the two folder columns start fighting for
    room; the side bar takes its width out of the window, so it is counted in it.
    NAVIGATION and ACTION_ENTRIES are described in .claude/recipes/application-layer.md:282.

    Closing while an action runs cancels it and waits, CLOSE_GRACE_SECONDS at most, for it
    to stop on the file in hand: a sort cut off in the middle of a copy leaves half a file
    behind. Closing a second time does not wait.
    """

    WINDOW_SIZE = "1600x900"

    WINDOW_MINIMUM_WIDTH = 1180
    WINDOW_MINIMUM_HEIGHT = 700

    ACTION_ENTRIES = 11

    CLOSE_GRACE_SECONDS = 10
    CLOSE_POLL_MS = 100
    CLOSING = "Closing once the action in hand stops..."

    NAVIGATION = [
        ("sort_files", "Sort files", "S"),
        ("remove_duplicates", "Remove duplicates", "D"),
        ("remove_empty_files", "Remove empty files", "I"),
        ("remove_empty_folders", "Remove empty folders", "F"),
        ("old_files", "Remove old files", "O"),
        ("unused_software", "Remove unused software", "U"),
        ("stale_dependencies", "Remove stale dependencies", "T"),
        ("software_updates", "Update software", "G"),
        ("memory", "Free memory", "M"),
        ("claude", "Ask Claude", "L"),
        ("console", "Console", "C"),
        ("settings", "Settings", "P"),
        ("appearance", "Appearance", "A"),
    ]

    def __init__(
        self,
        theme_provider: ThemeProvider,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
        task_runner: TaskRunner,
        icon_provider: IconProvider,
        font_provider: FontProvider,
        tagline_provider: TaglineProvider,
        update_prompt: UpdatePrompt,
        rating_prompt: RatingPrompt,
        idle_watch: IdleWatch,
    ):
        self.theme_provider = theme_provider
        self.event_manager = event_manager
        self.main_thread = main_thread
        self.task_runner = task_runner
        self.icon_provider = icon_provider
        self.font_provider = font_provider
        self.tagline_provider = tagline_provider
        self.update_prompt = update_prompt
        self.rating_prompt = rating_prompt
        self.idle_watch = idle_watch
        self.current_view_name = "sort_files"
        self.closing = False

    def render(self, root: Tk, view_manager: ViewManager):
        """The font is registered before the families are read, see
        .claude/recipes/fonts.md:12, and the icon is applied to the dialogs as well, see
        .claude/recipes/application-layer.md:219. The update check comes last, so its
        prompt has a window to sit over rather than appearing on its own while the
        interface is still being built, and the request for a rating after it. The main
        thread is attached first: every view hands its events back through it. The
        processes are watched from then on, see IdleWatch."""
        self.root = root
        self.view_manager = view_manager

        self.main_thread.attach(root)
        self.font_provider.register()

        Typography.resolve_families(tk_font.families(root))
        tk_font.nametofont("TkDefaultFont").configure(family=Typography.FAMILY, size=11)
        tk_font.nametofont("TkMenuFont").configure(family=Typography.FAMILY, size=11)

        root.iconphoto(True, self.icon_provider.get())
        root.geometry(self.WINDOW_SIZE)
        root.minsize(self.WINDOW_MINIMUM_WIDTH, self.WINDOW_MINIMUM_HEIGHT)
        root.rowconfigure(0, weight=1)
        root.columnconfigure(0, weight=1)

        root.protocol("WM_DELETE_WINDOW", self.close)
        self.__bind_shortcuts()
        self.__bind_scroll_wheel()
        self.event_manager.subscribe(ThemeProvider.THEME_CHANGED, self.reload)

        self.__render_chrome()

        self.update_prompt.check_on_startup(root)
        self.rating_prompt.check_on_startup(root)
        self.idle_watch.start()

    def reload(self):
        """Rebuild every widget against the current theme, once the click that
        asked for it has been handled."""
        self.root.after_idle(self.__rebuild)

    def __rebuild(self):
        self.view_manager.unmount()
        self.chrome.destroy()
        self.__render_chrome()

    def close(self):
        self.idle_watch.stop()

        if self.closing or not self.task_runner.is_running():
            self.root.destroy()
            return

        self.closing = True
        self.task_runner.cancel()
        self.event_manager.trigger("status", self.CLOSING)
        self.__close_once_stopped(monotonic() + self.CLOSE_GRACE_SECONDS)

    def __close_once_stopped(self, deadline: float):
        if self.task_runner.is_running() and monotonic() < deadline:
            self.root.after(self.CLOSE_POLL_MS, lambda: self.__close_once_stopped(deadline))
            return

        self.root.destroy()

    def change_view(self, name: str):
        self.current_view_name = name
        self.__hide_current_view()
        self.__set_view(self.view_manager.get(name))
        self.view.refresh()
        self.sidebar.set_active(name)

    def __render_chrome(self):
        theme = self.theme_provider.get()

        self.root.configure(bg=theme.background)
        self.root.config(menu=self.__create_menu(theme))

        self.chrome = Frame(self.root, background=theme.background)
        self.chrome.grid(row=0, column=0, sticky="nsew")
        self.chrome.rowconfigure(0, weight=1)
        self.chrome.columnconfigure(1, weight=1)

        self.sidebar = SMSSidebar(
            container=self.chrome,
            theme=theme,
            entries=self.NAVIGATION,
            logo=self.icon_provider.logo(),
            tagline=self.tagline_provider.get(),
            on_select=self.change_view,
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")

        self.content = Frame(self.chrome, background=theme.background)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)

        self.view = None
        self.view_manager.mount(self.content)
        self.change_view(self.current_view_name)

    def __create_menu(self, theme) -> Menu:
        menu = Menu(self.root, background=theme.surface, foreground=theme.text, borderwidth=0)

        file_menu = Menu(menu, tearoff=0, background=theme.surface, foreground=theme.text)
        self.__add_navigation(file_menu, self.NAVIGATION[self.ACTION_ENTRIES:])
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)

        actions_menu = Menu(menu, tearoff=0, background=theme.surface, foreground=theme.text)
        self.__add_navigation(actions_menu, self.NAVIGATION[:self.ACTION_ENTRIES])

        menu.add_cascade(label="File", menu=file_menu)
        menu.add_cascade(label="Actions", menu=actions_menu)

        return menu

    def __add_navigation(self, menu: Menu, entries: list):
        """The shortcut is written as an accelerator rather than into the label: the
        binding is Tk's to draw, and the menu stays readable when it changes."""
        for view_name, label, shortcut in entries:
            menu.add_command(
                label=label,
                accelerator=Shortcut.label(shortcut),
                command=lambda view_name=view_name: self.change_view(view_name),
            )

    def __bind_shortcuts(self):
        """Bound on the window, so a screen is one keystroke away wherever the focus is
        -- which is why they are held with Alt: a bare letter reaching the window from
        the folder field changed the screen while a path was being typed."""
        for view_name, label, shortcut in self.NAVIGATION:
            self.root.bind(
                Shortcut.sequence(shortcut),
                lambda event, view_name=view_name: self.change_view(view_name),
            )

    def __bind_scroll_wheel(self):
        """Bound once for the whole application, dialogs included, and handed to the
        scrolling area under the pointer, see .claude/recipes/application-layer.md:119."""
        for sequence in SMSScrollableFrame.WHEEL_SEQUENCES:
            self.root.bind_all(sequence, lambda event: SMSScrollableFrame.scroll_under_pointer(self.root, event))

    def __set_view(self, view: SMSView):
        self.view = view
        self.view.grid(row=0, column=0, sticky="nswe")

    def __hide_current_view(self):
        if self.view is not None:
            self.view.grid_forget()
