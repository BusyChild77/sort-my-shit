class SoftwareUpdate:
    """A newer version a package manager offers for something installed with it.
    installed_version is None when the manager does not say, and reference is whatever
    the manager that listed it needs to update it."""

    def __init__(
        self,
        name: str,
        source: str,
        installed_version: str | None,
        available_version: str,
        reference: str,
    ):
        self.name = name
        self.source = source
        self.installed_version = installed_version
        self.available_version = available_version
        self.reference = reference
