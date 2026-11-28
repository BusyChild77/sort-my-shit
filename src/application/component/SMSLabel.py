from tkinter import Label

from src.application.service.Typography import Typography


class SMSLabel(Label):
    def __init__(
        self,
        container,
        text: str,
        bg: str,
        fg: str,
        font: tuple = None,
        padx: int = 0,
        pady: int = 0,
        anchor: str = "w",
        wraplength: int = 0,
    ):
        """wraplength defaults to 0, Tk's own "never wrap", which is what every label
        but a paragraph wants."""
        super().__init__(
            master=container,
            text=text,
            bg=bg,
            fg=fg,
            padx=padx,
            pady=pady,
            anchor=anchor,
            justify="left",
            wraplength=wraplength,
            font=font or Typography.BODY,
        )

    def set_text(self, text: str):
        """Drawn when Tk next goes idle, like any other change. Forcing it through there
        and then laid the whole window out again on every status line a scan reported."""
        self.configure(text=text)
