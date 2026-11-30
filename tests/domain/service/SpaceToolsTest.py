from datetime import datetime
from json import loads
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.DuplicateMatch import DuplicateMatch
from src.domain.entity.FileInfo import FileInfo
from src.domain.entity.StaleDependency import StaleDependency
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.assist.SpaceTools import SpaceTools
from src.domain.service.list.ListDuplicate import ListDuplicate
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.remove.RemoveDuplicate import RemoveDuplicate
from src.domain.service.remove.RemoveOldFile import RemoveOldFile
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency


class SpaceToolsTest(TestCase):
    MEGABYTE = 1024 * 1024
    LAST_USED = datetime(2024, 3, 12, 12).timestamp()

    def setUp(self):
        self.old_video = FileInfo("/home/video.mp4", "video.mp4", 700 * self.MEGABYTE, None, last_accessed=self.LAST_USED)
        self.original = FileInfo("/home/a/photo.jpg", "photo.jpg", 5 * self.MEGABYTE, b"x")
        self.copy = FileInfo("/home/b/photo.jpg", "photo.jpg", 5 * self.MEGABYTE, b"x")
        self.other_copy = FileInfo("/home/c/photo.jpg", "photo.jpg", 5 * self.MEGABYTE, b"x")
        self.core20 = StaleDependency("core20", "snap", "20240416", "core20")

        settings = Mock(SettingsRepositoryInterface)
        settings.fetch_one.side_effect = {"remove_duplicates_folders": ["/home"], "old_file_age_days": 365}.get

        self.list_old_files = Mock(ListOldFiles)
        self.list_old_files.list_files_not_accessed.return_value = [self.old_video]
        self.remove_old_file = Mock(RemoveOldFile)
        self.remove_old_file.remove_old_files.return_value = 0
        self.list_duplicate = Mock(ListDuplicate)
        self.list_duplicate.list_duplicates.return_value = [DuplicateMatch([self.copy, self.other_copy], self.original)]
        self.remove_duplicate = Mock(RemoveDuplicate)
        self.remove_duplicate.remove_duplicates.return_value = 0
        self.list_stale = Mock(ListStaleDependency)
        self.list_stale.list_stale_dependencies.return_value = [self.core20]
        self.remove_stale = Mock(RemoveStaleDependency)
        self.remove_stale.remove.return_value = 0
        self.confirm = Mock(return_value=True)

        self.tools = {
            tool.name: tool
            for tool in SpaceTools(
                settings, self.list_old_files, self.remove_old_file, self.list_duplicate,
                self.remove_duplicate, self.list_stale, self.remove_stale,
            ).build(self.confirm)
        }

    def test_given_old_files_when_listing_then_claude_reads_their_path_size_and_last_use(self):
        listed = loads(self.tools["list_old_files"].run({}))

        self.assertEqual(listed["files"], [{"path": "/home/video.mp4", "size_mb": 700.0, "last_used": "2024-03-12"}])
        self.assertEqual(listed["folders"], ["/home"])

    def test_given_listed_old_files_the_user_agrees_to_delete_when_removing_then_the_old_file_removal_runs(self):
        """It is the removal that asks again whether each file is still old."""
        self.tools["list_old_files"].run({})

        self.tools["remove_files"].run({"paths": ["/home/video.mp4"]})

        self.remove_old_file.remove_old_files.assert_called_once_with([self.old_video])
        self.remove_duplicate.remove_duplicates.assert_not_called()

    def test_given_a_listed_duplicate_when_removing_it_then_only_it_goes_and_its_original_is_kept(self):
        self.tools["list_duplicates"].run({})

        self.tools["remove_files"].run({"paths": ["/home/b/photo.jpg"]})

        matches = self.remove_duplicate.remove_duplicates.call_args.args[0]
        self.assertEqual([[file.full_path for file in match.files] for match in matches], [["/home/b/photo.jpg"]])
        self.assertIs(matches[0].duplicate_of, self.original)

    def test_given_the_kept_original_of_a_duplicate_when_removing_it_then_it_is_refused(self):
        """The first file of a match is the copy everything else is a duplicate of."""
        self.tools["list_duplicates"].run({})

        with self.assertRaises(ValueError):
            self.tools["remove_files"].run({"paths": ["/home/a/photo.jpg"]})

        self.confirm.assert_not_called()

    def test_given_a_path_no_listing_returned_when_removing_then_it_is_refused_before_asking(self):
        self.tools["list_old_files"].run({})

        with self.assertRaises(ValueError):
            self.tools["remove_files"].run({"paths": ["/home/video.mp4", "/etc/passwd"]})

        self.confirm.assert_not_called()
        self.remove_old_file.remove_old_files.assert_not_called()

    def test_given_the_user_declines_when_removing_files_then_nothing_is_deleted(self):
        self.tools["list_old_files"].run({})
        self.confirm.return_value = False

        self.assertIn("declined", self.tools["remove_files"].run({"paths": ["/home/video.mp4"]}))

        self.remove_old_file.remove_old_files.assert_not_called()

    def test_given_listed_stale_dependencies_the_user_agrees_to_remove_when_removing_then_they_are_removed(self):
        listed = loads(self.tools["list_stale_dependencies"].run({}))

        self.tools["remove_stale_dependencies"].run({"ids": [listed["stale_dependencies"][0]["id"]]})

        self.remove_stale.remove.assert_called_once_with([self.core20])

    def test_given_an_id_no_listing_returned_when_removing_stale_dependencies_then_it_is_refused(self):
        self.tools["list_stale_dependencies"].run({})

        with self.assertRaises(ValueError):
            self.tools["remove_stale_dependencies"].run({"ids": [7]})

        self.remove_stale.remove.assert_not_called()

    def test_given_the_user_declines_when_removing_stale_dependencies_then_nothing_is_removed(self):
        self.tools["list_stale_dependencies"].run({})
        self.confirm.return_value = False

        self.tools["remove_stale_dependencies"].run({"ids": [0]})

        self.remove_stale.remove.assert_not_called()
