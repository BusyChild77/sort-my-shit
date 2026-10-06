from os import chmod, utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase

from src.infrastructure.software.LastAccess import LastAccess


class LastAccessTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/software/LastAccessTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder, "bin").mkdir(parents=True, exist_ok=True)
        self.last_access = LastAccess()

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_an_executable_and_a_library_when_reading_the_latest_access_then_the_most_recent_one_wins(self):
        executable = self.__create("bin/tool", 1000, executable=True)
        library = self.__create("libtool.so.1", 2000)

        self.assertEqual(self.last_access.latest([executable, library]), 2000)

    def test_given_a_data_file_read_more_recently_when_reading_the_latest_access_then_it_does_not_count(self):
        """A manual page or an icon is read by whatever indexes the disk."""
        executable = self.__create("bin/tool", 1000, executable=True)
        manual = self.__create("tool.1.gz", 5000)

        self.assertEqual(self.last_access.latest([executable, manual]), 1000)

    def test_given_only_data_files_and_missing_paths_when_reading_the_latest_access_then_there_is_none(self):
        manual = self.__create("tool.1.gz", 5000)

        self.assertIsNone(self.last_access.latest([manual, self.root_folder + "/gone", self.root_folder + "/bin"]))

    def test_given_a_symlink_to_an_executable_when_reading_the_latest_access_then_the_target_dates_it(self):
        """gcc ships /usr/bin/gcc as a link to gcc-13, which another package ships."""
        executable = self.__create("bin/tool-13", 1000, executable=True)
        Path(self.root_folder, "bin/tool").symlink_to(executable)
        Path(self.root_folder, "bin/dangling").symlink_to(self.root_folder + "/bin/gone")

        self.assertEqual(self.last_access.latest([self.root_folder + "/bin/tool"]), 1000)
        self.assertIsNone(self.last_access.latest([self.root_folder + "/bin/dangling"]))

    def test_given_a_folder_when_reading_its_latest_access_then_files_in_subfolders_count(self):
        self.__create("bin/tool", 1000, executable=True)
        self.__create("libtool.dylib", 3000)

        self.assertEqual(self.last_access.latest_in_folder(self.root_folder), 3000)

    def __create(self, name: str, accessed: float, executable: bool = False) -> str:
        path = str(Path(self.root_folder, name))
        Path(path).write_text("content")
        chmod(path, 0o755 if executable else 0o644)
        utime(path, (accessed, accessed))
        return path
