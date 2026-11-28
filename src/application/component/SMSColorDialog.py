from colorsys import hls_to_rgb
from tkinter import Frame, StringVar

from src.application.component.SMSDialog import SMSDialog
from src.application.component.SMSEntry import SMSEntry
from src.application.component.SMSLabel import SMSLabel
from src.domain.entity.Theme import Theme


class SMSColorDialog(SMSDialog):
    """Picks a color, in the theme: a grid of swatches, HUES around the color wheel at
    each of LIGHTNESSES, and a row of greys, with a field for any other #RRGGBB. What
    is picked shows in the preview beside the field; Apply takes it."""

    HUES = 12
    LIGHTNESSES = (0.85, 0.70, 0.55, 0.40, 0.25)
    SATURATION = 0.65
    SWATCH_SIZE = 26

    def __init__(self, parent, theme: Theme, title: str, color: str):
        super().__init__(parent, theme, title, cancel_value=None)

        self.color = StringVar(self, value=color.upper())
        self.swatches = {}

        self.__create_swatches().grid(row=0, column=0, sticky="w")
        self.__create_value_row().grid(row=1, column=0, sticky="w", pady=(18, 0))

        self.set_buttons([
            ("Cancel", self.cancel, "ghost"),
            ("Apply", self.__apply, "primary"),
        ])

        self.color.trace_add("write", lambda name, index, mode: self.__show(self.color.get()))
        self.__show(self.color.get())

    @classmethod
    def ask(cls, parent, theme: Theme, color: str, title: str = "Pick a color") -> str | None:
        """The #RRGGBB picked, or None when the dialog was closed without picking one."""
        return cls(parent, theme, title, color).show()

    @classmethod
    def palette(cls) -> list[list[str]]:
        """One row per lightness, a hue per column, then a row of greys from white to
        black."""
        rows = [
            [Theme.to_hex(tuple(channel * 255 for channel in hls_to_rgb(hue / cls.HUES, lightness, cls.SATURATION)))
             for hue in range(cls.HUES)]
            for lightness in cls.LIGHTNESSES
        ]
        rows.append([Theme.to_hex((255 * (1 - step / (cls.HUES - 1)),) * 3) for step in range(cls.HUES)])

        return rows

    def __create_swatches(self) -> Frame:
        grid = Frame(self.body, background=self.theme.background)

        for row, colors in enumerate(self.palette()):
            for column, color in enumerate(colors):
                swatch = Frame(
                    grid,
                    background=color,
                    width=self.SWATCH_SIZE,
                    height=self.SWATCH_SIZE,
                    highlightthickness=2,
                    highlightbackground=self.theme.background,
                    cursor="hand2",
                )
                swatch.grid(row=row, column=column, padx=2, pady=2)
                swatch.bind("<Button-1>", lambda event, color=color: self.color.set(color))
                self.swatches[color] = swatch

        return grid

    def __create_value_row(self) -> Frame:
        row = Frame(self.body, background=self.theme.background)

        self.preview = Frame(
            row,
            width=48,
            height=32,
            highlightthickness=1,
            highlightbackground=self.theme.border,
        )
        self.preview.grid(row=0, column=0, sticky="w")

        SMSEntry(container=row, theme=self.theme, string_var=self.color, width=10).grid(
            row=0, column=1, sticky="w", padx=(12, 0)
        )

        SMSLabel(container=row, text="#RRGGBB", bg=self.theme.background, fg=self.theme.muted).grid(
            row=0, column=2, sticky="w", padx=(10, 0)
        )

        return row

    def __show(self, color: str):
        """The swatch matching the color is outlined; a field holding something that is
        not a color yet leaves the preview as it was."""
        color = color.strip().upper()

        for swatch_color, swatch in self.swatches.items():
            swatch.config(highlightbackground=self.theme.text if swatch_color == color else self.theme.background)

        if Theme.is_valid(color):
            self.preview.config(background=color)

    def __apply(self):
        color = self.color.get().strip().upper()

        if Theme.is_valid(color):
            self.close(color)
