from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.repository.StaleDependencyRepository import StaleDependencyRepository
from src.infrastructure.software.stale.AptAutoremove import AptAutoremove
from src.infrastructure.software.stale.DnfUnneeded import DnfUnneeded
from src.infrastructure.software.stale.HomebrewAutoremove import HomebrewAutoremove
from src.infrastructure.software.stale.PacmanOrphans import PacmanOrphans
from src.infrastructure.software.stale.SnapUnusedDependencies import SnapUnusedDependencies


class StaleDependencyRepositoryTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.catalogs = {}

        for catalog_class in (AptAutoremove, DnfUnneeded, PacmanOrphans, HomebrewAutoremove, SnapUnusedDependencies):
            catalog = Mock(catalog_class)
            catalog.SOURCE = catalog_class.SOURCE
            catalog.is_available.return_value = False
            self.catalogs[catalog_class.SOURCE] = catalog

        self.repository = StaleDependencyRepository(self.event_manager, *self.catalogs.values())

    def test_given_a_manager_that_fails_when_fetching_all_then_the_others_still_answer(self):
        core20 = StaleDependency("core20", "snap", "20240416", "core20")
        self.catalogs["apt"].is_available.return_value = True
        self.catalogs["apt"].fetch_all.side_effect = OSError("apt-get vanished")
        self.catalogs["snap"].is_available.return_value = True
        self.catalogs["snap"].fetch_all.return_value = [core20]

        self.assertEqual(self.repository.fetch_all(), [core20])
        self.catalogs["dnf"].fetch_all.assert_not_called()

    def test_given_dependencies_when_removing_then_the_manager_that_listed_them_removes_them(self):
        core20 = StaleDependency("core20", "snap", "20240416", "core20")
        self.catalogs["snap"].remove.return_value = False

        self.assertFalse(self.repository.remove([core20]))
        self.catalogs["snap"].remove.assert_called_once_with([core20])
        self.event_manager.trigger.assert_called_with("output", "snap did not remove everything it was asked to")
