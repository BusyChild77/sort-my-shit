from tkinter import Frame
from typing import Callable

from src.application.component.SMSCheckBox import SMSCheckBox
from src.application.component.SMSLabel import SMSLabel
from src.domain.entity.Theme import Theme


class SMSCheckButton(Frame):
    """A labelled option: the theme's box, and its text beside it. Clicking the text
    ticks the box, as a native one would, and on_toggle hears the new state."""

    def __init__(
        self,
        container,
        theme: Theme,
        text: str,
        checked: bool,
        on_toggle: Callable[[bool], None],
        padx: int = 0,
        pady: int = 6,
    ):
        super().__init__(master=container, background=theme.background, padx=padx, pady=pady, cursor="hand2")

        self.box = SMSCheckBox(self, theme, checked=checked, on_toggle=on_toggle)
        self.box.grid(row=0, column=0, sticky="w")

        label = SMSLabel(container=self, text=text, bg=theme.background, fg=theme.text)
        label.grid(row=0, column=1, sticky="w", padx=(10, 0))

        for widget in (self, label):
            widget.bind("<Button-1>", lambda event: self.box.toggle())
            widget.bind("<Enter>", lambda event: self.box.set_hovered(True))
            widget.bind("<Leave>", lambda event: self.box.set_hovered(False))
