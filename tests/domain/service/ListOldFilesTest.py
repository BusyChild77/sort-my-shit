from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.task.CancellationInterface import CancellationInterface


class ListOldFilesTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.settings = {"remove_duplicates_folders": ["/downloads"], "old_file_age_days": 30}
        self.settings_repository.fetch_one.side_effect = lambda name: self.settings[name]
        self.file_info_repository = Mock(FileInfoRepositoryInterface)
        self.folder_check = Mock(CheckFolder)
        self.folder_check.readable.side_effect = lambda folders: (list(folders), [])
        self.folder_check.warning.return_value = ""
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.list_old_files = ListOldFiles(
            self.event_manager,
            self.settings_repository,
            self.file_info_repository,
            self.folder_check,
            self.cancellation,
        )

    def test_given_files_older_than_the_cutoff_when_listing_them_then_recent_files_are_excluded(self):
        now = datetime(2026, 1, 1).timestamp()
        cutoff = now - 30 * ListOldFiles.SECONDS_PER_DAY
        old_file = self.__file("/downloads/old.txt", cutoff - 1)
        recent_file = self.__file("/downloads/recent.txt", cutoff + 1)
        self.file_info_repository.fetch_all_without_reading.return_value = [old_file, recent_file]

        with patch("src.domain.service.list.ListOldFiles.time", return_value=now):
            files = self.list_old_files.list_files_not_accessed()

        self.assertEqual(files, [old_file])
        self.file_info_repository.fetch_all_without_reading.assert_called_once_with("/downloads")

    def test_given_a_file_exactly_at_the_cutoff_when_listing_it_then_it_is_not_old_enough(self):
        now = datetime(2026, 1, 1).timestamp()
        cutoff = now - 30 * ListOldFiles.SECONDS_PER_DAY
        file = self.__file("/downloads/borderline.txt", cutoff)
        self.file_info_repository.fetch_all_without_reading.return_value = [file]

        with patch("src.domain.service.list.ListOldFiles.time", return_value=now):
            files = self.list_old_files.list_files_not_accessed()

        self.assertEqual(files, [])

    def test_given_a_file_without_access_time_when_listing_old_files_then_it_is_skipped(self):
        self.file_info_repository.fetch_all_without_reading.return_value = [self.__file("/downloads/unknown.txt", None)]

        files = self.list_old_files.list_files_not_accessed()

        self.assertEqual(files, [])

    def test_given_an_unreadable_folder_when_listing_old_files_then_it_is_skipped_and_reported(self):
        self.settings["remove_duplicates_folders"] = ["/downloads", "/nas"]
        self.folder_check.readable.side_effect = None
        self.folder_check.readable.return_value = (["/downloads"], ["/nas"])
        self.folder_check.warning.return_value = " 1 folder skipped."
        self.file_info_repository.fetch_all_without_reading.return_value = []

        self.list_old_files.list_files_not_accessed()

        self.file_info_repository.fetch_all_without_reading.assert_called_once_with("/downloads")
        self.event_manager.trigger.assert_called_with(
            "status",
            "Done. 0 file(s) not accessed for more than 30 day(s). 1 folder skipped.",
        )

    def test_given_a_folder_picked_with_one_inside_it_when_listing_old_files_then_each_file_is_listed_once(self):
        self.settings["remove_duplicates_folders"] = ["/downloads", "/downloads/archive"]
        self.file_info_repository.fetch_all_without_reading.side_effect = lambda folder: [
            self.__file("/downloads/archive/old.txt", 0),
        ]

        files = self.list_old_files.list_files_not_accessed()

        self.assertEqual([file.full_path for file in files], ["/downloads/archive/old.txt"])

    def test_given_several_old_files_when_listing_them_then_the_oldest_comes_first(self):
        self.file_info_repository.fetch_all_without_reading.return_value = [
            self.__file("/downloads/older.txt", 200),
            self.__file("/downloads/oldest.txt", 100),
        ]

        files = self.list_old_files.list_files_not_accessed()

        self.assertEqual([file.full_path for file in files], ["/downloads/oldest.txt", "/downloads/older.txt"])

    def test_given_a_cancelled_scan_when_listing_old_files_then_no_later_files_are_returned(self):
        self.file_info_repository.fetch_all_without_reading.return_value = [self.__file("/downloads/old.txt", 0)]
        self.cancellation.is_cancelled.return_value = True

        self.assertEqual(self.list_old_files.list_files_not_accessed(), [])
        self.event_manager.trigger.assert_any_call("status", "Analysis cancelled")

    def test_given_a_negative_day_count_when_listing_old_files_then_it_is_rejected(self):
        self.settings["old_file_age_days"] = -1

        with self.assertRaises(ValueError):
            self.list_old_files.list_files_not_accessed()

        self.file_info_repository.fetch_all_without_reading.assert_not_called()

    def test_given_zero_days_when_listing_old_files_then_the_zero_day_cutoff_is_used(self):
        now = datetime(2026, 1, 1).timestamp()
        self.settings["old_file_age_days"] = 0
        file = self.__file("/downloads/recent.txt", now - 1)
        self.file_info_repository.fetch_all_without_reading.return_value = [file]

        with patch("src.domain.service.list.ListOldFiles.time", return_value=now):
            files = self.list_old_files.list_files_not_accessed()

        self.assertEqual(files, [file])

    @staticmethod
    def __file(path: str, last_accessed: float) -> FileInfo:
        return FileInfo(path, path.rsplit("/", 1)[-1], 1, b"data", last_accessed=last_accessed)
