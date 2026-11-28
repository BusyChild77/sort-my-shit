from tkinter import Canvas

from src.application.component.SMSDialog import SMSDialog
from src.application.component.SMSLabel import SMSLabel
from src.application.service.Typography import Typography
from src.domain.entity.Theme import Theme


class SMSMessageDialog(SMSDialog):
    """A message in the theme, with a yes and a no or a single OK: what
    tkinter.messagebox was used for. The badge on its left says what kind of message it
    is, in the accent color, since the palette has no color of its own for an error.

    details are lines shown under the message, smaller and muted: the files about to be
    deleted, the processes about to be ended.
    """

    INFO = "i"
    WARNING = "!"
    ERROR = "×"

    BADGE_SIZE = 36
    WRAP_LENGTH = 440
    MINIMUM_WIDTH = 400

    def __init__(self, parent, theme: Theme, title: str, message: str, tone: str, details: list[str] | None = None):
        """A one line question still opens as a dialog rather than a sliver of one."""
        super().__init__(parent, theme, title, cancel_value=False)
        self.minsize(self.MINIMUM_WIDTH, 0)
        self.body.columnconfigure(0, weight=0)
        self.body.columnconfigure(1, weight=1)

        self.__create_badge(tone).grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 18))

        SMSLabel(
            container=self.body,
            text=message,
            bg=theme.background,
            fg=theme.text,
            wraplength=self.WRAP_LENGTH,
        ).grid(row=0, column=1, sticky="w")

        if details:
            SMSLabel(
                container=self.body,
                text="\n".join(details),
                bg=theme.background,
                fg=theme.muted,
                font=Typography.SMALL,
                wraplength=self.WRAP_LENGTH,
            ).grid(row=1, column=1, sticky="w", pady=(12, 0))

    @classmethod
    def ask(
        cls, parent, theme: Theme, title: str, message: str, tone: str = WARNING, details: list[str] | None = None
    ) -> bool:
        dialog = cls(parent, theme, title, message, tone, details)
        dialog.set_buttons([
            ("No", lambda: dialog.close(False), "ghost"),
            ("Yes", lambda: dialog.close(True), "primary"),
        ])

        return dialog.show()

    @classmethod
    def inform(cls, parent, theme: Theme, title: str, message: str, tone: str = INFO):
        dialog = cls(parent, theme, title, message, tone)
        dialog.set_buttons([("OK", lambda: dialog.close(True), "primary")])
        dialog.show()

    def __create_badge(self, tone: str) -> Canvas:
        badge = Canvas(
            self.body,
            width=self.BADGE_SIZE,
            height=self.BADGE_SIZE,
            background=self.theme.background,
            highlightthickness=0,
            borderwidth=0,
        )
        badge.create_oval(1, 1, self.BADGE_SIZE - 1, self.BADGE_SIZE - 1, fill=self.theme.accent, outline="")
        badge.create_text(
            self.BADGE_SIZE / 2,
            self.BADGE_SIZE / 2,
            text=tone,
            fill=self.theme.on_accent,
            font=Typography.BUTTON,
        )

        return badge
