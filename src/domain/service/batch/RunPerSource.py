from itertools import groupby
from operator import attrgetter
from typing import Callable

from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.task.CancellationInterface import CancellationInterface


class RunPerSource:
    """Hands what the user picked to the package manager it came from, one run of each
    manager for everything picked from it, see .claude/recipes/installed-software.md:79.

    Removing software, removing stale dependencies and updating all go this way, and only
    their words differ. A manager that fails costs its share and nothing else, and a
    cancelled run stops before the next manager rather than in the middle of one.
    """

    def __init__(
        self,
        event_manager: EventManagerInterface,
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.cancellation = cancellation

    def run(self, items: list, act: Callable[[list], bool], progress: str, cancelled: str, incomplete: str) -> int:
        """How many items may not have been acted on. act is handed every item of one
        source and answers whether it went through; progress is formatted with {count}
        and {source}, incomplete with {failures}."""
        failures = 0

        for source, batch in groupby(sorted(items, key=attrgetter("source")), key=attrgetter("source")):
            if self.cancellation.is_cancelled():
                self.event_manager.trigger("status", cancelled)
                return failures

            batch = list(batch)
            self.event_manager.trigger("status", progress.format(count=len(batch), source=source))

            if not act(batch):
                failures += len(batch)

        self.event_manager.trigger("status", "Done" if failures == 0 else incomplete.format(failures=failures))

        return failures
