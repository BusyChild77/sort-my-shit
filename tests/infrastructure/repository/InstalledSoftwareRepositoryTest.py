from subprocess import TimeoutExpired
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.repository.InstalledSoftwareRepository import InstalledSoftwareRepository
from src.infrastructure.software.DpkgCatalog import DpkgCatalog
from src.infrastructure.software.FlatpakCatalog import FlatpakCatalog
from src.infrastructure.software.HomebrewCatalog import HomebrewCatalog
from src.infrastructure.software.MacApplicationCatalog import MacApplicationCatalog
from src.infrastructure.software.PacmanCatalog import PacmanCatalog
from src.infrastructure.software.RpmCatalog import RpmCatalog
from src.infrastructure.software.WindowsApplicationCatalog import WindowsApplicationCatalog


class InstalledSoftwareRepositoryTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.catalogs = {}

        for catalog_class in (
            DpkgCatalog, RpmCatalog, PacmanCatalog, FlatpakCatalog,
            HomebrewCatalog, MacApplicationCatalog, WindowsApplicationCatalog,
        ):
            catalog = Mock(catalog_class)
            catalog.SOURCE = catalog_class.SOURCE
            catalog.is_available.return_value = False
            self.catalogs[catalog_class.SOURCE] = catalog

        self.repository = InstalledSoftwareRepository(self.event_manager, *self.catalogs.values())

    def test_given_some_catalogs_available_when_fetching_all_then_only_those_are_asked(self):
        gimp = self.__software("gimp", DpkgCatalog.SOURCE)
        self.catalogs[DpkgCatalog.SOURCE].is_available.return_value = True
        self.catalogs[DpkgCatalog.SOURCE].fetch_all.return_value = [gimp]

        self.assertEqual(self.repository.fetch_all(), [gimp])
        self.catalogs[RpmCatalog.SOURCE].fetch_all.assert_not_called()

    def test_given_a_catalog_that_fails_when_fetching_all_then_the_others_are_still_listed_and_the_failure_logged(self):
        org_gimp = self.__software("org.gimp.GIMP", FlatpakCatalog.SOURCE)
        self.catalogs[RpmCatalog.SOURCE].is_available.return_value = True
        self.catalogs[RpmCatalog.SOURCE].fetch_all.side_effect = TimeoutExpired("rpm", 300)
        self.catalogs[FlatpakCatalog.SOURCE].is_available.return_value = True
        self.catalogs[FlatpakCatalog.SOURCE].fetch_all.return_value = [org_gimp]

        self.assertEqual(self.repository.fetch_all(), [org_gimp])
        self.assertIn("Could not list the software installed with rpm", self.event_manager.trigger.call_args[0][1])

    def test_given_software_when_dating_it_then_the_catalog_that_listed_it_is_asked(self):
        wget = self.__software("wget", HomebrewCatalog.SOURCE)
        self.catalogs[HomebrewCatalog.SOURCE].fetch_last_used.return_value = 1000

        self.assertEqual(self.repository.fetch_last_used(wget), 1000)
        self.catalogs[HomebrewCatalog.SOURCE].fetch_last_used.assert_called_once_with(wget)

    def test_given_software_whose_files_cannot_be_read_when_dating_it_then_it_cannot_be_dated(self):
        gimp = self.__software("gimp", DpkgCatalog.SOURCE)
        self.catalogs[DpkgCatalog.SOURCE].fetch_last_used.side_effect = PermissionError("denied")

        self.assertIsNone(self.repository.fetch_last_used(gimp))
        self.event_manager.trigger.assert_called_once_with("output", "Could not tell when gimp was last used: denied")

    def test_given_software_when_removing_it_then_the_catalog_that_listed_it_removes_it(self):
        gimp, babl = self.__software("gimp", DpkgCatalog.SOURCE), self.__software("babl", DpkgCatalog.SOURCE)
        self.catalogs[DpkgCatalog.SOURCE].remove.return_value = True

        self.assertTrue(self.repository.remove([gimp, babl]))
        self.catalogs[DpkgCatalog.SOURCE].remove.assert_called_once_with([gimp, babl])

    def test_given_a_catalog_that_refuses_when_removing_then_the_removal_fails_and_says_so(self):
        """dpkg refuses to remove a package another one depends on."""
        self.catalogs[DpkgCatalog.SOURCE].remove.return_value = False

        self.assertFalse(self.repository.remove([self.__software("libc6", DpkgCatalog.SOURCE)]))
        self.event_manager.trigger.assert_called_once_with("output", "dpkg did not remove everything it was asked to")

    def test_given_a_catalog_that_raises_when_removing_then_the_removal_fails_without_raising(self):
        self.catalogs[RpmCatalog.SOURCE].remove.side_effect = TimeoutExpired("rpm", 300)

        self.assertFalse(self.repository.remove([self.__software("gimp", RpmCatalog.SOURCE)]))

    @staticmethod
    def __software(name: str, source: str) -> InstalledSoftware:
        return InstalledSoftware(name, InstalledSoftware.PACKAGE, source, name)
