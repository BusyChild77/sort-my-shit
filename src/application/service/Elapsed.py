class Elapsed:
    """How long ago a moment was, the way a person would say it: in the largest whole
    unit, days, months or years. Written beside the date, which carries the rest."""

    SECONDS_PER_DAY = 24 * 60 * 60
    DAYS_PER_MONTH = 30
    DAYS_PER_YEAR = 365

    @classmethod
    def since(cls, timestamp: float, now: float) -> str:
        days = int((now - timestamp) // cls.SECONDS_PER_DAY)

        if days < 1:
            return "today"

        if days < cls.DAYS_PER_MONTH:
            return cls.__ago(days, "day")

        if days < cls.DAYS_PER_YEAR:
            return cls.__ago(days // cls.DAYS_PER_MONTH, "month")

        return cls.__ago(days // cls.DAYS_PER_YEAR, "year")

    @staticmethod
    def __ago(count: int, unit: str) -> str:
        return f"{count} {unit}{'' if count == 1 else 's'} ago"
