from unittest import TestCase
from unittest.mock import Mock, call

from src.domain.entity.StaleDependency import StaleDependency
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.service.batch.RunPerSource import RunPerSource
from src.domain.task.CancellationInterface import CancellationInterface


class RunPerSourceTest(TestCase):
    MESSAGES = {
        "progress": "Working on {count} with {source}",
        "cancelled": "Stopped",
        "incomplete": "Done, {failures} left",
    }

    def setUp(self):
        self.event_manager = Mock(EventManagerInterface)
        self.cancellation = Mock(CancellationInterface)
        self.cancellation.is_cancelled.return_value = False
        self.act = Mock(return_value=True)

        self.run_per_source = RunPerSource(self.event_manager, self.cancellation)

    def test_given_items_from_several_sources_when_running_then_each_source_is_handed_all_of_its_own_at_once(self):
        """One administrator prompt per manager rather than one per package."""
        apt_one, snap, apt_two = self.__item("one", "apt"), self.__item("vlc", "snap"), self.__item("two", "apt")

        self.assertEqual(self.run_per_source.run([apt_one, snap, apt_two], self.act, **self.MESSAGES), 0)

        self.assertEqual(self.act.call_args_list, [call([apt_one, apt_two]), call([snap])])
        self.event_manager.trigger.assert_any_call("status", "Working on 2 with apt")
        self.event_manager.trigger.assert_called_with("status", "Done")

    def test_given_a_source_that_fails_when_running_then_its_whole_share_is_counted_and_the_others_still_run(self):
        self.act.side_effect = lambda batch: batch[0].source != "apt"

        failures = self.run_per_source.run(
            [self.__item("one", "apt"), self.__item("two", "apt"), self.__item("vlc", "snap")], self.act, **self.MESSAGES
        )

        self.assertEqual(failures, 2)
        self.assertEqual(self.act.call_count, 2)
        self.event_manager.trigger.assert_called_with("status", "Done, 2 left")

    def test_given_a_cancelled_run_when_running_then_no_source_after_the_one_in_hand_is_touched(self):
        self.cancellation.is_cancelled.side_effect = [False, True]

        self.run_per_source.run([self.__item("one", "apt"), self.__item("vlc", "snap")], self.act, **self.MESSAGES)

        self.act.assert_called_once()
        self.event_manager.trigger.assert_called_with("status", "Stopped")

    def test_given_nothing_when_running_then_no_source_is_asked(self):
        self.assertEqual(self.run_per_source.run([], self.act, **self.MESSAGES), 0)

        self.act.assert_not_called()

    @staticmethod
    def __item(name: str, source: str) -> StaleDependency:
        return StaleDependency(name, source, "1.0", name)
