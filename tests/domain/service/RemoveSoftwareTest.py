from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstalledSoftwareRepositoryInterface import InstalledSoftwareRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource
from src.domain.service.remove.RemoveSoftware import RemoveSoftware
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveSoftwareTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.repository = Mock(InstalledSoftwareRepositoryInterface)
        self.repository.remove.return_value = True
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.remove_software = RemoveSoftware(self.repository, RunPerSource(self.event_manager, self.cancellation))

    def test_given_software_from_several_sources_when_removing_then_each_source_is_asked_once_for_its_own(self):
        gimp, vlc, babl = self.__software("gimp", "dpkg"), self.__software("vlc", "Flatpak"), self.__software("babl", "dpkg")

        self.remove_software.remove([gimp, vlc, babl])

        self.assertEqual(
            [[software.name for software in call.args[0]] for call in self.repository.remove.call_args_list],
            [["vlc"], ["gimp", "babl"]],
        )
        self.event_manager.trigger.assert_called_with("status", "Done")

    def test_given_nothing_selected_when_removing_then_no_source_is_asked(self):
        self.remove_software.remove([])

        self.repository.remove.assert_not_called()

    def test_given_a_source_that_refuses_when_removing_then_the_others_still_run_and_its_share_is_counted(self):
        self.repository.remove.side_effect = lambda batch: batch[0].source != "dpkg"

        self.remove_software.remove([self.__software("gimp", "dpkg"), self.__software("vlc", "Flatpak")])

        self.assertEqual(self.repository.remove.call_count, 2)
        self.event_manager.trigger.assert_called_with("status", "Done, 1 item(s) may not have been removed")

    def test_given_a_cancelled_run_when_removing_then_no_source_after_the_one_in_hand_is_asked(self):
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.remove_software.remove([self.__software("gimp", "dpkg"), self.__software("vlc", "Flatpak")])

        self.repository.remove.assert_called_once()

    @staticmethod
    def __software(name: str, source: str) -> InstalledSoftware:
        return InstalledSoftware(name, InstalledSoftware.PACKAGE, source, name)
