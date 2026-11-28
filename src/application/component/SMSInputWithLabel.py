from tkinter import Frame
from typing import Callable

from src.application.component.SMSButton import SMSButton
from src.application.component.SMSEntry import SMSEntry
from src.application.component.SMSFolderDialog import SMSFolderDialog
from src.application.component.SMSLabel import SMSLabel
from src.domain.entity.Theme import Theme


class SMSInputWithLabel(Frame):
    """A folder field with a browse button, labelled unless text is None: a field that
    finishes a sentence written beside it has its label already. on_change hears the
    folder whether it was typed or browsed to."""

    def __init__(
        self,
        container,
        theme: Theme,
        text: str | None,
        value: str,
        on_change: Callable[[str], None],
        width: int = 20,
    ):
        super().__init__(master=container, background=theme.background)
        self.columnconfigure(0, weight=1)
        self.theme = theme

        if text is not None:
            SMSLabel(
                container=self,
                bg=theme.background,
                fg=theme.text,
                text=text,
            ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        field = SMSEntry(
            container=self,
            theme=theme,
            value=value,
            width=width,
            on_change=on_change,
        )
        field.grid(row=1, column=0, sticky="ew")

        SMSButton(
            container=self,
            theme=theme,
            text="Browse",
            variant="ghost",
            width=8,
            command=lambda: self.__browse(field),
        ).grid(row=1, column=1, sticky="e", padx=(10, 0))

    def __browse(self, field: SMSEntry):
        """The browser opens on the folder already set, when it is one."""
        folder = SMSFolderDialog.ask(self, self.theme, field.get())

        if folder:
            field.set(folder)
