class ByteSize:
    """A number of bytes the way a person reads it, in binary units, as memory meters
    count them."""

    UNITS = ("B", "KB", "MB", "GB", "TB")
    STEP = 1024

    @classmethod
    def readable(cls, size: int) -> str:
        value = float(size)

        for unit in cls.UNITS[:-1]:
            if value < cls.STEP:
                return f"{value:.0f} {unit}" if unit in ("B", "KB", "MB") else f"{value:.1f} {unit}"

            value /= cls.STEP

        return f"{value:.1f} {cls.UNITS[-1]}"
