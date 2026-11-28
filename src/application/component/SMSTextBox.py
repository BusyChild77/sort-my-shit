from tkinter import Text, constants as tk_constants

from src.application.service.Typography import Typography
from src.domain.entity.Theme import Theme


class SMSTextBox(Text):
    """Read only monospaced area, sized by the grid cell it is placed in, that text is
    appended to and kept in view at its end."""

    def __init__(self, container, theme: Theme):
        super().__init__(
            master=container,
            bg=theme.elevated,
            fg=theme.text,
            insertbackground=theme.text,
            selectbackground=theme.accent,
            selectforeground=theme.on_accent,
            width=1,
            height=1,
            relief="flat",
            border=0,
            borderwidth=0,
            highlightcolor=theme.border,
            highlightbackground=theme.border,
            highlightthickness=1,
            padx=14,
            pady=12,
            wrap="none",
            font=Typography.MONO,
        )

        self.pending = []
        self.write_id = None

        self.config(state=tk_constants.DISABLED)

    def append(self, text: str):
        """Written once Tk goes idle, along with whatever else was appended meanwhile: a
        scan hands the console thousands of lines at once, and one insert and one scroll
        for all of them is what keeps the window drawing while they arrive."""
        self.pending.append(text)

        if self.write_id is None:
            self.write_id = self.after_idle(self.__write_pending)

    def clear(self):
        self.pending.clear()
        self.__write(lambda: self.delete("1.0", tk_constants.END))

    def destroy(self):
        """A write still waiting would run against a widget that is gone."""
        if self.write_id is not None:
            self.after_cancel(self.write_id)
            self.write_id = None

        super().destroy()

    def __write_pending(self):
        self.write_id = None
        text = "".join(self.pending)
        self.pending.clear()

        if text:
            self.__write(lambda: (self.insert(tk_constants.END, text), self.see(tk_constants.END)))

    def __write(self, change):
        self.config(state=tk_constants.NORMAL)
        change()
        self.config(state=tk_constants.DISABLED)
