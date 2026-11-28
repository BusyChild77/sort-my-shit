from os import environ as os_environ
from tkinter import Tk


class DesktopIdentity:
    """Names the window the two ways a desktop reads it, and opens it on the input
    method it is fastest with.

    A window carries the name the user reads, and the class the desktop matches against
    the launcher the application was started from. Left to itself Tk sets that class to
    "Tk", which matches no launcher, so GNOME -- and every dock that follows it -- shows
    the window under an icon of its own labelled "Tk", beside the one that was clicked.

    The class can only be given to Tk as the window is created, so the window is built
    here rather than in Main, and the two names are set in the one place. NAME is the one
    the user reads, APPLICATION the one the match is made on, see
    .claude/recipes/desktop-identity.md:3.
    """

    NAME = "Sort My Shit"
    APPLICATION = "sortmyshit"

    INPUT_METHOD_VARIABLE = "XMODIFIERS"
    LOCAL_INPUT_METHOD = "@im=none"

    def window(self) -> Tk:
        """Tk opens the X input method once, while the window is created, so that is the
        only moment XMODIFIERS is read -- see .claude/recipes/desktop-identity.md:22. It
        is put back straight after: a browser or a package manager started from here
        keeps the user's own input method."""
        previous = os_environ.get(self.INPUT_METHOD_VARIABLE)
        os_environ[self.INPUT_METHOD_VARIABLE] = self.LOCAL_INPUT_METHOD

        try:
            root = Tk(className=self.APPLICATION)
        finally:
            if previous is None:
                os_environ.pop(self.INPUT_METHOD_VARIABLE, None)
            else:
                os_environ[self.INPUT_METHOD_VARIABLE] = previous

        root.title(self.NAME)

        return root

    @classmethod
    def window_class(cls) -> str:
        """The class Tk ends up putting on the window, which is not quite the name handed
        to it: Tk title cases it. This is the string the desktop entry has to carry as
        its StartupWMClass, and the one a window with no launcher is labelled with."""
        return cls.APPLICATION.capitalize()
