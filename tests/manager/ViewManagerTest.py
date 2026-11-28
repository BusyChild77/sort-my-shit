from unittest import TestCase

from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.manager.ViewManager import ViewManager


class ViewManagerTest(TestCase):
    """A view asks for what it needs by annotating it, an interface as readily as a
    service: pysman's get_service knows the implementation's name only."""

    class Settings:
        pass

    class Destination:
        pass

    class View:
        def __init__(self, container, settings_repository: SettingsRepositoryInterface, destination: "ViewManagerTest.Destination"):
            self.container = container
            self.settings_repository = settings_repository
            self.destination = destination

        def destroy(self):
            pass

    def setUp(self):
        self.settings = self.Settings()
        self.destination = self.Destination()

        services = {"Settings": self.settings, "Destination": self.destination}
        service_manager = type("ServiceManager", (), {
            "aliases": {"SettingsRepositoryInterface": self.Settings},
            "get_service": lambda manager, name: services[name],
        })()

        self.view_manager = ViewManager()
        self.view_manager.set_service_manager(service_manager)
        self.view_manager.set_views({"view": self.View})

    def test_given_a_view_asking_for_an_interface_when_mounting_then_it_gets_the_implementation_bound_to_it(self):
        self.View.__init__.__annotations__["destination"] = self.Destination

        self.view_manager.mount("container")

        view = self.view_manager.get("view")
        self.assertIs(view.settings_repository, self.settings)
        self.assertIs(view.destination, self.destination)
        self.assertEqual(view.container, "container")

    def test_given_two_view_managers_when_one_mounts_then_the_other_is_left_as_it_was(self):
        """It used to be a singleton whose constructor reset the one instance."""
        self.View.__init__.__annotations__["destination"] = self.Destination
        self.view_manager.mount("container")

        ViewManager()

        self.assertIsNotNone(self.view_manager.get("view"))
