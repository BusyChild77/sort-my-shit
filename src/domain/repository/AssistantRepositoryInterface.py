from abc import ABC, abstractmethod
from typing import Callable

from src.domain.entity.AssistantTool import AssistantTool


class AssistantRepositoryInterface(ABC):
    @abstractmethod
    def converse(self, system: str, prompt: str, tools: list[AssistantTool], on_text: Callable[[str], None]) -> bool:
        """Send prompt to Claude and keep the conversation going for as long as it calls
        tools, running each one and handing its answer back. Its text is passed to
        on_text as it arrives.

        False when the conversation stopped before Claude was done -- no key, no network,
        cancelled -- with the reason already out on status."""
        pass
