from unittest import TestCase

from src.application.service.ByteSize import ByteSize


class ByteSizeTest(TestCase):
    def test_given_sizes_of_every_magnitude_when_reading_them_then_each_is_written_in_its_own_unit(self):
        self.assertEqual(
            [ByteSize.readable(size) for size in (512, 2048, 300 * 1024 ** 2, int(1.5 * 1024 ** 3), 3 * 1024 ** 4)],
            ["512 B", "2 KB", "300 MB", "1.5 GB", "3.0 TB"],
        )
