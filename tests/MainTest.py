from inspect import signature
from unittest import TestCase

from Main import SortMyShit


class MainTest(TestCase):
    """pysman builds every service listed, one already pulled in as a dependency
    included: a service listed after something depending on it is built twice, and the
    two halves of the application each hold a copy of their own -- a task runner handing
    its results to a main thread no window ever attached to, for one."""

    def test_given_the_services_when_listed_then_each_comes_after_every_listed_service_it_depends_on(self):
        position = {service: index for index, service in enumerate(SortMyShit.services)}

        for service, index in position.items():
            for dependency in self.__dependencies(service):
                if dependency in position:
                    self.assertLess(position[dependency], index, f"{service.__name__} is listed before {dependency.__name__}")

    def test_given_the_views_when_mounted_then_everything_they_ask_for_is_a_listed_service(self):
        """The view manager only finds what was built, and a dependency missing from the
        list fails when the window opens rather than here."""
        for view in SortMyShit.views.values():
            for dependency in self.__dependencies(view, skip="container"):
                self.assertTrue(dependency in SortMyShit.services, f"{view.__name__} asks for {dependency.__name__}")

    def test_given_the_aliases_when_resolving_one_then_it_names_a_listed_service_implementing_it(self):
        for interface_name, implementation in SortMyShit.aliases.items():
            self.assertTrue(implementation in SortMyShit.services, f"{implementation.__name__} is not listed")
            self.assertIn(interface_name, [base.__name__ for base in implementation.__mro__])

    @staticmethod
    def __dependencies(service, skip: str = None) -> list:
        return [
            SortMyShit.aliases.get(parameter.annotation.__name__, parameter.annotation)
            for name, parameter in signature(service).parameters.items()
            if name != skip
        ]
