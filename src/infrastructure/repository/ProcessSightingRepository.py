from json import dumps as json_dumps, load as json_load
from os import path as os_path, replace as os_replace

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessSightingRepositoryInterface import ProcessSightingRepositoryInterface
from src.infrastructure.RunDirectory import RunDirectory


class ProcessSightingRepository(ProcessSightingRepositoryInterface):
    """processes.json in the folder RunDirectory resolves: what the last look at the
    running processes recorded, see .claude/recipes/domain-layer.md:163. It holds pids,
    times and processor times, never a name or a command line.

    The record is written beside the old one and swapped in, so a write cut short by the
    app closing leaves the last whole record. One that cannot be read reads as nothing
    recorded: the watch starts again, and starting again only ever lists fewer processes.

    It is read again on every look rather than kept: two copies of the app open at once
    both write it.
    """

    FILE_NAME = "processes.json"

    def __init__(self, event_manager: EventManagerInterface, run_directory: RunDirectory):
        self.event_manager = event_manager
        self.run_directory = run_directory

    def fetch_all(self) -> list[ProcessSighting]:
        try:
            with open(self.__file(), encoding="utf-8") as record:
                return [self.__sighting(entry) for entry in json_load(record)["processes"]]
        except FileNotFoundError:
            return []
        except (OSError, ValueError, KeyError, TypeError) as failure:
            self.event_manager.trigger("output", f"Could not read the record of the running processes, watching them anew: {failure}")
            return []

    def save_all(self, sightings: list[ProcessSighting]):
        record = json_dumps({"processes": [vars(sighting) for sighting in sightings]})
        written = self.__file() + ".tmp"

        try:
            with open(written, "w", encoding="utf-8") as file:
                file.write(record)

            os_replace(written, self.__file())
        except OSError as failure:
            self.event_manager.trigger("output", f"Could not record the running processes: {failure}")

    def __file(self) -> str:
        return os_path.join(self.run_directory.path(), self.FILE_NAME)

    @staticmethod
    def __sighting(entry: dict) -> ProcessSighting:
        return ProcessSighting(
            pid=int(entry["pid"]),
            created=float(entry["created"]),
            cpu_time=float(entry["cpu_time"]),
            seen_at=float(entry["seen_at"]),
            ran_after=float(entry["ran_after"]),
            quiet_since=float(entry["quiet_since"]),
        )
