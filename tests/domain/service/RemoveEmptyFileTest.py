from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.FileInfo import FileInfo
from src.domain.service.remove.RemoveEmptyFile import RemoveEmptyFile
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveEmptyFileTest(TestCase):
    """Against the repository's interface only: on_disk is what reading a file again
    answers at removal time."""

    def setUp(self):
        self.empty = FileInfo("/downloads/empty.txt", "empty.txt", 0, b"")
        self.on_disk = {self.empty.full_path: self.empty}

        self.file_info_repository = Mock(FileInfoRepositoryInterface)
        self.file_info_repository.fetch_one.side_effect = lambda path: self.on_disk.get(path)
        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.event_manager = Mock(EventManagerInterface)

        self.folder_check_mock = Mock(CheckFolder)
        self.folder_check_mock.readable.side_effect = lambda folders: (list(folders), [])
        self.folder_check_mock.warning.return_value = ""

        self.cancellation_mock = Mock(CancellationInterface)
        self.cancellation_mock.is_cancelled.return_value = False

        self.remove_empty_file = RemoveEmptyFile(
            self.event_manager,
            self.settings_repository,
            self.file_info_repository,
            self.folder_check_mock,
            self.cancellation_mock,
        )

    def test_given_a_file_still_empty_when_removing_empty_files_then_it_is_removed(self):
        self.assertEqual(self.remove_empty_file.remove_empty_files([self.empty]), 0)

        self.file_info_repository.remove_one.assert_called_once_with(self.empty.full_path)
        self.event_manager.trigger.assert_any_call("output", "Removed empty file /downloads/empty.txt")

    def test_given_several_folders_when_listing_empty_files_then_every_one_of_them_is_scanned(self):
        self.settings_repository.fetch_one.return_value = ["/downloads", "/desktop"]
        self.file_info_repository.fetch_all_from_folder.side_effect = [[self.empty], []]

        empty_files = self.remove_empty_file.list_empty_files()

        self.assertEqual(
            [call[0][0] for call in self.file_info_repository.fetch_all_from_folder.call_args_list],
            ["/downloads", "/desktop"],
        )
        self.assertEqual(empty_files, [self.empty])

    def test_given_several_folders_when_listing_empty_files_then_empty_files_are_not_skipped_on_the_way_in(self):
        """fetch_all_from_folder drops empty files by default, which is precisely what
        this screen is looking for."""
        self.settings_repository.fetch_one.return_value = ["/downloads"]
        self.file_info_repository.fetch_all_from_folder.side_effect = [[]]

        self.remove_empty_file.list_empty_files()

        self.assertFalse(self.file_info_repository.fetch_all_from_folder.call_args[1]["skip_empty_files"])

    def test_given_a_file_that_read_back_nothing_but_has_a_size_when_listing_then_it_is_not_empty(self):
        """A cloud placeholder and a share that dropped mid read both report their real
        size and hand back no bytes. Believing the read alone deletes a file that has
        contents in it."""
        self.settings_repository.fetch_one.return_value = ["/downloads"]
        self.file_info_repository.fetch_all_from_folder.return_value = [FileInfo("/downloads/cloud.pdf", "cloud.pdf", 4096, b"")]

        self.assertEqual(self.remove_empty_file.list_empty_files(), [])

    def test_given_a_file_that_reads_back_nothing_but_has_a_size_at_removal_when_removing_then_it_is_left_alone(self):
        self.on_disk[self.empty.full_path] = FileInfo(self.empty.full_path, "empty.txt", 4096, b"")

        self.remove_empty_file.remove_empty_files([self.empty])

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_a_file_written_to_since_the_analysis_when_removing_then_it_is_kept(self):
        """It was listed as empty minutes ago: what decides is what it holds now."""
        self.on_disk[self.empty.full_path] = FileInfo(self.empty.full_path, "empty.txt", 15, b"no longer empty")

        self.assertEqual(self.remove_empty_file.remove_empty_files([self.empty]), 0)

        self.file_info_repository.remove_one.assert_not_called()
        self.event_manager.trigger.assert_any_call(
            "output", "Kept /downloads/empty.txt, it was written to since the analysis"
        )

    def test_given_a_file_that_cannot_be_read_again_when_removing_then_it_is_left_alone(self):
        """Gone, turned into a link, or on a share that dropped: nothing says it is still
        empty."""
        del self.on_disk[self.empty.full_path]

        self.assertEqual(self.remove_empty_file.remove_empty_files([self.empty]), 0)

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_an_unreadable_folder_when_listing_empty_files_then_it_is_not_scanned(self):
        self.settings_repository.fetch_one.return_value = ["/downloads", "/nas"]
        self.folder_check_mock.readable.side_effect = lambda folders: ([folders[0]], [folders[1]])
        self.file_info_repository.fetch_all_from_folder.return_value = []

        self.remove_empty_file.list_empty_files()

        self.assertEqual(
            [call[0][0] for call in self.file_info_repository.fetch_all_from_folder.call_args_list],
            ["/downloads"],
        )

    def test_given_a_cancelled_run_when_removing_empty_files_then_no_file_is_removed(self):
        self.cancellation_mock.is_cancelled.return_value = True

        self.remove_empty_file.remove_empty_files([self.empty])

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_a_file_that_cannot_be_removed_when_removing_then_the_rest_is_still_removed_and_it_is_counted(self):
        second = FileInfo("/downloads/other.txt", "other.txt", 0, b"")
        self.on_disk[second.full_path] = second
        self.file_info_repository.remove_one.side_effect = [OSError("host is down"), None]

        self.assertEqual(self.remove_empty_file.remove_empty_files([self.empty, second]), 1)

        self.assertEqual(
            [call.args[0] for call in self.file_info_repository.remove_one.call_args_list],
            [self.empty.full_path, second.full_path],
        )
