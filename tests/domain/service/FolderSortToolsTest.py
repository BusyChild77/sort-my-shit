from json import loads
from unittest import TestCase
from unittest.mock import Mock

from src.domain.repository.FileSystemRepositoryInterface import FileSystemRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.assist.FolderSortTools import FolderSortTools
from src.domain.service.sort.ResolveCategory import ResolveCategory
from src.domain.service.sort.ResolveDestinationPath import ResolveDestinationPath
from src.domain.service.sort.SortFile import SortFile


class FolderSortToolsTest(TestCase):
    FOLDER = "/home/ness/Downloads"

    def setUp(self):
        self.file_system_repository = Mock(FileSystemRepositoryInterface)
        self.file_system_repository.list_folder.return_value = (["invoice.pdf", "photo.jpg", ".directory"], ["Old"])
        self.file_system_repository.file_exists.return_value = False

        settings = Mock(SettingsRepositoryInterface)
        settings.fetch_type_mapping.return_value = {"docs": ["pdf"], "pics": ["jpg"]}

        self.sort_file = Mock(SortFile)
        self.sort_file.move.return_value = 0
        self.confirm = Mock(return_value=True)

        self.tools = {
            tool.name: tool
            for tool in FolderSortTools(
                self.file_system_repository,
                ResolveCategory(settings),
                ResolveDestinationPath(self.file_system_repository),
                self.sort_file,
            ).build(self.FOLDER, self.confirm)
        }

    def test_given_a_folder_when_listing_then_its_files_come_with_their_category_and_hidden_ones_are_left_out(self):
        listed = loads(self.tools["list_folder"].run({}))

        self.assertEqual(
            listed["files"],
            [{"name": "invoice.pdf", "category": "docs"}, {"name": "photo.jpg", "category": "pics"}],
        )
        self.assertEqual(listed["existing_folders"], ["Old"])

    def test_given_moves_the_user_agrees_to_when_moving_then_files_go_into_folders_inside_the_sorted_one(self):
        self.tools["list_folder"].run({})

        self.tools["move_files"].run({"moves": [{"file": "invoice.pdf", "folder": "Invoices/2024"}]})

        operations = self.sort_file.move.call_args.args[0]
        self.assertEqual(
            [(operation.source_path, operation.destination_path) for operation in operations],
            [(self.FOLDER + "/invoice.pdf", self.FOLDER + "/Invoices/2024/invoice.pdf")],
        )

    def test_given_a_name_already_taken_in_the_target_when_moving_then_nothing_is_overwritten(self):
        self.tools["list_folder"].run({})
        self.file_system_repository.file_exists.side_effect = lambda path: path == self.FOLDER + "/Old/photo.jpg"

        self.tools["move_files"].run({"moves": [{"file": "photo.jpg", "folder": "Old"}]})

        self.assertEqual(self.sort_file.move.call_args.args[0][0].destination_path, self.FOLDER + "/Old/photo (1).jpg")

    def test_given_target_folders_that_climb_out_when_moving_then_they_are_refused_before_asking(self):
        self.tools["list_folder"].run({})

        for folder in ("../Documents", "/etc", "Photos/../../..", "C:\\Windows", "", ".", ".hidden"):
            with self.subTest(folder=folder), self.assertRaises(ValueError):
                self.tools["move_files"].run({"moves": [{"file": "photo.jpg", "folder": folder}]})

        self.confirm.assert_not_called()
        self.sort_file.move.assert_not_called()

    def test_given_a_file_the_listing_did_not_return_when_moving_then_it_is_refused(self):
        self.tools["list_folder"].run({})

        for file in ("../secret.txt", ".directory", "missing.txt"):
            with self.subTest(file=file), self.assertRaises(ValueError):
                self.tools["move_files"].run({"moves": [{"file": file, "folder": "Misc"}]})

        self.sort_file.move.assert_not_called()

    def test_given_the_user_declines_when_moving_then_nothing_is_moved(self):
        self.tools["list_folder"].run({})
        self.confirm.return_value = False

        self.assertIn("declined", self.tools["move_files"].run({"moves": [{"file": "photo.jpg", "folder": "Photos"}]}))

        self.sort_file.move.assert_not_called()
