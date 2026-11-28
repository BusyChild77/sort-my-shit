from tkinter import Frame, TclError, Toplevel

from src.application.component.SMSButton import SMSButton
from src.application.component.SMSButtonContainer import SMSButtonContainer
from src.application.component.SMSSeparator import SMSSeparator
from src.domain.entity.Theme import Theme


class SMSDialog(Toplevel):
    """A modal window drawn in the theme, the base of every popup the app opens: Tk's
    own message boxes, file and color choosers are the platform's, and ignore the
    palette and the fonts entirely.

    A subclass fills body and calls set_buttons; show() opens it over the window it
    belongs to, blocks until it is closed, and answers the value it was closed with.
    Escape and the window's close button answer cancel_value; Return presses the
    primary button.

    The dialog is only made transient for a window that is on screen: a transient of a
    withdrawn window is never mapped, and show() would wait on it forever.
    """

    PADDING = 24

    def __init__(self, parent, theme: Theme, title: str, cancel_value=None):
        self.owner = parent.winfo_toplevel()

        super().__init__(self.owner, background=theme.background)
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.theme = theme
        self.cancel_value = cancel_value
        self.value = cancel_value
        self.primary_command = None

        self.body = Frame(self, background=theme.background, padx=self.PADDING, pady=self.PADDING)
        self.body.columnconfigure(0, weight=1)
        self.body.grid(row=0, column=0, sticky="nsew")

        SMSSeparator(self, theme).grid(row=1, column=0, sticky="ew")

        self.footer = Frame(self, background=theme.background, padx=self.PADDING, pady=16)
        self.footer.grid(row=2, column=0, sticky="ew")
        self.footer.columnconfigure(0, weight=1)

        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda event: self.cancel())
        self.bind("<Return>", lambda event: self.primary_command and self.primary_command())

    def set_buttons(self, buttons: list):
        """buttons: (label, command, variant) tuples, laid right aligned in that order.
        The primary one is what Return presses."""
        container = SMSButtonContainer(container=self.footer, theme=self.theme, direction="horizontal")
        widgets = [
            SMSButton(
                container=container,
                theme=self.theme,
                text=label,
                command=command,
                variant=variant,
                width=max(len(label) + 2, 8),
            )
            for label, command, variant in buttons
        ]
        container.set_buttons(widgets)
        container.grid(row=0, column=0, sticky="e")

        self.primary_command = next((command for _, command, variant in buttons if variant == "primary"), None)

    def close(self, value):
        self.value = value
        self.destroy()

    def cancel(self):
        self.close(self.cancel_value)

    def show(self):
        self.__place()
        self.deiconify()

        if self.owner.winfo_viewable():
            self.transient(self.owner)
            self.wait_visibility()

            try:
                self.grab_set()
            except TclError:
                pass

        self.focus_set()
        self.wait_window()

        return self.value

    def __place(self):
        """Centered over the window it belongs to, a little above the middle where the
        eye already is; centered on the screen when that window is not showing."""
        self.update_idletasks()
        minimum_width, minimum_height = self.minsize()
        width, height = max(self.winfo_reqwidth(), minimum_width), max(self.winfo_reqheight(), minimum_height)

        if self.owner.winfo_viewable():
            x = self.owner.winfo_rootx() + (self.owner.winfo_width() - width) // 2
            y = self.owner.winfo_rooty() + (self.owner.winfo_height() - height) // 3
        else:
            x = (self.winfo_screenwidth() - width) // 2
            y = (self.winfo_screenheight() - height) // 3

        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
