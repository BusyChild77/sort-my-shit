from src.application.component.SMSCheckButton import SMSCheckButton
from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.domain.entity.Theme import Theme


class SMSRatingDialog(SMSMessageDialog):
    """Asks for a rating on SourceForge, with a box to never be asked again.

    It answers RATE, LATER or NEVER. The box is honoured however the dialog is left --
    Not now, Escape or the window's close button: someone who ticked it and then closed
    the window has said no all the same. A dialog destroyed with its window answers
    LATER.
    """

    RATE = "rate"
    LATER = "later"
    NEVER = "never"

    TITLE = "Rate SortMyShit"
    MESSAGE = "Enjoying SortMyShit? Help us get seen by rating us!"
    OPT_OUT = "Don't ask me again"
    RATE_BUTTON = "Rate on SourceForge"
    LATER_BUTTON = "Not now"

    def __init__(self, parent, theme: Theme):
        super().__init__(parent, theme, self.TITLE, self.MESSAGE, SMSMessageDialog.INFO)
        self.value = self.LATER
        self.never_again = False

        SMSCheckButton(
            container=self.body,
            theme=theme,
            text=self.OPT_OUT,
            checked=False,
            on_toggle=self.__set_never_again,
        ).grid(row=2, column=1, sticky="w", pady=(12, 0))

        self.set_buttons([
            (self.LATER_BUTTON, self.cancel, "ghost"),
            (self.RATE_BUTTON, lambda: self.close(self.RATE), "primary"),
        ])

    @classmethod
    def ask(cls, parent, theme: Theme) -> str:
        return cls(parent, theme).show()

    def cancel(self):
        self.close(self.NEVER if self.never_again else self.LATER)

    def __set_never_again(self, checked: bool):
        self.never_again = checked
