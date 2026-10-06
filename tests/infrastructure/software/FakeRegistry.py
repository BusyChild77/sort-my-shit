class FakeRegistry:
    """Stands in for the winreg module, which only exists on Windows. Keys are full
    paths from their hive, joined with backslashes, each holding its values."""

    HKEY_CURRENT_USER = "HKEY_CURRENT_USER"
    HKEY_LOCAL_MACHINE = "HKEY_LOCAL_MACHINE"

    class Key(str):
        def __enter__(self):
            return self

        def __exit__(self, *arguments):
            return False

    def __init__(self, keys: dict[str, dict]):
        self.keys = keys

    def OpenKey(self, parent: str, subkey: str) -> "FakeRegistry.Key":
        path = parent + "\\" + subkey
        if not any(key == path or key.startswith(path + "\\") for key in self.keys):
            raise FileNotFoundError(path)

        return FakeRegistry.Key(path)

    def QueryInfoKey(self, key: str) -> tuple[int, int, int]:
        return len(self.__subkeys(key)), len(self.keys.get(key, {})), 0

    def EnumKey(self, key: str, index: int) -> str:
        return self.__subkeys(key)[index]

    def EnumValue(self, key: str, index: int) -> tuple:
        name, data = list(self.keys.get(key, {}).items())[index]
        return name, data, 0

    def QueryValueEx(self, key: str, name: str) -> tuple:
        if name not in self.keys.get(key, {}):
            raise FileNotFoundError(name)

        return self.keys[key][name], 0

    def __subkeys(self, key: str) -> list[str]:
        return sorted({path[len(key) + 1:].split("\\")[0] for path in self.keys if path.startswith(key + "\\")})
