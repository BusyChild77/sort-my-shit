from tkinter import Entry, StringVar, Frame
from typing import Callable

from src.application.service.Typography import Typography
from src.domain.entity.Theme import Theme


class SMSEntry(Frame):
    """Text field drawn on a padded card so it reads as a modern input.

    It keeps its own text: get() and set() read and write it, and on_change hears every
    change, typed, pasted or set. Holding that text takes a Tk variable, the one kind of
    object that calls Tk as it is freed, so the field keeps it to itself and lets go of it
    in destroy(), see .claude/recipes/application-layer.md:25.

    accepts is asked about every keystroke with the text it would leave, and refuses it
    by answering False. on_leave is called as the field loses the focus.
    """

    def __init__(
        self,
        container,
        theme: Theme,
        value: str = "",
        width: int = 50,
        state: str = "normal",
        show: str = "",
        on_submit: Callable = None,
        on_change: Callable[[str], None] = None,
        on_leave: Callable = None,
        accepts: Callable[[str], bool] = None,
    ):
        super().__init__(
            master=container,
            background=theme.border,
            padx=1,
            pady=1,
        )

        self.variable = StringVar(self, value=value)

        self.entry = Entry(
            self,
            textvariable=self.variable,
            background=theme.elevated,
            fg=theme.text,
            insertbackground=theme.text,
            disabledbackground=theme.elevated,
            readonlybackground=theme.elevated,
            selectbackground=theme.accent,
            selectforeground=theme.on_accent,
            relief="flat",
            border=0,
            borderwidth=0,
            highlightthickness=0,
            width=width,
            font=Typography.BODY,
            state=state,
            show=show,
        )
        self.entry.grid(row=0, column=0, sticky="ew", ipady=6, ipadx=8)
        self.columnconfigure(0, weight=1)

        if accepts is not None:
            self.entry.configure(validate="key", validatecommand=(self.entry.register(accepts), "%P"))

        if on_submit is not None:
            self.entry.bind("<Return>", lambda event: on_submit())

        if on_leave is not None:
            self.entry.bind("<FocusOut>", lambda event: on_leave())

        if on_change is not None:
            self.variable.trace_add("write", lambda name, index, mode: on_change(self.variable.get()))

    def get(self) -> str:
        return self.variable.get()

    def set(self, text: str):
        """Shown even in a read only field, and heard by on_change like a typed one."""
        self.variable.set(text)

    def destroy(self):
        """The variable goes with the field, here, on the window thread. Kept until the
        field is freed, it would be the garbage collector's to free, on whatever thread
        it runs on next -- a scan's worker, where calling Tk waits on the window, or fails
        once the window has closed -- and one with a trace never at all: Tcl holds the
        trace, and the trace the variable."""
        super().destroy()

        if self.variable is None:
            return

        for mode, callback in self.variable.trace_info():
            self.variable.trace_remove(mode, callback)

        self.variable = None
