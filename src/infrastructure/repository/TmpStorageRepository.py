from src.domain.repository.TmpStorageRepositoryInterface import TmpStorageRepositoryInterface


class TmpStorageRepository(TmpStorageRepositoryInterface):
    """In memory hand off between a screen's analysis and the action taken on it. Each
    instance holds its own: a class level dict was shared by every instance ever made."""

    def __init__(self):
        self.tmp_storage = {}

    def save_one(self, name: str, data):
        self.tmp_storage[name] = data

    def fetch_one(self, name: str):
        return self.tmp_storage[name]

    def has(self, name: str) -> bool:
        return name in self.tmp_storage

    def remove_one(self, name: str):
        """Nothing to remove is not an error: what is asked for is that it is gone."""
        self.tmp_storage.pop(name, None)
