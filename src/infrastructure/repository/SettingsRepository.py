from json import load as json_load, dumps as json_dumps
from os import path as os_path

from src.domain.entity.Settings import Settings
from src.domain.entity.Theme import Theme
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.infrastructure.RunDirectory import RunDirectory


class SettingsRepository(SettingsRepositoryInterface):
    """settings.json in the folder RunDirectory resolves, see .claude/recipes/settings.md.

    The application is the only writer, so the parsed file is kept in memory: fetch_one
    is called inside the comparison and sorting loops, and answers from there without
    copying every other setting on the way.
    """

    FILE_NAME = "settings.json"

    def __init__(self, run_directory: RunDirectory):
        self.run_directory = run_directory
        self.cached_settings = None

    def fetch_all(self) -> dict:
        return dict(self.__settings())

    def fetch_one(self, name: str):
        return self.__settings()[name]

    def fetch_type_mapping(self) -> dict:
        return Settings.default_type_mapping

    def save_all(self, user_settings: dict):
        self.cached_settings = dict(user_settings)

        with open(self.__file(), "w") as json_user_settings_file:
            json_user_settings_file.write(json_dumps(user_settings, indent=4))

    def save_one(self, name: str, value):
        user_settings = self.fetch_all()
        user_settings[name] = value
        self.save_all(user_settings)

    def __settings(self) -> dict:
        if self.cached_settings is None:
            self.__load()

        return self.cached_settings

    def __load(self):
        """A file that is not there yet is written with the defaults."""
        try:
            with open(self.__file()) as json_user_settings_file:
                user_settings = json_load(json_user_settings_file)
        except FileNotFoundError:
            self.save_all(self.__with_defaults({}))
            return

        self.cached_settings = self.__with_defaults(self.__migrate(user_settings))

    def __file(self) -> str:
        return os_path.join(self.run_directory.path(), self.FILE_NAME)

    @staticmethod
    def __migrate(user_settings: dict) -> dict:
        """Bring settings written by an older version up to the current shape."""
        migrated = {
            name: value
            for name, value in user_settings.items()
            if name not in Settings.legacy_theme_colors
        }

        for legacy_name, current_name in Settings.renamed_user_settings.items():
            if legacy_name in migrated:
                migrated[current_name] = migrated.pop(legacy_name)

        for name in Settings.folder_list_user_settings:
            if isinstance(migrated.get(name), str):
                migrated[name] = [migrated[name]]

        legacy_theme = {
            color_name: user_settings[legacy_name]
            for legacy_name, color_name in Settings.legacy_theme_colors.items()
            if legacy_name in user_settings
        }

        if legacy_theme and "theme" not in migrated:
            migrated["theme"] = legacy_theme

        return migrated

    @staticmethod
    def __with_defaults(user_settings: dict) -> dict:
        settings = {**Settings.default_user_settings, **user_settings}
        settings["theme"] = Theme(settings.get("theme")).as_dict()
        return settings
