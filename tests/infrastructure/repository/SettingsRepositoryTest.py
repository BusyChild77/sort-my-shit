from json import dumps as json_dumps, load as json_load
from pathlib import Path
from shutil import rmtree
from unittest import TestCase

from src.domain.entity.Settings import Settings
from src.domain.entity.Theme import Theme
from src.infrastructure.RunDirectory import RunDirectory
from src.infrastructure.repository.SettingsRepository import SettingsRepository


class SettingsRepositoryTest(TestCase):
    def setUp(self):
        self.run_dir = str(Path(__file__).resolve().parent / "SettingsRepositoryTest")
        Path(self.run_dir).mkdir(parents=True, exist_ok=True)

        self.settings_repository = SettingsRepository(RunDirectory.at(self.run_dir))

        super().setUp()

    def tearDown(self):
        rmtree(self.run_dir, ignore_errors=True)
        super().tearDown()

    def test_given_no_settings_file_when_fetching_settings_then_the_defaults_are_written(self):
        settings = self.settings_repository.fetch_all()

        self.assertEqual(settings, Settings.default_user_settings)
        self.assertEqual(self.__written_settings(), Settings.default_user_settings)

    def test_given_settings_missing_a_recent_option_when_fetching_settings_then_its_default_is_used(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.assertFalse(self.settings_repository.fetch_one("preserve_folder_tree"))

    def test_given_older_settings_without_an_old_file_age_when_fetching_settings_then_365_days_is_used(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.assertEqual(self.settings_repository.fetch_one("old_file_age_days"), 365)

    def test_given_older_settings_without_an_unused_software_age_when_fetching_settings_then_365_days_is_used(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.assertEqual(self.settings_repository.fetch_one("unused_software_age_days"), 365)

    def test_given_settings_from_before_the_updater_when_fetching_settings_then_the_startup_check_is_on(self):
        """Upgrading from a version with no updater must switch the check on, or the
        user who upgraded once would never be told about a release again."""
        self.__given_settings({"destination_folder": "/destination"})

        self.assertTrue(self.settings_repository.fetch_one("check_for_updates_on_startup"))

    def test_given_settings_from_before_the_rating_prompt_when_fetching_settings_then_it_asks_after_a_drawn_countdown(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.assertTrue(self.settings_repository.fetch_one("ask_for_rating"))
        self.assertIsNone(self.settings_repository.fetch_one("launches_until_rating_prompt"))

    def test_given_the_user_opted_out_of_the_rating_prompt_when_the_app_starts_again_then_it_stays_out(self):
        """The opt out is read back from the file by the next run, not from what this
        one holds in memory."""
        self.__given_settings({"destination_folder": "/destination"})

        self.settings_repository.save_one("ask_for_rating", False)

        self.assertFalse(SettingsRepository(RunDirectory.at(self.run_dir)).fetch_one("ask_for_rating"))
        self.assertFalse(self.__written_settings()["ask_for_rating"])

    def test_given_settings_from_a_version_without_multiple_sources_when_fetching_settings_then_the_folder_is_migrated(self):
        self.__given_settings({"folder_to_process": "/downloads"})

        settings = self.settings_repository.fetch_all()

        self.assertEqual(settings["source_folders"], ["/downloads"])
        self.assertNotIn("folder_to_process", settings)

    def test_given_settings_with_a_single_duplicates_folder_when_fetching_settings_then_it_becomes_a_list(self):
        """The folder someone picked before the screen took several must survive, under
        its new name and in its new shape."""
        self.__given_settings({"remove_duplicates_folder": "/downloads"})

        settings = self.settings_repository.fetch_all()

        self.assertEqual(settings["remove_duplicates_folders"], ["/downloads"])
        self.assertNotIn("remove_duplicates_folder", settings)

    def test_given_settings_already_holding_a_list_of_duplicates_folders_when_fetching_them_then_they_are_untouched(self):
        self.__given_settings({"remove_duplicates_folders": ["/downloads", "/desktop"]})

        self.assertEqual(
            self.settings_repository.fetch_one("remove_duplicates_folders"),
            ["/downloads", "/desktop"],
        )

    def test_given_settings_from_a_version_with_flat_colors_when_fetching_settings_then_they_become_a_theme(self):
        self.__given_settings({
            "color1": "#000001",
            "color2": "#000002",
            "color3": "#000003",
            "color4": "#000004",
        })

        settings = self.settings_repository.fetch_all()

        self.assertEqual(settings["theme"]["background"], "#000001")
        self.assertEqual(settings["theme"]["surface"], "#000002")
        self.assertEqual(settings["theme"]["elevated"], "#000003")
        self.assertEqual(settings["theme"]["text"], "#000004")
        self.assertEqual(settings["theme"]["accent"], Theme.PRESETS[Theme.DEFAULT_PRESET]["accent"])
        self.assertNotIn("color1", settings)

    def test_given_a_saved_setting_when_fetching_it_back_then_the_saved_value_is_returned(self):
        self.__given_settings({})

        self.settings_repository.save_one("source_folders", ["/downloads", "/desktop"])

        self.assertEqual(self.settings_repository.fetch_one("source_folders"), ["/downloads", "/desktop"])

    def test_given_a_saved_setting_when_fetching_it_back_then_the_other_settings_are_kept(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.settings_repository.save_one("preserve_folder_tree", True)

        self.assertEqual(self.settings_repository.fetch_one("destination_folder"), "/destination")

    def test_given_fetched_settings_when_the_returned_dict_is_changed_then_the_stored_settings_are_untouched(self):
        self.__given_settings({"destination_folder": "/destination"})

        self.settings_repository.fetch_all()["destination_folder"] = "/somewhere_else"

        self.assertEqual(self.settings_repository.fetch_one("destination_folder"), "/destination")

    def __given_settings(self, settings: dict):
        with open(self.run_dir + "/settings.json", "w") as settings_file:
            settings_file.write(json_dumps(settings))

    def __written_settings(self) -> dict:
        with open(self.run_dir + "/settings.json") as settings_file:
            return json_load(settings_file)
