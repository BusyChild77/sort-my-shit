class FileInfo:
    """A file as a scan saw it: partial_contents holds its first bytes when it was read,
    and stays None when it was only looked at, which is when last_accessed is set."""

    def __init__(
        self,
        full_path: str,
        file_name: str,
        size: int,
        partial_contents: bytes | None,
        last_accessed: float = None,
    ):
        self.full_path = full_path
        self.file_name = file_name
        self.size = size
        self.partial_contents = partial_contents
        self.last_accessed = last_accessed
