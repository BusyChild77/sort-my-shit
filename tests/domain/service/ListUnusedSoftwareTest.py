from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.list.ListUnusedSoftware import ListUnusedSoftware
from src.domain.task.CancellationInterface import CancellationInterface


class ListUnusedSoftwareTest(TestCase):
    NOW = datetime(2026, 1, 1).timestamp()
    CUTOFF = NOW - 30 * ListUnusedSoftware.SECONDS_PER_DAY

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.settings_repository = Mock(SettingsRepositoryInterface)
        self.settings = {"unused_software_age_days": 30}
        self.settings_repository.fetch_one.side_effect = lambda name: self.settings[name]
        self.installed_software_repository = Mock(InstalledSoftwareRepositoryInterface)
        self.last_used = {}
        self.installed_software_repository.fetch_last_used.side_effect = lambda software: self.last_used[software.name]
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.list_unused_software = ListUnusedSoftware(
            self.event_manager,
            self.settings_repository,
            self.installed_software_repository,
            self.cancellation,
        )

        time_patch = patch("src.domain.service.list.ListUnusedSoftware.time", return_value=self.NOW)
        time_patch.start()
        self.addCleanup(time_patch.stop)

    def test_given_software_used_before_and_after_the_cutoff_when_listing_then_only_the_unused_one_is_listed(self):
        self.__given_installed({"gimp": self.CUTOFF - 1, "firefox": self.CUTOFF + 1})

        unused = self.list_unused_software.list_unused_software()

        self.assertEqual([software.name for software in unused], ["gimp"])
        self.assertEqual(unused[0].last_used, self.CUTOFF - 1)

    def test_given_software_used_exactly_at_the_cutoff_when_listing_then_it_is_not_unused_yet(self):
        self.__given_installed({"gimp": self.CUTOFF})

        self.assertEqual(self.list_unused_software.list_unused_software(), [])

    def test_given_software_nothing_can_date_when_listing_then_it_is_left_out_and_counted(self):
        """Not knowing when something was used is not the same as it never being used:
        listing it would invite removing software that is in use every day."""
        self.__given_installed({"gimp": self.CUTOFF - 1, "fonts-noto": None})

        unused = self.list_unused_software.list_unused_software()

        self.assertEqual([software.name for software in unused], ["gimp"])
        self.event_manager.trigger.assert_called_with(
            "status",
            "Done. 1 of 2 not used for more than 30 day(s). 1 could not be dated.",
        )

    def test_given_several_unused_pieces_of_software_when_listing_then_the_least_recently_used_comes_first(self):
        self.__given_installed({"gimp": 200, "inkscape": 100})

        unused = self.list_unused_software.list_unused_software()

        self.assertEqual([software.name for software in unused], ["inkscape", "gimp"])

    def test_given_nothing_could_be_listed_when_listing_then_the_status_says_so_rather_than_nothing_is_unused(self):
        self.installed_software_repository.fetch_all.return_value = []

        self.assertEqual(self.list_unused_software.list_unused_software(), [])
        self.event_manager.trigger.assert_called_with(
            "status",
            "Done. Nothing installed could be listed on this system.",
        )

    def test_given_a_cancelled_analysis_when_listing_then_nothing_else_is_dated(self):
        self.__given_installed({"gimp": 100, "inkscape": 100})
        self.cancellation.is_cancelled.side_effect = [False, True, True]

        unused = self.list_unused_software.list_unused_software()

        self.assertEqual([software.name for software in unused], ["gimp"])
        self.installed_software_repository.fetch_last_used.assert_called_once()
        self.event_manager.trigger.assert_called_with("status", "Analysis cancelled")

    def test_given_a_negative_day_count_when_listing_then_it_is_rejected_before_anything_is_listed(self):
        self.settings["unused_software_age_days"] = -1

        with self.assertRaises(ValueError):
            self.list_unused_software.list_unused_software()

        self.installed_software_repository.fetch_all.assert_not_called()

    def test_given_zero_days_when_listing_then_anything_used_before_now_is_listed(self):
        self.settings["unused_software_age_days"] = 0
        self.__given_installed({"gimp": self.NOW - 1})

        self.assertEqual(len(self.list_unused_software.list_unused_software()), 1)

    def __given_installed(self, last_used: dict):
        self.last_used = last_used
        self.installed_software_repository.fetch_all.return_value = [
            InstalledSoftware(name, InstalledSoftware.PACKAGE, "dpkg", "/var/lib/dpkg/info/" + name + ".list")
            for name in last_used
        ]
