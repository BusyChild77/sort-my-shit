from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.infrastructure.RunDirectory import RunDirectory
from src.infrastructure.logger.LogFileLogger import LogFileLogger


class LogFileLoggerTest(TestCase):
    KILOBYTE_IN_MEGABYTES = 1 / 1024

    def setUp(self):
        self.root_folder = Path(__file__).resolve().parent / "LogFileLoggerTest"
        rmtree(self.root_folder, ignore_errors=True)
        self.root_folder.mkdir(parents=True)

        self.settings = {"log_output_in_file": True, "log_max_size_mb": self.KILOBYTE_IN_MEGABYTES}
        settings_repository = Mock(SettingsRepositoryInterface)
        settings_repository.fetch_one.side_effect = lambda name: self.settings[name]

        self.logger = LogFileLogger(Mock(EventManagerInterface), settings_repository, RunDirectory.at(str(self.root_folder)))
        self.log_file = self.root_folder / "log" / "log.txt"

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_a_log_under_its_limit_when_logging_then_every_line_is_kept(self):
        for index in range(5):
            self.logger.log_in_file(f"line {index}")

        self.assertEqual(len(self.__lines()), 5)

    def test_given_a_log_past_its_limit_when_logging_then_the_oldest_lines_are_dropped_and_the_newest_kept(self):
        for index in range(100):
            self.logger.log_in_file(f"line {index:03}")

        lines = self.__lines()
        self.assertLessEqual(self.log_file.stat().st_size, 1024)
        self.assertTrue(lines[-1].endswith("line 099"))
        self.assertNotIn("line 000", "".join(lines))

    def test_given_a_trimmed_log_when_reading_it_then_it_starts_on_a_whole_line(self):
        for index in range(100):
            self.logger.log_in_file(f"line {index:03}")

        self.assertTrue(all(line.startswith("[") for line in self.__lines()))

    def test_given_a_limit_that_is_no_positive_number_when_logging_then_the_default_of_2_mb_holds(self):
        self.settings["log_max_size_mb"] = 0

        for index in range(100):
            self.logger.log_in_file(f"line {index:03}")

        self.assertEqual(len(self.__lines()), 100)

    def test_given_logging_switched_off_when_logging_then_no_file_is_written(self):
        self.settings["log_output_in_file"] = False

        self.logger.log_in_file("line")

        self.assertFalse(self.log_file.exists())

    def test_given_a_file_name_that_is_not_valid_utf8_when_logging_then_it_is_written_escaped_rather_than_refused(self):
        """Linux hands such a name over with surrogates in it, and encoding those
        raised in the middle of the scan that reported it."""
        self.logger.log_in_file("Skipping symlink /home/caf\udce9.txt")

        self.assertTrue(self.__lines()[0].endswith("Skipping symlink /home/caf\\udce9.txt"))

    def test_given_a_log_that_cannot_be_written_when_logging_then_the_action_reporting_it_carries_on(self):
        self.log_file.parent.mkdir()
        self.log_file.mkdir()

        self.logger.log_in_file("line")

    def __lines(self) -> list[str]:
        return self.log_file.read_text(encoding="utf-8").splitlines()
