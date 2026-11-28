from os import utime
from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock, patch

from src.application.service.EventManager import EventManager
from src.infrastructure.repository.FileInfoRepository import FileInfoRepository
from src.infrastructure.repository.SettingsRepository import SettingsRepository


class FileInfoRepositoryTest(TestCase):
    def setUp(self):
        self.root_folder = str(Path().resolve() / "tests/infrastructure/repository/FileInfoRepositoryTest")
        rmtree(self.root_folder, ignore_errors=True)
        Path(self.root_folder).mkdir(parents=True, exist_ok=True)

        self.settings = {
            "binary_comparison_large_files_threshold": 5000000,
            "binary_search": True,
            "binary_search_large_files": False,
        }

        self.settings_repository_mock = Mock(SettingsRepository)
        self.settings_repository_mock.fetch_one.side_effect = lambda name: self.settings[name]

        self.event_manager_mock = Mock(EventManager)

        self.file_info_repository = FileInfoRepository(
            self.settings_repository_mock,
            self.event_manager_mock,
        )

        super().setUp()

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)
        super().tearDown()

    def test_given_files_in_a_folder_when_fetching_them_then_each_one_carries_its_size_and_first_bytes(self):
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")

        files = self.file_info_repository.fetch_all_from_folder(self.root_folder)

        self.assertEqual([file.file_name for file in files], ["report.pdf"])
        self.assertEqual(files[0].size, len("TEST_FILE_CONTENT"))
        self.assertEqual(files[0].partial_contents, b"TEST_FILE_CONTENT")

    def test_given_a_file_when_fetching_it_without_reading_then_it_carries_its_size_and_access_time(self):
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        utime(self.root_folder + "/report.pdf", (1000000000, 1000000000))

        files = self.file_info_repository.fetch_all_without_reading(self.root_folder)

        self.assertEqual([file.file_name for file in files], ["report.pdf"])
        self.assertEqual(files[0].size, len("TEST_FILE_CONTENT"))
        self.assertEqual(files[0].last_accessed, 1000000000)
        self.assertIsNone(files[0].partial_contents)

    def test_given_a_file_when_fetching_it_without_reading_then_it_is_never_opened(self):
        """Opening a file is what stamps its access time with now: a scan for old
        files that opened them would find none on its second run."""
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")

        with patch("builtins.open") as opened:
            self.file_info_repository.fetch_all_without_reading(self.root_folder)

        opened.assert_not_called()

    def test_given_a_symlink_when_fetching_without_reading_then_it_is_skipped_and_logged(self):
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        Path(self.root_folder, "link.pdf").symlink_to(Path(self.root_folder, "report.pdf"))

        files = self.file_info_repository.fetch_all_without_reading(self.root_folder)

        self.assertEqual([file.file_name for file in files], ["report.pdf"])
        self.event_manager_mock.trigger.assert_any_call("output", "Skipping symlink " + self.root_folder + "/link.pdf")

    def test_given_a_file_that_cannot_be_read_when_fetching_a_folder_then_the_others_are_still_returned(self):
        """A share that drops mid scan costs the files it took with it, and nothing
        else. Raising here would end an analysis that has already read thousands."""
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        self.__create_file("locked.pdf", "TEST_FILE_CONTENT")

        with patch("builtins.open", side_effect=self.__refuse_one("locked.pdf")):
            files = self.file_info_repository.fetch_all_from_folder(self.root_folder)

        self.assertEqual([file.file_name for file in files], ["report.pdf"])

    def test_given_a_file_that_cannot_be_read_when_fetching_a_folder_then_it_is_never_handed_on_as_empty(self):
        """It is what deletes these that reads them: a file whose contents never arrived
        is indistinguishable from an empty one once it is in the list."""
        self.__create_file("locked.pdf", "TEST_FILE_CONTENT")

        with patch("builtins.open", side_effect=self.__refuse_one("locked.pdf")):
            files = self.file_info_repository.fetch_all_from_folder(self.root_folder, skip_empty_files=False)

        self.assertEqual(files, [])

    def test_given_an_empty_file_when_fetching_a_folder_without_skipping_them_then_it_is_returned(self):
        self.__create_file("empty.txt", "")

        files = self.file_info_repository.fetch_all_from_folder(self.root_folder, skip_empty_files=False)

        self.assertEqual([file.file_name for file in files], ["empty.txt"])
        self.assertEqual(files[0].size, 0)

    def test_given_a_symlink_to_a_file_when_fetching_a_folder_then_only_the_file_is_returned_and_the_link_is_logged(self):
        """Read back, a link is identical to the file it points to, and removing the file
        as its duplicate would leave a link pointing at nothing."""
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        link_path = str(Path(self.root_folder, "report link.pdf"))
        Path(link_path).symlink_to(Path(self.root_folder, "report.pdf"))

        files = self.file_info_repository.fetch_all_from_folder(self.root_folder)

        self.assertEqual([file.file_name for file in files], ["report.pdf"])
        self.event_manager_mock.trigger.assert_any_call("output", "Skipping symlink " + link_path)

    def test_given_two_files_with_the_same_contents_when_fetching_their_digests_then_they_are_equal(self):
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        self.__create_file("copy/report.pdf", "TEST_FILE_CONTENT")

        self.assertEqual(
            self.file_info_repository.fetch_digest(str(Path(self.root_folder, "report.pdf"))),
            self.file_info_repository.fetch_digest(str(Path(self.root_folder, "copy/report.pdf"))),
        )

    def test_given_two_files_differing_past_the_first_chunk_when_fetching_their_digests_then_they_differ(self):
        """The whole file is read, not only its first chunk."""
        start = "x" * (FileInfoRepository.DIGEST_CHUNK_LENGTH + 10)
        self.__create_file("movie.mkv", start + "A")
        self.__create_file("other.mkv", start + "B")

        self.assertNotEqual(
            self.file_info_repository.fetch_digest(str(Path(self.root_folder, "movie.mkv"))),
            self.file_info_repository.fetch_digest(str(Path(self.root_folder, "other.mkv"))),
        )

    def test_given_a_file_that_cannot_be_read_when_fetching_its_digest_then_it_raises(self):
        """Never a digest of nothing: two unreadable files would read as identical."""
        with self.assertRaises(OSError):
            self.file_info_repository.fetch_digest(str(Path(self.root_folder, "gone.pdf")))

    def test_given_one_file_when_fetching_it_without_reading_then_it_carries_its_access_time_and_is_never_opened(self):
        """Asked again at removal time, where opening it would make it look used."""
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        utime(self.root_folder + "/report.pdf", (1000000000, 1000000000))

        with patch("builtins.open") as opened:
            file = self.file_info_repository.fetch_one_without_reading(self.root_folder + "/report.pdf")

        opened.assert_not_called()
        self.assertEqual((file.size, file.last_accessed), (len("TEST_FILE_CONTENT"), 1000000000))

    def test_given_a_file_gone_or_turned_into_a_link_when_fetching_it_without_reading_then_there_is_nothing(self):
        self.__create_file("report.pdf", "TEST_FILE_CONTENT")
        Path(self.root_folder, "link.pdf").symlink_to(Path(self.root_folder, "report.pdf"))

        self.assertIsNone(self.file_info_repository.fetch_one_without_reading(self.root_folder + "/gone.pdf"))
        self.assertIsNone(self.file_info_repository.fetch_one_without_reading(self.root_folder + "/link.pdf"))

    def __create_file(self, relative_path: str, contents: str):
        file_path = Path(self.root_folder, relative_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(contents)

    @staticmethod
    def __refuse_one(file_name: str):
        real_open = open

        def opened(path, *args, **kwargs):
            if str(path).endswith(file_name):
                raise OSError("host is down")
            return real_open(path, *args, **kwargs)

        return opened
