from tkinter import BooleanVar, Frame

from src.application.component.SMSCheckBox import SMSCheckBox
from src.application.component.SMSLabel import SMSLabel
from src.domain.entity.Theme import Theme


class SMSCheckButton(Frame):
    """A labelled option: the theme's box, and its text beside it. Clicking the text
    ticks the box, as a native one would. variable holds the value, and command is
    called once it changed."""

    def __init__(
        self,
        container,
        theme: Theme,
        text: str,
        variable: BooleanVar,
        command,
        padx: int = 0,
        pady: int = 6,
    ):
        super().__init__(master=container, background=theme.background, padx=padx, pady=pady, cursor="hand2")
        self.variable = variable
        self.command = command

        self.box = SMSCheckBox(self, theme, checked=variable.get(), on_toggle=self.__toggled)
        self.box.grid(row=0, column=0, sticky="w")

        label = SMSLabel(container=self, text=text, bg=theme.background, fg=theme.text)
        label.grid(row=0, column=1, sticky="w", padx=(10, 0))

        for widget in (self, label):
            widget.bind("<Button-1>", lambda event: self.box.toggle())
            widget.bind("<Enter>", lambda event: self.box.set_hovered(True))
            widget.bind("<Leave>", lambda event: self.box.set_hovered(False))

    def __toggled(self, checked: bool):
        self.variable.set(checked)
        self.command()
