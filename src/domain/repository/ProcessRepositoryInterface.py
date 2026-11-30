from abc import ABC, abstractmethod

from src.domain.entity.RunningProcess import RunningProcess


class ProcessRepositoryInterface(ABC):
    @abstractmethod
    def fetch_all(self) -> list[RunningProcess]:
        """Every process this user is allowed to look at."""
        pass

    @abstractmethod
    def fetch_one(self, pid: int) -> RunningProcess | None:
        """The process holding pid now, read the way fetch_all reads it. None when no
        process holds it, or when it will not say what fetch_all asks, which fetch_all
        leaves out as well. It may be another process than the one listed with that pid:
        compare the creation time."""
        pass

    @abstractmethod
    def own_pid(self) -> int:
        pass

    @abstractmethod
    def current_user(self) -> str:
        pass

    @abstractmethod
    def terminate(self, process: RunningProcess) -> bool:
        """Ask the process to end, then end it if it does not. False when it is still
        running. True once it is gone, including when it ended on its own and its pid now
        belongs to another process: nothing is sent to that one."""
        pass
