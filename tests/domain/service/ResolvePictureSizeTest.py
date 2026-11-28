from unittest import TestCase

from src.domain.service.sort.ResolvePictureSize import ResolvePictureSize


class ResolvePictureSizeTest(TestCase):
    def setUp(self):
        self.resolver = ResolvePictureSize()

    def test_given_a_small_square_picture_when_resolving_then_it_is_an_icon(self):
        self.assertEqual(self.resolver.resolve(256, 256), ResolvePictureSize.ICONS)

    def test_given_a_small_picture_that_is_not_square_when_resolving_then_it_is_a_thumbnail(self):
        self.assertEqual(self.resolver.resolve(256, 144), ResolvePictureSize.THUMBNAILS)

    def test_given_a_square_picture_past_the_thumbnail_size_when_resolving_then_it_is_no_icon(self):
        self.assertEqual(self.resolver.resolve(512, 512), ResolvePictureSize.SMALL)

    def test_given_pictures_at_each_limit_when_resolving_then_the_limit_belongs_to_the_smaller_size(self):
        self.assertEqual(
            [self.resolver.resolve(width, 100) for width in (640, 641, 1280, 1281, 1920, 1921)],
            [
                ResolvePictureSize.SMALL, ResolvePictureSize.MEDIUM,
                ResolvePictureSize.MEDIUM, ResolvePictureSize.LARGE,
                ResolvePictureSize.LARGE, ResolvePictureSize.HD,
            ],
        )

    def test_given_a_portrait_picture_when_resolving_then_its_longest_side_decides(self):
        self.assertEqual(self.resolver.resolve(1080, 1920), ResolvePictureSize.LARGE)
