class StaleDependency:
    """A dependency nothing installed needs any more: a package whose last dependant is
    gone, a snap base or shared library no snap is built on or connected to. detail is
    the version shown beside the name, and reference is whatever the manager that listed
    it needs to remove it."""

    def __init__(self, name: str, source: str, detail: str, reference: str):
        self.name = name
        self.source = source
        self.detail = detail
        self.reference = reference
