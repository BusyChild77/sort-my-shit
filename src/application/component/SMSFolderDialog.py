from os import path as os_path, scandir as os_scandir
from tkinter import Frame, StringVar

from src.application.component.SMSButton import SMSButton
from src.application.component.SMSDialog import SMSDialog
from src.application.component.SMSEntry import SMSEntry
from src.application.component.SMSLabel import SMSLabel
from src.application.component.SMSScrollableFrame import SMSScrollableFrame
from src.application.service.Typography import Typography
from src.domain.entity.Theme import Theme


class SMSFolderDialog(SMSDialog):
    """Picks a folder, in the theme: the folder shown, its sub folders to step into, a
    button to step back out, and Select to take the folder shown. A path can be typed
    in the field and opened with Return -- a share the list cannot reach is still a
    folder the user can name. Hidden folders are left out, as file browsers do.

    It lists one folder at a time, only when it is opened, the way the platform's own
    chooser does.
    """

    MINIMUM_WIDTH = 540
    MINIMUM_HEIGHT = 460

    def __init__(self, parent, theme: Theme, title: str, initial: str):
        super().__init__(parent, theme, title, cancel_value=None)
        self.resizable(True, True)
        self.minsize(self.MINIMUM_WIDTH, self.MINIMUM_HEIGHT)
        self.body.rowconfigure(1, weight=1)

        self.folder = StringVar(self)

        entry = SMSEntry(container=self.body, theme=theme, string_var=self.folder, width=40)
        entry.entry.bind("<Return>", lambda event: self.__open_typed())
        entry.grid(row=0, column=0, sticky="ew")

        SMSButton(
            container=self.body,
            theme=theme,
            text="Up",
            command=self.__open_parent,
            variant="ghost",
            width=6,
        ).grid(row=0, column=1, sticky="e", padx=(10, 0))

        self.listing = SMSScrollableFrame(self.body, theme)
        self.listing.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(14, 0))

        self.set_buttons([
            ("Cancel", self.cancel, "ghost"),
            ("Select", self.__select, "primary"),
        ])

        self.__open(self.__start(initial))

    @classmethod
    def ask(cls, parent, theme: Theme, initial: str = "", title: str = "Select a folder") -> str | None:
        """The folder picked, or None when the dialog was closed without picking one."""
        return cls(parent, theme, title, initial).show()

    def __open_typed(self):
        """Return in the field opens what was typed, and goes no further: it would
        otherwise also press Select."""
        self.__open(self.folder.get())
        return "break"

    def __open_parent(self):
        self.__open(os_path.dirname(self.folder.get()))

    def __select(self):
        if os_path.isdir(self.folder.get()):
            self.close(self.folder.get())

    def __open(self, folder: str):
        folder = os_path.abspath(os_path.expanduser(folder.strip() or "~"))

        try:
            with os_scandir(folder) as entries:
                names = sorted(
                    (entry.name for entry in entries if not entry.name.startswith(".") and entry.is_dir()),
                    key=str.lower,
                )
        except OSError as failure:
            self.__show_message(f"Cannot open {folder}: {failure.strerror or failure}")
            return

        self.folder.set(folder)
        self.listing.reload()

        if not names:
            self.__show_message("No folder inside")
            return

        for row, name in enumerate(names):
            self.__create_row(name).grid(row=row, column=0, sticky="ew")

    def __create_row(self, name: str) -> Frame:
        row = Frame(self.listing.get_interior(), background=self.theme.background, padx=10, pady=7, cursor="hand2")
        row.columnconfigure(0, weight=1)

        label = SMSLabel(container=row, text=name, bg=self.theme.background, fg=self.theme.text)
        label.grid(row=0, column=0, sticky="w")

        chevron = SMSLabel(container=row, text="›", bg=self.theme.background, fg=self.theme.muted)
        chevron.grid(row=0, column=1, sticky="e")

        for widget in (row, label, chevron):
            widget.bind("<Button-1>", lambda event: self.__open(os_path.join(self.folder.get(), name)))
            widget.bind("<Enter>", lambda event: self.__paint(row, self.theme.surface))
            widget.bind("<Leave>", lambda event: self.__paint(row, self.theme.background))

        return row

    def __show_message(self, text: str):
        self.listing.reload()
        SMSLabel(
            container=self.listing.get_interior(),
            text=text,
            bg=self.theme.background,
            fg=self.theme.muted,
            font=Typography.SMALL,
            wraplength=self.MINIMUM_WIDTH - 2 * self.PADDING,
        ).grid(row=0, column=0, sticky="w", padx=10, pady=7)

    @staticmethod
    def __paint(row: Frame, background: str):
        for widget in [row] + list(row.children.values()):
            widget.config(background=background)

    @staticmethod
    def __start(initial: str) -> str:
        """The folder given when it is one, the home folder otherwise: a placeholder
        path or a share that has gone are no place to start from."""
        initial = os_path.expanduser(initial or "")
        return initial if initial and os_path.isdir(initial) else os_path.expanduser("~")
