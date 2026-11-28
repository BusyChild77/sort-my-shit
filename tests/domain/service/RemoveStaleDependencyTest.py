from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.StaleDependencyRepositoryInterface import StaleDependencyRepositoryInterface
from src.domain.service.batch.RunPerSource import RunPerSource
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency
from src.domain.task.CancellationInterface import CancellationInterface


class RemoveStaleDependencyTest(TestCase):
    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.repository = Mock(StaleDependencyRepositoryInterface)
        self.repository.remove.return_value = True
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False

        self.list_stale_dependency = ListStaleDependency(self.event_manager, self.repository)
        self.remove_stale_dependency = RemoveStaleDependency(self.repository, RunPerSource(self.event_manager, self.cancellation))

    def test_given_stale_dependencies_when_listing_then_they_are_grouped_by_manager_then_name(self):
        self.repository.fetch_all.return_value = [self.__stale("core20", "snap"), self.__stale("libfoo", "apt")]

        self.assertEqual(
            [dependency.name for dependency in self.list_stale_dependency.list_stale_dependencies()],
            ["libfoo", "core20"],
        )

    def test_given_dependencies_from_several_managers_when_removing_then_each_manager_runs_once_for_its_own(self):
        libfoo, core20, libbar = self.__stale("libfoo", "apt"), self.__stale("core20", "snap"), self.__stale("libbar", "apt")

        self.assertEqual(self.remove_stale_dependency.remove([libfoo, core20, libbar]), 0)

        self.assertEqual(
            [[dependency.name for dependency in call.args[0]] for call in self.repository.remove.call_args_list],
            [["libfoo", "libbar"], ["core20"]],
        )

    def test_given_a_manager_that_fails_when_removing_then_its_share_is_counted(self):
        self.repository.remove.side_effect = lambda batch: batch[0].source != "snap"

        self.assertEqual(self.remove_stale_dependency.remove([self.__stale("core20", "snap"), self.__stale("x", "snap")]), 2)

    def test_given_a_cancelled_run_when_removing_then_no_manager_after_the_one_in_hand_runs(self):
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.remove_stale_dependency.remove([self.__stale("libfoo", "apt"), self.__stale("core20", "snap")])

        self.repository.remove.assert_called_once()

    @staticmethod
    def __stale(name: str, source: str) -> StaleDependency:
        return StaleDependency(name, source, "1.0", name)
