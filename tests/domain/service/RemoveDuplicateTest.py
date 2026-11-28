from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.remove.RemoveDuplicate import RemoveDuplicate
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.entity.DuplicateMatch import DuplicateMatch
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveDuplicateTest(TestCase):
    """Against the repository's interface only: on_disk is what looking at a file again,
    without opening it, answers at removal time."""

    def setUp(self):
        self.original = FileInfo("/pictures/photo.jpg", "photo.jpg", 500, b"x")
        self.copy = FileInfo("/downloads/photo.jpg", "photo.jpg", 500, b"x")
        self.other_copy = FileInfo("/desktop/photo.jpg", "photo.jpg", 500, b"x")
        self.on_disk = {file.full_path: file for file in (self.original, self.copy, self.other_copy)}

        self.file_info_repository_mock = Mock(FileInfoRepositoryInterface)
        self.file_info_repository_mock.fetch_one_without_reading.side_effect = lambda path: self.on_disk.get(path)
        self.event_manager = Mock(EventManagerInterface)

        self.cancellation_mock = Mock(CancellationInterface)
        self.cancellation_mock.is_cancelled.return_value = False

        self.remove_duplicate = RemoveDuplicate(self.file_info_repository_mock, self.event_manager, self.cancellation_mock)

    def test_given_a_duplicate_and_its_original_both_unchanged_when_removing_then_only_the_duplicate_is_deleted(self):
        self.assertEqual(self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)]), 0)

        self.file_info_repository_mock.remove_one.assert_called_once_with(self.copy.full_path)

    def test_given_a_file_that_cannot_be_removed_when_removing_then_the_rest_is_still_removed_and_it_is_counted(self):
        self.file_info_repository_mock.remove_one.side_effect = [OSError("host is down"), None]

        failures = self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy, self.other_copy], self.original)])

        self.assertEqual(failures, 1)
        self.assertEqual(
            [call.args[0] for call in self.file_info_repository_mock.remove_one.call_args_list],
            [self.copy.full_path, self.other_copy.full_path],
        )

    def test_given_a_cancelled_run_when_removing_duplicates_then_no_file_is_removed(self):
        self.cancellation_mock.is_cancelled.return_value = True

        self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)])

        self.file_info_repository_mock.remove_one.assert_not_called()

    def test_given_an_original_gone_since_the_analysis_when_removing_then_its_duplicate_is_kept(self):
        """Moved, deleted, or on a share that dropped: the duplicate may be the one copy
        left, and deleting it would lose the file."""
        del self.on_disk[self.original.full_path]

        self.assertEqual(self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)]), 0)

        self.file_info_repository_mock.remove_one.assert_not_called()
        self.event_manager.trigger.assert_any_call(
            "output", "Kept /downloads/photo.jpg, /pictures/photo.jpg it is a copy of is no longer there"
        )

    def test_given_a_duplicate_changed_since_the_analysis_when_removing_then_it_is_kept(self):
        """Written to since, it no longer holds what the original holds."""
        self.on_disk[self.copy.full_path] = FileInfo(self.copy.full_path, "photo.jpg", 900, None)

        self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)])

        self.file_info_repository_mock.remove_one.assert_not_called()

    def test_given_an_original_changed_since_the_analysis_when_removing_then_its_duplicate_is_kept(self):
        self.on_disk[self.original.full_path] = FileInfo(self.original.full_path, "photo.jpg", 900, None)

        self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)])

        self.file_info_repository_mock.remove_one.assert_not_called()

    def test_given_a_duplicate_gone_since_the_analysis_when_removing_then_there_is_nothing_to_do_and_no_failure(self):
        del self.on_disk[self.copy.full_path]

        self.assertEqual(self.remove_duplicate.remove_duplicates([DuplicateMatch([self.copy], self.original)]), 0)

        self.file_info_repository_mock.remove_one.assert_not_called()
