class InstalledSoftware:
    """Something installed on this computer: an application, a package asked for, or a
    dependency pulled in by one. location is whatever the catalog that listed it needs to
    find it again, and last_used stays None until something on this system dates it."""

    APPLICATION = "application"
    PACKAGE = "package"
    DEPENDENCY = "dependency"

    def __init__(
        self,
        name: str,
        kind: str,
        source: str,
        location: str,
        last_used: float = None,
    ):
        self.name = name
        self.kind = kind
        self.source = source
        self.location = location
        self.last_used = last_used
