from unittest import TestCase

from src.application.component.SMSFolderList import SMSFolderList


class SMSFolderListTest(TestCase):
    """A folder typed or pasted in is cleaned before it is added, and two spellings of
    one folder must not become two entries."""

    def test_given_a_folder_pasted_with_a_trailing_separator_when_cleaning_it_then_the_separator_goes(self):
        self.assertEqual(SMSFolderList.cleaned("  /home/user/Downloads//  "), "/home/user/Downloads")
        self.assertEqual(SMSFolderList.cleaned("\\\\nas\\photos\\"), "\\\\nas\\photos")

    def test_given_a_root_when_cleaning_it_then_it_stays_a_root(self):
        self.assertEqual(SMSFolderList.cleaned("/"), "/")

    def test_given_a_windows_drive_root_when_cleaning_it_then_it_keeps_the_separator_that_makes_it_one(self):
        """C: on its own is the folder C: was last left in, not the root of the drive."""
        self.assertEqual(SMSFolderList.cleaned("C:\\"), "C:\\")
        self.assertEqual(SMSFolderList.cleaned("D:/"), "D:/")
        self.assertEqual(SMSFolderList.cleaned("E:\\\\"), "E:\\")
