import re
from pathlib import Path
from tkinter import Frame, TclError, Tk
from unittest import TestCase
from weakref import ref

from src.application.component.SMSEntry import SMSEntry
from src.domain.entity.Theme import Theme


class SMSEntryTest(TestCase):
    """A Tk variable calls Tk as it is freed, and Tk may only be called from the window's
    thread. Left in a destroyed widget, one is freed by the garbage collector on whatever
    thread it runs on next, often a scan's worker: in CI that cost a scan a second per
    variable. So the field is the one place holding a variable, and lets go of it as it is
    destroyed, on the thread destroying it.

    What needs a window is skipped where there is no display to open one on, CI's unit
    tests included; the benchmark drives the same fields there."""

    SOURCES = Path(__file__).resolve().parents[3] / "src"
    VARIABLE = re.compile(r"\b(StringVar|BooleanVar|IntVar|DoubleVar|Variable)\(")

    def setUp(self):
        try:
            self.root = Tk()
        except TclError:
            self.root = None
            return

        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_given_the_sources_when_reading_them_then_no_widget_but_the_entry_makes_a_tk_variable(self):
        makers = [
            str(path.relative_to(self.SOURCES)) for path in self.SOURCES.rglob("*.py")
            if path.name != "SMSEntry.py" and self.VARIABLE.search(path.read_text(encoding="utf-8"))
        ]

        self.assertEqual(makers, [])

    def test_given_a_field_when_its_text_is_typed_or_set_then_on_change_hears_both(self):
        heard = []
        field = self.__field(value="/home", on_change=heard.append)

        field.entry.insert("end", "/user")
        field.set("/mnt/nas")

        self.assertEqual(heard, ["/home/user", "/mnt/nas"])
        self.assertEqual(field.get(), "/mnt/nas")

    def test_given_a_read_only_field_when_its_text_is_set_then_it_shows_it(self):
        field = self.__field(value="/home", state="readonly")

        field.set("/mnt/nas")

        self.assertEqual(field.entry.get(), "/mnt/nas")

    def test_given_a_field_listening_for_changes_when_it_is_destroyed_then_its_variable_is_freed_there_and_then(self):
        """Freed at once rather than whenever the collector comes round: no collection is
        run here, and the variable is gone all the same."""
        field = self.__field(value="/home", on_change=lambda text: None)
        variable = ref(field.variable)
        name = str(field.variable)

        field.destroy()

        self.assertIsNone(variable())
        self.assertFalse(self.root.getboolean(self.root.tk.call("info", "exists", name)))

    def test_given_a_field_inside_a_destroyed_widget_when_it_goes_with_it_then_its_variable_is_freed_too(self):
        """The folder fields go that way, every time a screen is shown again."""
        container = Frame(self.__window())
        container.field = self.__field(container=container, value="/home", on_change=lambda text: None)
        variable = ref(container.field.variable)

        container.destroy()

        self.assertIsNone(variable())

    def __field(self, container=None, **options) -> SMSEntry:
        return SMSEntry(container or self.__window(), Theme(), **options)

    def __window(self) -> Tk:
        """Skips before anything is built on the window: a widget handed no window makes
        Tk open a default one, which raises where there is no display."""
        if self.root is None:
            self.skipTest("no display to open a window on")

        return self.root
