from json import dumps as json_dumps
from os import utime
from pathlib import Path
from shutil import rmtree
from time import time


class BenchmarkFolder:
    """The folders a benchmark run works on, written under its own folder in tests/ and
    removed once it is over: files files of every category the sort knows, spread over
    nested folders, with copies of one in DUPLICATE_EVERY in a folder of their own, one
    in EMPTY_EVERY left empty, one in OLD_EVERY last used OLD_DAYS ago, and EMPTY_FOLDERS
    folders holding nothing at all."""

    EXTENSIONS = ("pdf", "jpg", "png", "mp3", "mkv", "zip", "docx", "txt", "sh", "ttf", "json", "xcf", "deb")
    FILES_PER_FOLDER = 50
    DUPLICATE_EVERY = 5
    EMPTY_EVERY = 20
    OLD_EVERY = 3
    OLD_DAYS = 800
    EMPTY_FOLDERS = 100
    SECONDS_PER_DAY = 24 * 60 * 60

    def __init__(self, root: Path, files: int):
        self.root = root
        self.files = files
        self.source = root / "source"
        self.destination = root / "sorted"
        self.run = root / "run"
        self.duplicates = 0
        self.empty_files = 0

    def create(self):
        self.remove()
        self.run.mkdir(parents=True)
        old = time() - self.OLD_DAYS * self.SECONDS_PER_DAY

        for index in range(self.files):
            folder = self.source / f"folder {index // self.FILES_PER_FOLDER:03}" / ("nested" if index % 2 else "")
            path = folder / f"file {index:05}.{self.EXTENSIONS[index % len(self.EXTENSIONS)]}"
            contents = "" if index % self.EMPTY_EVERY == 0 else f"contents of file {index}\n" * (1 + index % 7)

            self.__write(path, contents)
            self.empty_files += contents == ""

            if contents and index % self.DUPLICATE_EVERY == 0:
                self.__write(self.source / "copies" / path.name, contents)
                self.duplicates += 1

            if index % self.OLD_EVERY == 0:
                utime(path, (old, old))

        for index in range(self.EMPTY_FOLDERS):
            (self.source / "empty" / f"{index:03}" / "inside").mkdir(parents=True)

    def file_count(self) -> int:
        """Every file the source holds, copies included: what a sort plans to move."""
        return self.files + self.duplicates

    def write_settings(self):
        """No question is asked along the way and nothing reaches the network: a dialog
        would wait for a click that never comes."""
        (self.run / "settings.json").write_text(json_dumps({
            "source_folders": [str(self.source)],
            "destination_folder": str(self.destination),
            "remove_duplicates_folders": [str(self.source)],
            "keep_original_files": True,
            "preview_before_sorting": False,
            "delete_empty_source_folders": False,
            "check_for_updates_on_startup": False,
            "ask_for_rating": False,
            "old_file_age_days": self.OLD_DAYS // 2,
            "log_output_in_file": True,
        }, indent=4))

    def remove(self):
        rmtree(self.root, ignore_errors=True)

    @staticmethod
    def __write(path: Path, contents: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
