from tkinter import PhotoImage

from src.application.service.AssetPath import AssetPath


class IconProvider:
    """Finds the application icon, through AssetPath, and hands it over as a Tk image.

    LOGO_SIZE is the side of the side bar logo in pixels, see
    .claude/recipes/application-layer.md:213.
    """

    ICON_FILE = "icon.png"

    LOGO_SIZE = 32

    def __init__(self):
        self.icon = None
        self.logo_image = None

    def get(self) -> PhotoImage:
        """Held once built, see .claude/recipes/application-layer.md:207."""
        if self.icon is None:
            self.icon = PhotoImage(file=self.path())

        return self.icon

    def logo(self) -> PhotoImage:
        """The same artwork, small enough to sit beside a line of text."""
        if self.logo_image is None:
            icon = self.get()
            self.logo_image = icon.subsample(self.scale_factor(icon.width()))

        return self.logo_image

    @classmethod
    def scale_factor(cls, width: int) -> int:
        """Tk subsamples by keeping one pixel out of every n, so the divisor is what is
        computed here rather than a target size -- and it is never zero, whatever the
        icon happens to measure."""
        return max(1, width // cls.LOGO_SIZE)

    def path(self) -> str:
        return AssetPath.of(self.ICON_FILE)
