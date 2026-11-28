from tkinter import Frame
from typing import Callable

from src.application.component.SMSCheckBox import SMSCheckBox
from src.application.component.SMSLabel import SMSLabel
from src.application.service.Typography import Typography
from src.domain.entity.Theme import Theme


class SMSSelectableCard(Frame):
    """One row of a result list the user picks from: the theme's box, the text and a
    short badge. A click anywhere on the row ticks it, the row lights up under the
    pointer, and a ticked row is outlined in the accent color, so what is picked reads
    at a glance down a page of them."""

    def __init__(
        self,
        master,
        theme: Theme,
        text: str,
        badge: str,
        selected: bool,
        on_toggle: Callable[[bool], None],
    ):
        super().__init__(
            master,
            background=theme.elevated,
            highlightthickness=1,
            height=48,
            padx=12,
            cursor="hand2",
        )
        self.grid_propagate(0)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.theme = theme
        self.on_toggle = on_toggle

        self.box = SMSCheckBox(self, theme, checked=selected, on_toggle=self.__toggled, background=theme.elevated)
        self.box.grid(row=0, column=0, padx=(0, 12))

        self.labels = [
            SMSLabel(container=self, text=text, bg=theme.elevated, fg=theme.text, font=Typography.SMALL),
            SMSLabel(
                container=self,
                text=badge.upper(),
                bg=theme.elevated,
                fg=theme.accent,
                font=Typography.SMALL,
                anchor="e",
                padx=14,
            ),
        ]
        self.labels[0].grid(row=0, column=1, sticky="w")
        self.labels[1].grid(row=0, column=2, sticky="e")

        for widget in [self] + self.labels:
            widget.bind("<Button-1>", lambda event: self.box.toggle())

        for widget in [self, self.box] + self.labels:
            widget.bind("<Enter>", lambda event: self.__hover(True), add="+")
            widget.bind("<Leave>", lambda event: self.__hover(False), add="+")

        self.__outline(selected)

    def __toggled(self, checked: bool):
        self.__outline(checked)
        self.on_toggle(checked)

    def __outline(self, checked: bool):
        self.config(highlightbackground=self.theme.accent if checked else self.theme.border)

    def __hover(self, hovered: bool):
        """Moving from the row onto its text leaves one and enters the other, so the
        row is recolored on both rather than on the frame alone."""
        background = self.theme.elevated_hover if hovered else self.theme.elevated

        for widget in [self, self.box] + self.labels:
            widget.config(background=background)

        self.box.set_hovered(hovered)
