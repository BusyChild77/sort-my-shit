import sys
import threading

from gc import collect
from os import environ as os_environ
from pathlib import Path
from threading import Thread
from time import perf_counter
from tkinter import TclError
from unittest import SkipTest, TestCase

from Main import SortMyShit
from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.RunDirectory import RunDirectory
from tests.benchmark.BenchmarkFolder import BenchmarkFolder


class InterfaceBenchmark(TestCase):
    """The interface under load, built the way a start builds it and driven through its
    own buttons over a folder of FILES files: every scan, the actions on what they
    found, a long list paged through and ticked, a worker reporting faster than the
    window draws, and the window closing. See .claude/recipes/benchmark.md.

    Each step has a budget in seconds, an order of magnitude above what it takes on a
    developer's machine, so a slow CI runner passes and a step that went from
    milliseconds to seconds -- every page of results taking five, closing taking eight,
    as they once did -- fails. The timings go to the CI job's summary.

    The window is mapped, so everything is laid out and drawn as it is for a user, but
    fully transparent and out of the window manager's hands: run on a desktop, it shows
    nothing and takes no focus. Under CI it needs a display, which xvfb-run provides.
    Between two clicks the window's own main loop runs, as it does for a user.

    Timings are not all it checks. After each step a worker collects the garbage the step
    left behind: a Tk object left to the collector then calls Tk from that worker, which
    raises once the main loop has stopped, rather than costing a second at random as it
    did in CI. That, and anything else raised during cleanup or in a thread, fails the run.
    """

    FILES = int(os_environ.get("SORTMYSHIT_BENCHMARK_FILES", "5000"))
    SELECTABLE = 40000
    EVENTS = 10000
    PAGES = 20
    TIMEOUT_SECONDS = 600
    CHECK_MS = 1

    BUDGETS = {
        "Open the window": 3.0,
        "Find old files": 5.0,
        "Preview a sort": 5.0,
        "Find duplicates": 10.0,
        "Find empty files": 5.0,
        "Find empty folders": 5.0,
        "Turn one page of results": 0.25,
        "Tick every one of 40,000 results": 1.0,
        "Report 10,000 statuses and outputs": 8.0,
        "Run the sort": 15.0,
        "Remove the duplicates": 5.0,
        "Remove the empty files": 5.0,
        "Remove the empty folders": 5.0,
        "Close the window": 1.0,
    }

    @classmethod
    def setUpClass(cls):
        cls.folder = BenchmarkFolder(Path(__file__).resolve().parent / "InterfaceBenchmark", cls.FILES)
        cls.folder.create()
        cls.folder.write_settings()
        cls.timings = {}
        cls.troubles = []
        cls.__record_troubles()

        started = perf_counter()

        try:
            cls.services, cls.views, cls.root = SortMyShit.build(RunDirectory.at(str(cls.folder.run)))
        except TclError as failure:
            cls.folder.remove()
            cls.__stop_recording_troubles()
            raise SkipTest(f"no display to open the window on, run it under xvfb-run: {failure}")

        cls.root.overrideredirect(True)
        cls.root.attributes("-alpha", 0.0)
        cls.root.update()
        cls.timings["Open the window"] = perf_counter() - started

        cls.renderer = cls.services.get_service("SMSRenderer")
        cls.task_runner = cls.services.get_service("TaskRunner")

    @classmethod
    def tearDownClass(cls):
        cls.__stop_recording_troubles()
        cls.folder.remove()
        cls.__report()

    def test_given_thousands_of_files_when_every_screen_works_on_them_then_each_step_keeps_within_its_budget(self):
        self.__step("Open the window", lambda: None, measured_already=True)

        old_files = self.__step("Find old files", lambda: self.__click("old_files", "Launch analysis"))
        self.assertGreater(old_files.pagination.total, 0)

        preview = self.__step("Preview a sort", lambda: self.__click("sort_files", "Preview sort"))
        self.assertEqual(preview.pagination.total, self.folder.file_count())

        duplicates = self.__step("Find duplicates", lambda: self.__click("remove_duplicates", "Launch analysis"))
        self.assertEqual(sum(len(match.files) for match in duplicates.results), self.folder.duplicates)

        empty_files = self.__step("Find empty files", lambda: self.__click("remove_empty_files", "Launch analysis"))
        self.assertEqual(empty_files.pagination.total, self.folder.empty_files)

        empty_folders = self.__step("Find empty folders", lambda: self.__click("remove_empty_folders", "Launch analysis"))
        self.assertGreaterEqual(empty_folders.pagination.total, BenchmarkFolder.EMPTY_FOLDERS)

        self.__step("Turn one page of results", self.__turn_pages, per=self.PAGES)
        self.__step("Tick every one of 40,000 results", self.__tick_everything)
        self.__step("Report 10,000 statuses and outputs", self.__report_from_a_worker)

        self.__step("Run the sort", lambda: self.__click("sort_files", "Run sort"))
        self.assertEqual(self.__files_in(self.folder.destination), self.folder.file_count())

        self.__step("Remove the duplicates", lambda: self.__click("remove_duplicates", "Run duplicate removal"))
        self.assertEqual(self.__files_in(self.folder.source), self.folder.files, "one file of every pair is left")

        self.__step("Remove the empty files", lambda: self.__click("remove_empty_files", "Run empty files removal"))
        self.__step("Remove the empty folders", lambda: self.__click("remove_empty_folders", "Run empty folders removal"))
        self.assertFalse((self.folder.source / "empty").exists())

        self.__step("Close the window", self.renderer.close)

        with self.subTest("Nothing left to the collector, nothing raised along the way"):
            self.assertEqual(self.troubles, [])

    def __step(self, name: str, action, per: int = 1, measured_already: bool = False):
        """Runs action, records how long it took, divided by per for a step repeated
        that many times, and holds it to its budget -- each step on its own, so one over
        budget does not hide how the others did. The garbage it left is collected on a
        worker once it is timed."""
        if not measured_already:
            started = perf_counter()
            result = action()
            self.timings[name] = (perf_counter() - started) / per
        else:
            result = None

        self.__collect_on_a_worker()

        with self.subTest(name):
            self.assertLessEqual(self.timings[name], self.BUDGETS[name], f"{name} took {self.timings[name]:.3f} s")

        return result

    def __click(self, view_name: str, label: str):
        """Presses one of the screen's own buttons, and waits until what it started is
        over and drawn."""
        self.renderer.change_view(view_name)
        view = self.views.get(view_name)

        next(button for button in view.action_buttons if button["text"] == label).invoke()
        self.__until(lambda: not self.task_runner.is_running())

        return view

    def __turn_pages(self):
        preview = self.views.get("sort_files")
        self.renderer.change_view("sort_files")
        self.__drawn()

        for _ in range(self.PAGES):
            preview.pager.next_button.invoke()
            self.__drawn()

    def __tick_everything(self):
        """The software screens list what is installed, which a CI runner has nothing of
        worth removing: the list is made up, the screen drawing it is the real one."""
        view = self.views.get("stale_dependencies")
        self.renderer.change_view("stale_dependencies")
        view.render_selectable_results(
            [StaleDependency(f"lib{index}", "apt", "1.0", f"lib{index}") for index in range(self.SELECTABLE)],
            view.describe,
        )
        self.__drawn()

        started = perf_counter()
        next(button for button in view.action_buttons if button["text"] == "Select all").invoke()
        self.__drawn()
        elapsed = perf_counter() - started

        self.assertEqual(len(view.selected()), self.SELECTABLE)
        self.timings["Tick every one of 40,000 results"] = elapsed

    def __report_from_a_worker(self):
        """A scan reports a status per file it reads: none of it may hold the scan up,
        and every output line has to reach the console."""
        events = self.services.get_service("EventManager")
        console = self.views.get("console").output
        lines_before = self.__lines(console)

        def report():
            for index in range(self.EVENTS):
                events.trigger("status", f"Reading file {index:05}")
                events.trigger("output", f"Skipping large file file {index:05}")

        worker = Thread(target=report, daemon=True)
        worker.start()
        self.__until(lambda: not worker.is_alive() and self.__lines(console) - lines_before == self.EVENTS)

    def __until(self, condition):
        """The window's own main loop runs meanwhile, as it does for a user: the workers
        hand their results back through it."""
        deadline = perf_counter() + self.TIMEOUT_SECONDS

        def check():
            if condition() or perf_counter() > deadline:
                self.root.quit()
            else:
                self.root.after(self.CHECK_MS, check)

        self.root.after(self.CHECK_MS, check)
        self.root.mainloop()

        self.assertTrue(condition(), "the interface never came back")
        self.__drawn()

    @staticmethod
    def __collect_on_a_worker():
        """The main loop has stopped meanwhile, so a Tk object freed here raises rather
        than being carried over to the window's thread."""
        worker = Thread(target=collect)
        worker.start()
        worker.join()

    def __drawn(self):
        self.root.update_idletasks()

    @staticmethod
    def __files_in(folder: Path) -> int:
        return sum(1 for path in folder.rglob("*") if path.is_file())

    @staticmethod
    def __lines(console) -> int:
        return int(console.index("end-1c").split(".")[0])

    @classmethod
    def __record_troubles(cls):
        cls.hooks = (sys.unraisablehook, threading.excepthook)
        sys.unraisablehook = lambda unraisable: cls.troubles.append(
            f"{unraisable.exc_type.__name__}: {unraisable.exc_value}, {unraisable.err_msg or 'while freeing'} {unraisable.object!r}"
        )
        threading.excepthook = lambda raised: cls.troubles.append(
            f"{raised.exc_type.__name__}: {raised.exc_value}, in {raised.thread.name if raised.thread else 'a thread'}"
        )

    @classmethod
    def __stop_recording_troubles(cls):
        sys.unraisablehook, threading.excepthook = cls.hooks

    @classmethod
    def __report(cls):
        """A table on the console, and in the job's summary when run by GitHub Actions."""
        rows = [
            f"| {name} | {cls.timings[name] * 1000:,.1f} ms | {cls.BUDGETS[name] * 1000:,.0f} ms |"
            for name in cls.BUDGETS if name in cls.timings
        ]
        table = "\n".join([f"Interface benchmark over {cls.FILES:,} files", "", "| Step | Took | Budget |", "| --- | ---: | ---: |"] + rows)

        print("\n" + table)

        if os_environ.get("GITHUB_STEP_SUMMARY"):
            with open(os_environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
                summary.write(table + "\n")
