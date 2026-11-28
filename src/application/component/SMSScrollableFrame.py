from tkinter import Frame, Scrollbar, Canvas, TclError

from src.domain.entity.Theme import Theme


class SMSScrollableFrame(Frame):
    """Vertically scrolling area that fills whatever room its parent gives it.

    Built on https://stackoverflow.com/questions/16188420/tkinter-scrollbar-for-frame

    The wheel is bound once for the whole application, by SMSRenderer, and scrolls the
    area under the pointer: bound and unbound each time the pointer crossed an area, it
    left a command behind on every crossing, and stopped answering once the pointer had
    moved from the area's background onto one of its rows.
    """

    WHEEL_SEQUENCES = ("<Button-4>", "<Button-5>", "<MouseWheel>")

    def __init__(self, container, theme: Theme):
        """The interior is kept as wide as the canvas, so the cards inside it can
        stretch."""
        super().__init__(master=container, bg=theme.background)

        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        scrollbar = Scrollbar(
            self,
            orient="vertical",
            background=theme.surface,
            troughcolor=theme.background,
            activebackground=theme.accent,
            borderwidth=0,
            highlightthickness=0,
        )
        scrollbar.grid(sticky="ns", row=0, column=1)

        self.canvas = Canvas(self, highlightthickness=0, yscrollcommand=scrollbar.set, bg=theme.background)
        self.canvas.grid(sticky="nsew", row=0, column=0)
        scrollbar.config(command=self.canvas.yview)

        self.interior = Frame(self.canvas, bg=theme.background)
        self.interior.columnconfigure(0, weight=1)
        interior_id = self.canvas.create_window(0, 0, window=self.interior, anchor="nw")

        self.interior.bind("<Configure>", lambda event: self.canvas.config(
            scrollregion=(0, 0, self.interior.winfo_reqwidth(), self.interior.winfo_reqheight())
        ))
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(interior_id, width=event.width))

    def get_interior(self) -> Frame:
        return self.interior

    def reload(self):
        """Empties the area for what comes next, back at its top. Only what was put
        inside goes: the canvas and its scroll bar are there to stay."""
        for child in list(self.interior.children.values()):
            child.destroy()

        self.canvas.yview_moveto(0)

    def scroll(self, units: int):
        self.canvas.yview_scroll(units, "units")

    @classmethod
    def scroll_under_pointer(cls, root, event):
        """Whatever else is under the pointer -- the console scrolls itself -- is left to
        its own bindings. A window tkinter keeps no widget for, a menu's for one, raises
        KeyError on the way."""
        try:
            widget = root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, TclError):
            return

        while widget is not None and not isinstance(widget, cls):
            widget = widget.master

        if widget is not None:
            widget.scroll(-1 if event.num == 4 or getattr(event, "delta", 0) > 0 else 1)
