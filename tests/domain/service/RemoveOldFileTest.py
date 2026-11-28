from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.FileInfo import FileInfo
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileInfoRepositoryInterface import FileInfoRepositoryInterface
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.remove.RemoveOldFile import RemoveOldFile
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveOldFileTest(TestCase):
    CUTOFF = 1000

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.file_info_repository = Mock(FileInfoRepositoryInterface)
        self.on_disk = {}
        self.file_info_repository.fetch_one_without_reading.side_effect = lambda path: self.on_disk.get(path)
        self.list_old_files = Mock(ListOldFiles)
        self.list_old_files.cutoff.return_value = self.CUTOFF
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.remove_old_file = RemoveOldFile(
            self.event_manager,
            self.file_info_repository,
            self.list_old_files,
            self.cancellation,
        )

    def test_given_files_still_old_when_removing_then_they_are_removed(self):
        files = [self.__on_disk("/a.txt", 10), self.__on_disk("/b.txt", 999)]

        self.assertEqual(self.remove_old_file.remove_old_files(files), 0)

        self.assertEqual(
            [call.args[0] for call in self.file_info_repository.remove_one.call_args_list],
            ["/a.txt", "/b.txt"],
        )
        self.event_manager.trigger.assert_any_call("output", "Removed old file /a.txt")

    def test_given_a_file_opened_since_the_analysis_when_removing_then_it_is_kept(self):
        """Listed as old minutes ago, and used again since: it is no longer old."""
        listed = self.__on_disk("/report.pdf", 10)
        self.on_disk["/report.pdf"] = FileInfo("/report.pdf", "report.pdf", 5, None, last_accessed=self.CUTOFF + 1)

        self.assertEqual(self.remove_old_file.remove_old_files([listed]), 0)

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_a_file_whose_access_time_can_no_longer_be_read_when_removing_then_it_is_kept(self):
        listed = self.__on_disk("/report.pdf", 10)
        self.on_disk["/report.pdf"] = FileInfo("/report.pdf", "report.pdf", 5, None, last_accessed=None)

        self.remove_old_file.remove_old_files([listed])

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_a_file_gone_since_the_analysis_when_removing_then_nothing_is_attempted(self):
        gone = FileInfo("/gone.txt", "gone.txt", 5, None, last_accessed=10)

        self.assertEqual(self.remove_old_file.remove_old_files([gone]), 0)

        self.file_info_repository.remove_one.assert_not_called()

    def test_given_one_file_that_cannot_be_removed_when_removing_then_the_others_still_are(self):
        files = [self.__on_disk("/locked.txt", 10), self.__on_disk("/b.txt", 10)]
        self.file_info_repository.remove_one.side_effect = lambda path: self.__refuse(path, "/locked.txt")

        self.assertEqual(self.remove_old_file.remove_old_files(files), 1)

        self.file_info_repository.remove_one.assert_called_with("/b.txt")
        self.event_manager.trigger.assert_called_with("status", "Done, 1 file(s) could not be removed")

    def test_given_a_cancelled_run_when_removing_then_nothing_after_the_file_in_hand_is_touched(self):
        files = [self.__on_disk("/a.txt", 10), self.__on_disk("/b.txt", 10)]
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.remove_old_file.remove_old_files(files)

        self.file_info_repository.remove_one.assert_called_once_with("/a.txt")

    def __on_disk(self, path: str, last_accessed: float) -> FileInfo:
        file = FileInfo(path, path.lstrip("/"), 5, None, last_accessed=last_accessed)
        self.on_disk[path] = file
        return file

    @staticmethod
    def __refuse(path: str, refused: str):
        if path == refused:
            raise PermissionError("read only")
