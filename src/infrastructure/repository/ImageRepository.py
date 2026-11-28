from struct import error as StructError, unpack

from src.domain.repository.ImageRepositoryInterface import ImageRepositoryInterface


class ImageRepository(ImageRepositoryInterface):
    """Width and height read from a picture's header, for PNG, GIF, BMP, WebP, ICO and
    JPEG. No image library is bundled for six headers at fixed places; JPEG keeps its
    size in a frame segment wherever the encoder put it, so its segments are walked,
    each skipped without being read. Anything else -- SVG, HEIC, TIFF -- has no size here.
    """

    HEADER_LENGTH = 512
    JPEG_START = b"\xff\xd8"
    JPEG_FRAME_MARKERS = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
    JPEG_STANDALONE_MARKERS = frozenset(range(0xD0, 0xD8)) | {0x01, 0xD8}
    JPEG_MAX_SEGMENTS = 1000

    def fetch_dimensions(self, file_path: str) -> tuple[int, int] | None:
        try:
            with open(file_path, "rb") as image:
                header = image.read(self.HEADER_LENGTH)

                if header.startswith(self.JPEG_START):
                    image.seek(len(self.JPEG_START))
                    dimensions = self.__jpeg(image)
                else:
                    dimensions = self.__from_header(header)
        except (OSError, StructError, ValueError):
            return None

        if dimensions is None or dimensions[0] <= 0 or dimensions[1] <= 0:
            return None

        return dimensions

    def __from_header(self, header: bytes) -> tuple[int, int] | None:
        if header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR":
            return unpack(">II", header[16:24])

        if header[:6] in (b"GIF87a", b"GIF89a"):
            return unpack("<HH", header[6:10])

        if header.startswith(b"BM"):
            return self.__bmp(header)

        if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
            return self.__webp(header)

        if header.startswith(b"\x00\x00\x01\x00"):
            return self.__ico(header)

        return None

    @staticmethod
    def __bmp(header: bytes) -> tuple[int, int]:
        """The old OS/2 header is 12 bytes long and holds the size on 16 bits. A
        positive height is a picture stored bottom up, a negative one top down."""
        if unpack("<I", header[14:18])[0] == 12:
            return unpack("<HH", header[18:22])

        width, height = unpack("<ii", header[18:26])
        return width, abs(height)

    @staticmethod
    def __webp(header: bytes) -> tuple[int, int] | None:
        chunk = header[12:16]

        if chunk == b"VP8 ":
            width, height = unpack("<HH", header[26:30])
            return width & 0x3FFF, height & 0x3FFF

        if chunk == b"VP8L":
            bits = unpack("<I", header[21:25])[0]
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1

        if chunk == b"VP8X":
            return (
                int.from_bytes(header[24:27], "little") + 1,
                int.from_bytes(header[27:30], "little") + 1,
            )

        return None

    @staticmethod
    def __ico(header: bytes) -> tuple[int, int] | None:
        """The largest of the pictures the file holds. A side written as 0 is 256."""
        count = unpack("<H", header[4:6])[0]
        sizes = []

        for entry in range(count):
            offset = 6 + 16 * entry
            if offset + 2 > len(header):
                break

            sizes.append((header[offset] or 256, header[offset + 1] or 256))

        return max(sizes, key=lambda size: size[0] * size[1], default=None)

    def __jpeg(self, image) -> tuple[int, int] | None:
        """Walk the segments until a frame header, which holds the height then the
        width. The scan starting first means there is none."""
        for _ in range(self.JPEG_MAX_SEGMENTS):
            marker = self.__next_jpeg_marker(image)

            if marker is None or marker in (0xD9, 0xDA):
                return None

            if marker in self.JPEG_STANDALONE_MARKERS:
                continue

            length = unpack(">H", image.read(2))[0]

            if marker in self.JPEG_FRAME_MARKERS:
                height, width = unpack(">xHH", image.read(5))
                return width, height

            image.seek(length - 2, 1)

        return None

    @staticmethod
    def __next_jpeg_marker(image) -> int | None:
        """Any number of 0xFF fill bytes may sit before a marker."""
        byte = image.read(1)
        if byte != b"\xff":
            return None

        while byte == b"\xff":
            byte = image.read(1)

        return byte[0] if byte else None
