from subprocess import CompletedProcess
from unittest import TestCase
from unittest.mock import Mock, patch

from src.domain.entity.InstalledSoftware import InstalledSoftware
from src.infrastructure.software.LastAccess import LastAccess
from src.infrastructure.software.RpmCatalog import RpmCatalog


class RpmCatalogTest(TestCase):
    def setUp(self):
        self.last_access = Mock(LastAccess)
        self.catalog = RpmCatalog(self.last_access)

    def test_given_packages_and_their_files_when_listing_then_each_package_is_listed_once(self):
        self.__given_rpm_answers("gimp\t/usr/bin/gimp\ngimp\t/usr/lib64/libgimp.so.2\nbash\t/usr/bin/bash\n")

        installed = self.catalog.fetch_all()

        self.assertEqual(
            [(software.name, software.kind) for software in installed],
            [("bash", InstalledSoftware.PACKAGE), ("gimp", InstalledSoftware.PACKAGE)],
        )

    def test_given_a_listed_package_when_dating_it_then_its_files_are_read_without_asking_rpm_again(self):
        run = self.__given_rpm_answers("gimp\t/usr/bin/gimp\ngimp\t/usr/lib64/libgimp.so.2\n")
        self.last_access.latest.return_value = 1000
        gimp = self.catalog.fetch_all()[0]

        self.assertEqual(self.catalog.fetch_last_used(gimp), 1000)
        self.last_access.latest.assert_called_once_with(["/usr/bin/gimp", "/usr/lib64/libgimp.so.2"])
        run.assert_called_once()

    def __given_rpm_answers(self, stdout: str) -> Mock:
        run = patch(
            "src.infrastructure.software.RpmCatalog.run",
            return_value=CompletedProcess(RpmCatalog.QUERY, 0, stdout=stdout, stderr=""),
        ).start()
        self.addCleanup(patch.stopall)
        return run
