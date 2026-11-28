from unittest import TestCase
from unittest.mock import Mock

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.FileSystemRepositoryInterface import FileSystemRepositoryInterface
from src.domain.repository.ImageRepositoryInterface import ImageRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.service.sort.PlanSort import PlanSort
from src.domain.service.sort.ResolveCategory import ResolveCategory
from src.domain.service.sort.ResolveDestinationPath import ResolveDestinationPath
from src.domain.service.sort.ResolvePictureSize import ResolvePictureSize
from src.domain.task.CancellationInterface import CancellationInterface


class PlanSortTest(TestCase):
    def setUp(self):
        self.settings = {
            "source_folders": ["/source"],
            "destination_folder": "/destination",
            "preserve_folder_tree": False,
            "sort_pictures_by_size": False,
        }

        self.settings_repository_mock = Mock(SettingsRepositoryInterface)
        self.settings_repository_mock.fetch_all.side_effect = lambda: dict(self.settings)
        self.settings_repository_mock.fetch_type_mapping.return_value = {
            "docs": ["pdf", "txt"],
            "pics": ["jpg"],
        }

        self.file_system_repository_mock = Mock(FileSystemRepositoryInterface)
        self.file_system_repository_mock.folder_exists.return_value = True
        self.file_system_repository_mock.file_exists.return_value = False

        self.folder_check_mock = Mock(CheckFolder)
        self.folder_check_mock.readable.side_effect = lambda folders: (list(folders), [])
        self.folder_check_mock.reachable.return_value = True
        self.folder_check_mock.warning.return_value = ""

        self.cancellation_mock = Mock(CancellationInterface)
        self.cancellation_mock.is_cancelled.return_value = False

        self.image_repository_mock = Mock(ImageRepositoryInterface)
        self.dimensions = {}
        self.image_repository_mock.fetch_dimensions.side_effect = lambda file_path: self.dimensions.get(file_path)

        self.sort_planner = PlanSort(
            Mock(EventManagerInterface),
            self.settings_repository_mock,
            self.file_system_repository_mock,
            self.image_repository_mock,
            ResolveCategory(self.settings_repository_mock),
            ResolvePictureSize(),
            ResolveDestinationPath(self.file_system_repository_mock),
            self.folder_check_mock,
            self.cancellation_mock,
        )

        super().setUp()

    def test_given_a_flat_source_folder_when_planning_then_files_land_in_their_category_folder(self):
        self.__given_files(["/source/report.pdf", "/source/holiday.jpg"])

        operations = self.sort_planner.plan()

        self.assertEqual(
            [operation.destination_path for operation in operations],
            ["/destination/pics/holiday.jpg", "/destination/docs/report.pdf"],
        )

    def test_given_nested_folders_when_flattening_then_every_file_lands_in_the_same_category_folder(self):
        self.__given_files(["/source/report.pdf", "/source/2024/january/invoice.pdf"])

        operations = self.sort_planner.plan()

        self.assertEqual(
            sorted(operation.destination_path for operation in operations),
            ["/destination/docs/invoice.pdf", "/destination/docs/report.pdf"],
        )

    def test_given_nested_folders_when_preserving_the_tree_then_files_are_sorted_at_their_own_level(self):
        self.settings["preserve_folder_tree"] = True
        self.__given_files(["/source/report.pdf", "/source/2024/january/invoice.pdf", "/source/2024/photo.jpg"])

        operations = self.sort_planner.plan()

        self.assertEqual(
            sorted(operation.destination_path for operation in operations),
            [
                "/destination/2024/january/docs/invoice.pdf",
                "/destination/2024/pics/photo.jpg",
                "/destination/docs/report.pdf",
            ],
        )

    def test_given_several_source_folders_when_planning_then_every_file_lands_in_the_same_destination(self):
        self.settings["source_folders"] = ["/downloads", "/desktop"]
        self.file_system_repository_mock.list_file_paths.side_effect = [
            ["/downloads/report.pdf"],
            ["/desktop/holiday.jpg"],
        ]

        operations = self.sort_planner.plan()

        self.assertEqual(
            sorted(operation.destination_path for operation in operations),
            ["/destination/docs/report.pdf", "/destination/pics/holiday.jpg"],
        )

    def test_given_two_source_files_sharing_a_name_when_planning_then_the_second_one_is_renamed(self):
        self.settings["source_folders"] = ["/downloads", "/desktop"]
        self.file_system_repository_mock.list_file_paths.side_effect = [
            ["/downloads/report.pdf"],
            ["/desktop/report.pdf"],
        ]

        operations = self.sort_planner.plan()

        self.assertEqual(
            [operation.destination_path for operation in operations],
            ["/destination/docs/report.pdf", "/destination/docs/report (1).pdf"],
        )

    def test_given_a_file_already_in_the_destination_when_planning_then_the_planned_file_is_renamed(self):
        self.file_system_repository_mock.file_exists.side_effect = [True, False]
        self.__given_files(["/source/report.pdf"])

        operations = self.sort_planner.plan()

        self.assertEqual(operations[0].destination_path, "/destination/docs/report (1).pdf")

    def test_given_a_destination_folder_inside_a_source_folder_when_planning_then_sorted_files_are_left_alone(self):
        self.settings["destination_folder"] = "/source/sorted"
        self.__given_files(["/source/report.pdf", "/source/sorted/docs/already_sorted.pdf"])

        operations = self.sort_planner.plan()

        self.assertEqual([operation.source_path for operation in operations], ["/source/report.pdf"])

    def test_given_files_that_no_category_lists_when_planning_then_they_land_in_misc(self):
        self.__given_files(["/source/notes.xyz", "/source/README"])

        self.assertEqual(
            [operation.destination_path for operation in self.sort_planner.plan()],
            ["/destination/misc/README", "/destination/misc/notes.xyz"],
        )

    def test_given_a_missing_source_folder_when_planning_then_it_is_skipped(self):
        self.folder_check_mock.readable.side_effect = lambda folders: ([], list(folders))

        self.assertEqual(self.sort_planner.plan(), [])
        self.file_system_repository_mock.list_file_paths.assert_not_called()

    def test_given_an_unreachable_destination_when_planning_then_nothing_is_planned(self):
        """Every file of the sort would fail against it, one message at a time."""
        self.folder_check_mock.reachable.return_value = False
        self.__given_files(["/source/report.pdf"])

        self.assertEqual(self.sort_planner.plan(), [])
        self.file_system_repository_mock.list_file_paths.assert_not_called()

    def test_given_a_cancelled_run_when_planning_then_it_stops_where_it_is(self):
        self.cancellation_mock.is_cancelled.return_value = True
        self.__given_files(["/source/report.pdf", "/source/holiday.jpg"])

        self.assertEqual(self.sort_planner.plan(), [])

    def test_given_unreadable_source_folders_when_planning_then_the_readable_ones_are_still_sorted(self):
        """A share that has gone must not take the folders that are there with it."""
        self.settings["source_folders"] = ["/downloads", "/nas"]
        self.folder_check_mock.readable.side_effect = lambda folders: ([folders[0]], [folders[1]])
        self.file_system_repository_mock.list_file_paths.return_value = ["/downloads/report.pdf"]

        operations = self.sort_planner.plan()

        self.assertEqual([operation.source_path for operation in operations], ["/downloads/report.pdf"])

    def test_given_pictures_of_every_size_when_sorting_them_by_size_then_each_lands_in_its_size_folder(self):
        self.settings["sort_pictures_by_size"] = True
        self.dimensions = {
            "/source/app.jpg": (128, 128),
            "/source/preview.jpg": (200, 120),
            "/source/small.jpg": (640, 480),
            "/source/medium.jpg": (1280, 720),
            "/source/large.jpg": (1080, 1920),
            "/source/hd.jpg": (3840, 2160),
        }
        self.__given_files(list(self.dimensions))

        operations = self.sort_planner.plan()

        self.assertEqual(
            {operation.source_path: operation.destination_path for operation in operations},
            {
                "/source/app.jpg": "/destination/pics/icons/app.jpg",
                "/source/preview.jpg": "/destination/pics/thumbnails/preview.jpg",
                "/source/small.jpg": "/destination/pics/small/small.jpg",
                "/source/medium.jpg": "/destination/pics/medium/medium.jpg",
                "/source/large.jpg": "/destination/pics/large/large.jpg",
                "/source/hd.jpg": "/destination/pics/hd/hd.jpg",
            },
        )

    def test_given_a_picture_whose_size_cannot_be_read_when_sorting_by_size_then_it_stays_in_the_pictures_folder(self):
        self.settings["sort_pictures_by_size"] = True
        self.__given_files(["/source/drawing.jpg"])

        self.assertEqual([operation.destination_path for operation in self.sort_planner.plan()], ["/destination/pics/drawing.jpg"])

    def test_given_sorting_by_size_is_off_when_planning_then_no_picture_is_read(self):
        """Reading a header opens the file, and stamps its access time."""
        self.dimensions = {"/source/app.jpg": (128, 128)}
        self.__given_files(["/source/app.jpg", "/source/report.pdf"])

        self.assertEqual(
            [operation.destination_path for operation in self.sort_planner.plan()],
            ["/destination/pics/app.jpg", "/destination/docs/report.pdf"],
        )
        self.image_repository_mock.fetch_dimensions.assert_not_called()

    def test_given_sorting_by_size_is_on_when_planning_then_only_pictures_are_read(self):
        self.settings["sort_pictures_by_size"] = True
        self.__given_files(["/source/report.pdf", "/source/app.jpg"])

        self.sort_planner.plan()

        self.image_repository_mock.fetch_dimensions.assert_called_once_with("/source/app.jpg")

    def __given_files(self, file_paths: list):
        self.file_system_repository_mock.list_file_paths.return_value = file_paths
