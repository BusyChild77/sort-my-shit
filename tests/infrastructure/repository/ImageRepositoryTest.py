from pathlib import Path
from shutil import rmtree
from struct import pack
from unittest import TestCase

from src.infrastructure.repository.ImageRepository import ImageRepository


class ImageRepositoryTest(TestCase):
    def setUp(self):
        self.root_folder = Path().resolve() / "tests/infrastructure/repository/ImageRepositoryTest"
        rmtree(self.root_folder, ignore_errors=True)
        self.root_folder.mkdir(parents=True)

        self.image_repository = ImageRepository()

    def tearDown(self):
        rmtree(self.root_folder, ignore_errors=True)

    def test_given_a_png_when_reading_its_size_then_the_header_gives_it(self):
        header = b"\x89PNG\r\n\x1a\n" + pack(">I", 13) + b"IHDR" + pack(">II", 640, 480) + b"\x08\x06\x00\x00\x00"

        self.assertEqual(self.__dimensions("picture.png", header + b"\x00" * 4), (640, 480))

    def test_given_a_gif_when_reading_its_size_then_the_header_gives_it(self):
        self.assertEqual(self.__dimensions("anim.gif", b"GIF89a" + pack("<HH", 32, 16) + b"\x00" * 8), (32, 16))

    def test_given_a_top_down_bmp_when_reading_its_size_then_its_negative_height_is_read_as_a_height(self):
        header = b"BM" + pack("<IHHI", 0, 0, 0, 54) + pack("<IiiHH", 40, 300, -200, 1, 24)

        self.assertEqual(self.__dimensions("scan.bmp", header + b"\x00" * 24), (300, 200))

    def test_given_an_old_os2_bmp_when_reading_its_size_then_its_short_header_is_read(self):
        header = b"BM" + pack("<IHHI", 0, 0, 0, 26) + pack("<IHHHH", 12, 64, 48, 1, 24)

        self.assertEqual(self.__dimensions("old.bmp", header), (64, 48))

    def test_given_each_kind_of_webp_when_reading_its_size_then_each_header_gives_it(self):
        lossy = b"VP8 " + pack("<I", 0) + b"\x00\x00\x00" + b"\x9d\x01\x2a" + pack("<HH", 800, 600)
        lossless = b"VP8L" + pack("<I", 0) + b"\x2f" + pack("<I", (800 - 1) | ((600 - 1) << 14))
        extended = b"VP8X" + pack("<I", 10) + b"\x00" * 4 + (800 - 1).to_bytes(3, "little") + (600 - 1).to_bytes(3, "little")

        for name, chunk in (("lossy.webp", lossy), ("lossless.webp", lossless), ("extended.webp", extended)):
            with self.subTest(name=name):
                self.assertEqual(self.__dimensions(name, b"RIFF" + pack("<I", 100) + b"WEBP" + chunk + b"\x00" * 8), (800, 600))

    def test_given_an_ico_holding_several_sizes_when_reading_its_size_then_the_largest_is_given(self):
        """A side written as 0 is 256."""
        entries = pack("<BBBBHHII", 16, 16, 0, 0, 1, 32, 0, 0) + pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, 0, 0)

        self.assertEqual(self.__dimensions("app.ico", b"\x00\x00\x01\x00" + pack("<H", 2) + entries), (256, 256))

    def test_given_a_jpeg_with_metadata_before_its_frame_when_reading_its_size_then_the_frame_gives_it(self):
        exif = b"\xff\xe1" + pack(">H", 2 + 1000) + b"x" * 1000
        frame = b"\xff\xc2" + pack(">H", 17) + b"\x08" + pack(">HH", 1080, 1920) + b"\x03" + b"\x00" * 9

        self.assertEqual(self.__dimensions("photo.jpg", b"\xff\xd8" + exif + b"\xff\xff" + frame + b"\xff\xd9"), (1920, 1080))

    def test_given_a_jpeg_cut_off_before_its_frame_when_reading_its_size_then_there_is_none(self):
        self.assertIsNone(self.__dimensions("cut.jpg", b"\xff\xd8\xff\xe1" + pack(">H", 2000) + b"x" * 10))

    def test_given_formats_it_does_not_read_when_reading_their_size_then_there_is_none(self):
        self.assertIsNone(self.__dimensions("drawing.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>"))
        self.assertIsNone(self.__dimensions("empty.png", b""))
        self.assertIsNone(self.image_repository.fetch_dimensions(str(self.root_folder / "gone.png")))

    def test_given_a_header_claiming_a_zero_side_when_reading_its_size_then_there_is_none(self):
        self.assertIsNone(self.__dimensions("zero.gif", b"GIF89a" + pack("<HH", 0, 16) + b"\x00" * 8))

    def __dimensions(self, name: str, content: bytes):
        path = self.root_folder / name
        path.write_bytes(content)
        return self.image_repository.fetch_dimensions(str(path))
