from pathlib import Path
from shutil import rmtree
from unittest import TestCase
from unittest.mock import Mock

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.infrastructure.RunDirectory import RunDirectory
from src.infrastructure.repository.ProcessSightingRepository import ProcessSightingRepository


class ProcessSightingRepositoryTest(TestCase):
    def setUp(self):
        self.run_dir = Path(__file__).resolve().parent / "ProcessSightingRepositoryTest"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.event_manager = Mock(EventManagerInterface)

        self.repository = ProcessSightingRepository(self.event_manager, RunDirectory.at(str(self.run_dir)))

    def tearDown(self):
        rmtree(self.run_dir, ignore_errors=True)

    def test_given_sightings_saved_when_fetching_them_then_every_value_reads_back_exactly(self):
        """Processor time is compared for equality: a value that came back rounded would
        read as a process that ran."""
        saved = ProcessSighting(4242, 1764500000.37, 12.349999999999998, 1764503600.1234567, 1764500000.37, 1764501234.5)

        self.repository.save_all([saved])

        fetched = self.repository.fetch_all()
        self.assertEqual([vars(sighting) for sighting in fetched], [vars(saved)])

    def test_given_nothing_recorded_yet_when_fetching_then_nothing_is_read_and_nothing_is_reported(self):
        self.assertEqual(self.repository.fetch_all(), [])
        self.event_manager.trigger.assert_not_called()

    def test_given_a_record_that_is_not_json_when_fetching_then_nothing_is_read_and_it_is_reported(self):
        (self.run_dir / ProcessSightingRepository.FILE_NAME).write_text("{\"processes\": [{\"pid\"")

        self.assertEqual(self.repository.fetch_all(), [])
        self.assertEqual(self.event_manager.trigger.call_args.args[0], "output")

    def test_given_a_record_of_another_shape_when_fetching_then_nothing_is_read(self):
        for record in ("[]", "{\"processes\": [{\"pid\": 1}]}", "{\"processes\": [{\"pid\": \"one\", \"created\": 1, "
                       "\"cpu_time\": 1, \"seen_at\": 1, \"ran_after\": 1, \"quiet_since\": 1}]}"):
            with self.subTest(record=record):
                (self.run_dir / ProcessSightingRepository.FILE_NAME).write_text(record)

                self.assertEqual(self.repository.fetch_all(), [])

    def test_given_a_record_already_there_when_saving_then_it_is_replaced_and_nothing_is_left_beside_it(self):
        self.repository.save_all([ProcessSighting(1, 1.0, 1.0, 1.0, 1.0, 1.0)])

        self.repository.save_all([ProcessSighting(2, 2.0, 2.0, 2.0, 2.0, 2.0)])

        self.assertEqual([sighting.pid for sighting in self.repository.fetch_all()], [2])
        self.assertEqual([entry.name for entry in self.run_dir.iterdir()], [ProcessSightingRepository.FILE_NAME])

    def test_given_a_folder_that_cannot_be_written_when_saving_then_it_is_reported_rather_than_raised(self):
        rmtree(self.run_dir)

        self.repository.save_all([ProcessSighting(1, 1.0, 1.0, 1.0, 1.0, 1.0)])

        self.assertEqual(self.event_manager.trigger.call_args.args[0], "output")
