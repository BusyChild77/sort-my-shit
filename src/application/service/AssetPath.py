import sys

from os import path as os_path


class AssetPath:
    """Where a file shipped in src/application/assets is at run time, see
    .claude/recipes/icon-and-packaging.md:10.

    The file sits next to the sources when the app is run with python, and inside the
    folder PyInstaller unpacks the bundle into once it is compiled -- never in the
    current working directory, since the app is launched from anywhere. _MEIPASS only
    exists once PyInstaller has unpacked the bundle, so it is read through getattr.
    """

    BUNDLED_ASSETS = os_path.join("src", "application", "assets")
    SOURCE_ASSETS = os_path.join(os_path.dirname(os_path.dirname(os_path.abspath(__file__))), "assets")

    @classmethod
    def of(cls, file_name: str) -> str:
        bundle = getattr(sys, "_MEIPASS", None)

        if bundle is not None:
            return os_path.join(bundle, cls.BUNDLED_ASSETS, file_name)

        return os_path.join(cls.SOURCE_ASSETS, file_name)
