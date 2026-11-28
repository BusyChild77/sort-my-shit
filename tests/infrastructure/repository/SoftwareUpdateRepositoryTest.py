from subprocess import TimeoutExpired
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.repository.SoftwareUpdateRepository import SoftwareUpdateRepository
from src.infrastructure.software.update.AptUpdates import AptUpdates
from src.infrastructure.software.update.DnfUpdates import DnfUpdates
from src.infrastructure.software.update.FlatpakUpdates import FlatpakUpdates
from src.infrastructure.software.update.HomebrewUpdates import HomebrewUpdates
from src.infrastructure.software.update.NpmUpdates import NpmUpdates
from src.infrastructure.software.update.PacmanUpdates import PacmanUpdates
from src.infrastructure.software.update.PipUpdates import PipUpdates
from src.infrastructure.software.update.SnapUpdates import SnapUpdates
from src.infrastructure.software.update.WingetUpdates import WingetUpdates
from src.infrastructure.software.update.YarnUpdates import YarnUpdates


class SoftwareUpdateRepositoryTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.catalogs = {}

        for catalog_class in (
            AptUpdates, SnapUpdates, FlatpakUpdates, DnfUpdates, PacmanUpdates,
            HomebrewUpdates, NpmUpdates, YarnUpdates, PipUpdates, WingetUpdates,
        ):
            catalog = Mock(catalog_class)
            catalog.SOURCE = catalog_class.SOURCE
            catalog.is_available.return_value = False
            self.catalogs[catalog_class.SOURCE] = catalog

        self.repository = SoftwareUpdateRepository(self.event_manager, *self.catalogs.values())

    def test_given_some_managers_available_when_fetching_all_then_only_those_are_asked(self):
        firefox = SoftwareUpdate("firefox", "snap", "1", "2", "firefox")
        self.catalogs["snap"].is_available.return_value = True
        self.catalogs["snap"].fetch_all.return_value = [firefox]

        self.assertEqual(self.repository.fetch_all(), [firefox])
        self.catalogs["apt"].fetch_all.assert_not_called()

    def test_given_a_manager_that_fails_when_fetching_all_then_the_others_still_answer_and_the_failure_is_logged(self):
        firefox = SoftwareUpdate("firefox", "snap", "1", "2", "firefox")
        self.catalogs["apt"].is_available.return_value = True
        self.catalogs["apt"].fetch_all.side_effect = TimeoutExpired("apt", 300)
        self.catalogs["npm"].is_available.return_value = True
        self.catalogs["npm"].fetch_all.side_effect = ValueError("Expecting value")
        self.catalogs["snap"].is_available.return_value = True
        self.catalogs["snap"].fetch_all.return_value = [firefox]

        self.assertEqual(self.repository.fetch_all(), [firefox])
        self.assertEqual(
            len([call for call in self.event_manager.trigger.call_args_list if call.args[0] == "output"]),
            2,
        )

    def test_given_updates_when_updating_then_the_manager_that_listed_them_installs_them(self):
        firefox = SoftwareUpdate("firefox", "snap", "1", "2", "firefox")
        self.catalogs["snap"].update.return_value = True

        self.assertTrue(self.repository.update([firefox]))
        self.catalogs["snap"].update.assert_called_once_with([firefox])

    def test_given_a_manager_that_raises_when_updating_then_the_update_fails_without_raising(self):
        self.catalogs["npm"].update.side_effect = OSError("npm not found")

        self.assertFalse(self.repository.update([SoftwareUpdate("npm", "npm", "1", "2", "npm")]))
