from abc import ABC, abstractmethod


class ImageRepositoryInterface(ABC):
    @abstractmethod
    def fetch_dimensions(self, file_path: str) -> tuple[int, int] | None:
        """Width and height in pixels, read from the picture's header. None for a
        format it cannot read, and for a file that is not a picture after all."""
        pass
