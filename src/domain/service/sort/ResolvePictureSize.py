class ResolvePictureSize:
    """Which size folder a picture belongs in, from its width and height in pixels.

    Up to THUMBNAIL_MAX_SIDE a picture is an icon when it is square and a thumbnail when
    it is not; past that, its longest side decides, up to HD for anything wider than a
    full HD screen.
    """

    ICONS = "icons"
    THUMBNAILS = "thumbnails"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    HD = "hd"

    THUMBNAIL_MAX_SIDE = 256
    MAX_SIDES = ((640, SMALL), (1280, MEDIUM), (1920, LARGE))

    def resolve(self, width: int, height: int) -> str:
        longest_side = max(width, height)

        if longest_side <= self.THUMBNAIL_MAX_SIDE:
            return self.ICONS if width == height else self.THUMBNAILS

        for max_side, size in self.MAX_SIDES:
            if longest_side <= max_side:
                return size

        return self.HD
