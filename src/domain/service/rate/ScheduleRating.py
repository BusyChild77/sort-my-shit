from random import randint

from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface


class ScheduleRating:
    """Decides which launch asks the user for a rating, see
    .claude/recipes/domain-layer.md under "Asking for a rating".

    A countdown of launches is drawn at random between MINIMUM_LAUNCHES and
    MAXIMUM_LAUNCHES and kept in the settings, so the question comes back at an interval
    nobody can predict and never on the first few runs. A launch that reaches zero asks,
    and the countdown stays at zero until the question has actually been put: a launch
    closed before it could be keeps it for the next one.
    """

    ASK = "ask_for_rating"
    COUNTDOWN = "launches_until_rating_prompt"

    MINIMUM_LAUNCHES = 5
    MAXIMUM_LAUNCHES = 15

    def __init__(self, settings_repository: SettingsRepositoryInterface):
        self.settings_repository = settings_repository

    def count_launch(self) -> bool:
        """Called once per launch; answers whether this one asks. A countdown that is
        missing or that a hand edited file turned into anything but a count is drawn
        again, rather than read as due."""
        if not self.settings_repository.fetch_one(self.ASK):
            return False

        remaining = self.settings_repository.fetch_one(self.COUNTDOWN)

        if not self.__is_count(remaining):
            remaining = self.__draw()

        remaining = max(remaining - 1, 0)
        self.settings_repository.save_one(self.COUNTDOWN, remaining)

        return remaining == 0

    def asked(self):
        """The question was put and the user answered later: the next one is a fresh
        draw away."""
        self.settings_repository.save_one(self.COUNTDOWN, self.__draw())

    def stop_asking(self):
        self.settings_repository.save_one(self.ASK, False)

    def __draw(self) -> int:
        return randint(self.MINIMUM_LAUNCHES, self.MAXIMUM_LAUNCHES)

    @staticmethod
    def __is_count(value) -> bool:
        """bool is an int to Python, and a ticked box is not a number of launches."""
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0
