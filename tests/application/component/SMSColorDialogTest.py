from unittest import TestCase

from src.application.component.SMSColorDialog import SMSColorDialog
from src.domain.entity.Theme import Theme


class SMSColorDialogTest(TestCase):
    def test_given_the_palette_when_reading_it_then_each_lightness_and_the_greys_have_a_full_row(self):
        palette = SMSColorDialog.palette()

        self.assertEqual(len(palette), len(SMSColorDialog.LIGHTNESSES) + 1)
        self.assertTrue(all(len(row) == SMSColorDialog.HUES for row in palette))

    def test_given_the_palette_when_reading_it_then_every_swatch_is_a_color_a_theme_accepts(self):
        """A swatch Theme turned down would be saved and then silently ignored."""
        self.assertTrue(all(Theme.is_valid(color) for row in SMSColorDialog.palette() for color in row))

    def test_given_the_greys_when_reading_them_then_they_run_from_white_to_black(self):
        greys = SMSColorDialog.palette()[-1]

        self.assertEqual((greys[0], greys[-1]), ("#FFFFFF", "#000000"))
