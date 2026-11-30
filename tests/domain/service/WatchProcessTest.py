from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.repository.ProcessSightingRepositoryInterface import ProcessSightingRepositoryInterface
from src.domain.service.watch.WatchProcess import WatchProcess


class WatchProcessTest(TestCase):
    NOW = 1_800_000_000.0
    LAST_LOOK = NOW - 5 * 60
    CREATED = NOW - 24 * 60 * 60

    def setUp(self):
        self.process_repository = Mock(ProcessRepositoryInterface)
        self.process_sighting_repository = Mock(ProcessSightingRepositoryInterface)
        self.process_sighting_repository.fetch_all.return_value = []

        self.watch_process = WatchProcess(self.process_repository, self.process_sighting_repository)

        clock_patch = patch("src.domain.service.watch.WatchProcess.time", return_value=self.NOW)
        self.clock = clock_patch.start()
        self.addCleanup(clock_patch.stop)

    def test_given_a_process_never_seen_before_when_looking_then_it_is_quiet_from_now_and_may_have_run_any_time_since_it_started(self):
        self.process_repository.fetch_all.return_value = [self.__process(1, cpu=4.0)]

        sighting = self.__looked()[1]

        self.assertEqual(
            (sighting.cpu_time, sighting.seen_at, sighting.ran_after, sighting.quiet_since),
            (4.0, self.NOW, self.CREATED, self.NOW),
        )

    def test_given_a_process_whose_processor_time_has_not_moved_when_looking_again_then_it_stays_quiet_since_it_was_first_quiet(self):
        """The app may have been closed between the two looks: processor time only grows,
        so the same amount still says it did not run."""
        quiet_since = self.NOW - 3 * 24 * 60 * 60
        self.__given_recorded(ProcessSighting(1, self.CREATED, 4.0, self.LAST_LOOK, self.CREATED, quiet_since))
        self.process_repository.fetch_all.return_value = [self.__process(1, cpu=4.0)]

        sighting = self.__looked()[1]

        self.assertEqual((sighting.seen_at, sighting.ran_after, sighting.quiet_since), (self.NOW, self.CREATED, quiet_since))

    def test_given_a_process_whose_processor_time_moved_when_looking_again_then_it_ran_after_the_last_look_and_is_quiet_from_now(self):
        self.__given_recorded(ProcessSighting(1, self.CREATED, 4.0, self.LAST_LOOK, self.CREATED, self.CREATED))
        self.process_repository.fetch_all.return_value = [self.__process(1, cpu=4.5)]

        sighting = self.__looked()[1]

        self.assertEqual(
            (sighting.cpu_time, sighting.ran_after, sighting.quiet_since),
            (4.5, self.LAST_LOOK, self.NOW),
        )

    def test_given_a_pid_handed_to_another_process_since_the_last_look_when_looking_then_the_new_one_is_watched_from_now(self):
        """The new process may share its processor time with the old one by chance; it
        was not watched for any of the time the old one was."""
        self.__given_recorded(ProcessSighting(1, self.CREATED, 4.0, self.LAST_LOOK, self.CREATED, self.CREATED))
        started = self.NOW - 60
        self.process_repository.fetch_all.return_value = [self.__process(1, cpu=4.0, created=started)]

        sighting = self.__looked()[1]

        self.assertEqual((sighting.created, sighting.ran_after, sighting.quiet_since), (started, started, self.NOW))

    def test_given_a_recorded_process_that_has_ended_when_looking_then_it_is_dropped_from_the_record(self):
        self.__given_recorded(ProcessSighting(9, self.CREATED, 4.0, self.LAST_LOOK, self.CREATED, self.CREATED))
        self.process_repository.fetch_all.return_value = [self.__process(1, cpu=4.0)]

        self.watch_process.look()

        saved = self.process_sighting_repository.save_all.call_args.args[0]
        self.assertEqual([sighting.pid for sighting in saved], [1])

    def test_given_running_processes_when_looking_then_they_are_handed_back_with_what_was_recorded_of_them(self):
        processes = [self.__process(1, cpu=4.0), self.__process(2, cpu=1.0)]
        self.process_repository.fetch_all.return_value = processes

        looked_at, sightings = self.watch_process.look()

        self.assertEqual(looked_at, processes)
        self.assertEqual(sorted(sightings), [1, 2])
        self.assertEqual(self.process_sighting_repository.save_all.call_args.args[0], list(sightings.values()))

    def test_given_a_look_when_recording_then_the_time_is_taken_once_every_process_has_been_read(self):
        """A process read before the clock may run before it is read: recorded quiet
        since an earlier time, it would be claimed idle for longer than it was."""
        order = Mock()
        order.attach_mock(self.process_repository.fetch_all, "fetch_all")
        order.attach_mock(self.clock, "time")
        self.process_repository.fetch_all.return_value = []

        self.watch_process.look()

        self.assertEqual([call[0] for call in order.mock_calls], ["fetch_all", "time"])

    def __given_recorded(self, *sightings: ProcessSighting):
        self.process_sighting_repository.fetch_all.return_value = list(sightings)

    def __looked(self) -> dict[int, ProcessSighting]:
        return self.watch_process.look()[1]

    def __process(self, pid: int, cpu: float, created: float = CREATED) -> RunningProcess:
        return RunningProcess(pid, "editor", "ness", 100, cpu, created, 1)
