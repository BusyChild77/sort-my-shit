class StaleDependency:
    """Something a package manager itself says nothing needs any more: a dependency
    whose last dependant is gone, a runtime no application runs on, an old revision of a
    snap kept for rolling back. detail is the version or revision shown beside the name,
    and reference is whatever the manager that listed it needs to remove it."""

    def __init__(self, name: str, source: str, detail: str, reference: str):
        self.name = name
        self.source = source
        self.detail = detail
        self.reference = reference
