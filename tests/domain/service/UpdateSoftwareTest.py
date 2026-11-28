from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.SoftwareUpdate import SoftwareUpdate
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.SoftwareUpdateRepositoryInterface import SoftwareUpdateRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource
from src.domain.service.list.ListSoftwareUpdate import ListSoftwareUpdate
from src.domain.service.update.UpdateSoftware import UpdateSoftware
from src.domain.task.CancellationInterface import CancellationInterface


class UpdateSoftwareTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.repository = Mock(SoftwareUpdateRepositoryInterface)
        self.repository.update.return_value = True
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.list_software_update = ListSoftwareUpdate(self.event_manager, self.repository)
        self.update_software = UpdateSoftware(self.repository, RunPerSource(self.event_manager, self.cancellation))

    def test_given_updates_from_several_managers_when_listing_then_they_are_grouped_by_manager_then_name(self):
        self.repository.fetch_all.return_value = [
            self.__update("vlc", "snap"), self.__update("Zoom", "apt"), self.__update("curl", "apt"),
        ]

        listed = self.list_software_update.list_updates()

        self.assertEqual([(update.source, update.name) for update in listed], [("apt", "curl"), ("apt", "Zoom"), ("snap", "vlc")])
        self.event_manager.trigger.assert_called_with("status", "Done. 3 update(s) available.")

    def test_given_updates_from_several_managers_when_updating_then_each_manager_runs_once_for_its_own(self):
        """One run of a manager is one administrator prompt."""
        curl, vlc, zoom = self.__update("curl", "apt"), self.__update("vlc", "snap"), self.__update("zoom", "apt")

        self.update_software.update([curl, vlc, zoom])

        self.assertEqual(
            [[update.name for update in call.args[0]] for call in self.repository.update.call_args_list],
            [["curl", "zoom"], ["vlc"]],
        )

    def test_given_a_manager_that_fails_when_updating_then_the_others_still_run_and_its_share_is_counted(self):
        self.repository.update.side_effect = lambda batch: batch[0].source != "apt"

        self.update_software.update([self.__update("curl", "apt"), self.__update("vlc", "snap")])

        self.assertEqual(self.repository.update.call_count, 2)
        self.event_manager.trigger.assert_called_with("status", "Done, 1 package(s) may not have been updated")

    def test_given_a_cancelled_run_when_updating_then_no_manager_after_the_one_in_hand_runs(self):
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.update_software.update([self.__update("curl", "apt"), self.__update("vlc", "snap")])

        self.repository.update.assert_called_once()

    @staticmethod
    def __update(name: str, source: str) -> SoftwareUpdate:
        return SoftwareUpdate(name, source, "1.0", "2.0", name)
