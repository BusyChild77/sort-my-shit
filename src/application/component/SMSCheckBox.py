from tkinter import Canvas
from typing import Callable

from src.domain.entity.Theme import Theme


class SMSCheckBox(Canvas):
    """A box to tick, drawn in the theme's colors at SIZE pixels.

    Tk's own indicator is a fixed 13 pixel square in whatever the platform paints it,
    which is too small to aim at and ignores the palette. This one is an accent filled
    rounded square with a check in it once ticked, and one outlined in the text color
    otherwise: the muted shade falls under the 3:1 an input's outline needs on a card of
    the default palette.

    It takes the keyboard focus like any input, and Space ticks it.
    """

    SIZE = 20
    RADIUS = 5
    OUTLINE = 2

    def __init__(
        self,
        container,
        theme: Theme,
        checked: bool,
        on_toggle: Callable[[bool], None],
        background: str | None = None,
    ):
        """background is the color of what the box sits on, the window's unless given."""
        super().__init__(
            master=container,
            width=self.SIZE + self.OUTLINE,
            height=self.SIZE + self.OUTLINE,
            background=background or theme.background,
            highlightthickness=0,
            borderwidth=0,
            cursor="hand2",
            takefocus=1,
        )
        self.theme = theme
        self.checked = checked
        self.on_toggle = on_toggle
        self.hovered = False
        self.focused = False

        self.bind("<Button-1>", lambda event: self.toggle())
        self.bind("<space>", lambda event: self.toggle())
        self.bind("<Enter>", lambda event: self.set_hovered(True))
        self.bind("<Leave>", lambda event: self.set_hovered(False))
        self.bind("<FocusIn>", lambda event: self.__set_focused(True))
        self.bind("<FocusOut>", lambda event: self.__set_focused(False))

        self.__draw()

    def toggle(self):
        self.checked = not self.checked
        self.__draw()
        self.on_toggle(self.checked)

    def set_hovered(self, hovered: bool):
        """Also called by a row the box belongs to, so the whole row lights it up."""
        self.hovered = hovered
        self.__draw()

    def __draw(self):
        self.delete("all")

        if self.checked:
            fill = outline = self.theme.accent
        else:
            fill = self.theme.elevated
            outline = self.theme.accent if self.hovered or self.focused else self.theme.text

        self.__rounded_square(fill, outline)

        if self.checked:
            self.__check()

    def __set_focused(self, focused: bool):
        """Kept from the focus events rather than asked of Tk on every redraw: a row
        lighting up under the pointer redraws its box, and a page holds fifty of them."""
        self.focused = focused
        self.__draw()

    def __rounded_square(self, fill: str, outline: str):
        """Tk has no rounded rectangle: a smoothed polygon whose corners are doubled
        points comes out as one."""
        low = self.OUTLINE / 2
        high = self.SIZE + self.OUTLINE / 2
        radius = self.RADIUS

        points = [
            low + radius, low, high - radius, low, high, low, high, low + radius,
            high, high - radius, high, high, high - radius, high, low + radius, high,
            low, high, low, high - radius, low, low + radius, low, low,
        ]

        self.create_polygon(points, smooth=True, fill=fill, outline=outline, width=self.OUTLINE)

    def __check(self):
        size = self.SIZE
        offset = self.OUTLINE / 2

        self.create_line(
            offset + size * 0.24, offset + size * 0.52,
            offset + size * 0.42, offset + size * 0.70,
            offset + size * 0.76, offset + size * 0.32,
            fill=self.theme.on_accent,
            width=2.5,
            capstyle="round",
            joinstyle="round",
        )
