from unittest import TestCase

from src.infrastructure.repository.TmpStorageRepository import TmpStorageRepository


class TmpStorageRepositoryTest(TestCase):
    def test_given_two_repositories_when_one_saves_then_the_other_does_not_hold_it(self):
        """The storage used to be a class attribute, shared by every instance and every
        test that ever made one."""
        TmpStorageRepository().save_one("duplicate_matches", ["a match"])

        self.assertFalse(TmpStorageRepository().has("duplicate_matches"))

    def test_given_a_saved_analysis_when_fetching_it_then_it_is_handed_back(self):
        repository = TmpStorageRepository()
        repository.save_one("old_files", ["report.pdf"])

        self.assertEqual(repository.fetch_one("old_files"), ["report.pdf"])

    def test_given_nothing_saved_under_a_name_when_removing_it_then_nothing_fails(self):
        repository = TmpStorageRepository()

        repository.remove_one("empty_files")

        self.assertFalse(repository.has("empty_files"))
