from unittest import TestLoader, TestSuite, TextTestRunner

from tests.MainTest import MainTest
from tests.application.component.SMSColorDialogTest import SMSColorDialogTest
from tests.application.component.SMSEntryTest import SMSEntryTest
from tests.application.component.SMSFolderListTest import SMSFolderListTest
from tests.application.service.ByteSizeTest import ByteSizeTest
from tests.application.service.DesktopIdentityTest import DesktopIdentityTest
from tests.application.service.DonationTest import DonationTest
from tests.application.service.ElapsedTest import ElapsedTest
from tests.application.service.EventBridgeTest import EventBridgeTest
from tests.application.service.FontProviderTest import FontProviderTest
from tests.application.service.IconProviderTest import IconProviderTest
from tests.application.service.IdleWatchTest import IdleWatchTest
from tests.application.service.MainThreadTest import MainThreadTest
from tests.application.service.OtherProjectTest import OtherProjectTest
from tests.application.service.PaginationTest import PaginationTest
from tests.application.service.RatingPromptTest import RatingPromptTest
from tests.application.service.ShortcutTest import ShortcutTest
from tests.application.service.TaglineProviderTest import TaglineProviderTest
from tests.application.service.TaskRunnerTest import TaskRunnerTest
from tests.application.service.TypographyTest import TypographyTest
from tests.application.service.WorkerConfirmationTest import WorkerConfirmationTest
from tests.domain.entity.SettingsTest import SettingsTest
from tests.domain.entity.ThemeTest import ThemeTest
from tests.domain.entity.VersionTest import VersionTest
from tests.domain.service.ApplyUpdateTest import ApplyUpdateTest
from tests.domain.service.AskClaudeTest import AskClaudeTest
from tests.domain.service.CheckFolderTest import CheckFolderTest
from tests.domain.service.CheckForUpdateTest import CheckForUpdateTest
from tests.domain.service.CompareBinaryTest import CompareBinaryTest
from tests.domain.service.CompareFileNameTest import CompareFileNameTest
from tests.domain.service.FolderSortToolsTest import FolderSortToolsTest
from tests.domain.service.KillProcessTest import KillProcessTest
from tests.domain.service.ListDuplicateTest import ListDuplicateTest
from tests.domain.service.ListIdleProcessTest import ListIdleProcessTest
from tests.domain.service.ListOldFilesTest import ListOldFilesTest
from tests.domain.service.ListUnusedSoftwareTest import ListUnusedSoftwareTest
from tests.domain.service.MemoryToolsTest import MemoryToolsTest
from tests.domain.service.PlanSortTest import PlanSortTest
from tests.domain.service.RemoveDuplicateTest import RemoveDuplicateTest
from tests.domain.service.RemoveEmptyFileTest import RemoveEmptyFileTest
from tests.domain.service.RemoveEmptyFolderTest import RemoveEmptyFolderTest
from tests.domain.service.RemoveOldFileTest import RemoveOldFileTest
from tests.domain.service.RemoveSoftwareTest import RemoveSoftwareTest
from tests.domain.service.RemoveStaleDependencyTest import RemoveStaleDependencyTest
from tests.domain.service.ResolveCategoryTest import ResolveCategoryTest
from tests.domain.service.ResolvePictureSizeTest import ResolvePictureSizeTest
from tests.domain.service.RunPerSourceTest import RunPerSourceTest
from tests.domain.service.ScheduleRatingTest import ScheduleRatingTest
from tests.domain.service.SortFileTest import SortFileTest
from tests.domain.service.SpaceToolsTest import SpaceToolsTest
from tests.domain.service.ToolArgumentsTest import ToolArgumentsTest
from tests.domain.service.UpdateSoftwareTest import UpdateSoftwareTest
from tests.domain.service.WatchProcessTest import WatchProcessTest
from tests.infrastructure.logger.LogFileLoggerTest import LogFileLoggerTest
from tests.infrastructure.repository.ClaudeRepositoryTest import ClaudeRepositoryTest
from tests.infrastructure.repository.FileInfoRepositoryTest import FileInfoRepositoryTest
from tests.infrastructure.repository.FileSystemRepositoryTest import FileSystemRepositoryTest
from tests.infrastructure.repository.ImageRepositoryTest import ImageRepositoryTest
from tests.infrastructure.repository.InstalledSoftwareRepositoryTest import InstalledSoftwareRepositoryTest
from tests.infrastructure.repository.ProcessRepositoryTest import ProcessRepositoryTest
from tests.infrastructure.repository.ProcessSightingRepositoryTest import ProcessSightingRepositoryTest
from tests.infrastructure.repository.SettingsRepositoryTest import SettingsRepositoryTest
from tests.infrastructure.repository.SoftwareUpdateRepositoryTest import SoftwareUpdateRepositoryTest
from tests.infrastructure.repository.StaleDependencyRepositoryTest import StaleDependencyRepositoryTest
from tests.infrastructure.repository.TmpStorageRepositoryTest import TmpStorageRepositoryTest
from tests.infrastructure.RunDirectoryTest import RunDirectoryTest
from tests.infrastructure.software.CommandRunnerTest import CommandRunnerTest
from tests.infrastructure.software.DpkgCatalogTest import DpkgCatalogTest
from tests.infrastructure.software.FlatpakCatalogTest import FlatpakCatalogTest
from tests.infrastructure.software.HomebrewCatalogTest import HomebrewCatalogTest
from tests.infrastructure.software.LastAccessTest import LastAccessTest
from tests.infrastructure.software.MacApplicationCatalogTest import MacApplicationCatalogTest
from tests.infrastructure.software.PacmanCatalogTest import PacmanCatalogTest
from tests.infrastructure.software.RpmCatalogTest import RpmCatalogTest
from tests.infrastructure.software.stale.AptAutoremoveTest import AptAutoremoveTest
from tests.infrastructure.software.stale.DnfUnneededTest import DnfUnneededTest
from tests.infrastructure.software.stale.HomebrewAutoremoveTest import HomebrewAutoremoveTest
from tests.infrastructure.software.stale.PacmanOrphansTest import PacmanOrphansTest
from tests.infrastructure.software.stale.SnapUnusedDependenciesTest import SnapUnusedDependenciesTest
from tests.infrastructure.software.update.AptUpdatesTest import AptUpdatesTest
from tests.infrastructure.software.update.DnfUpdatesTest import DnfUpdatesTest
from tests.infrastructure.software.update.FlatpakUpdatesTest import FlatpakUpdatesTest
from tests.infrastructure.software.update.HomebrewUpdatesTest import HomebrewUpdatesTest
from tests.infrastructure.software.update.NpmUpdatesTest import NpmUpdatesTest
from tests.infrastructure.software.update.PacmanUpdatesTest import PacmanUpdatesTest
from tests.infrastructure.software.update.PipUpdatesTest import PipUpdatesTest
from tests.infrastructure.software.update.SnapUpdatesTest import SnapUpdatesTest
from tests.infrastructure.software.update.WingetUpdatesTest import WingetUpdatesTest
from tests.infrastructure.software.update.YarnUpdatesTest import YarnUpdatesTest
from tests.manager.ViewManagerTest import ViewManagerTest
from tests.infrastructure.software.WindowsApplicationCatalogTest import WindowsApplicationCatalogTest
from tests.infrastructure.software.WindowsUserAssistTest import WindowsUserAssistTest

test_cases = [
    MainTest,
    SMSColorDialogTest,
    SMSEntryTest,
    SMSFolderListTest,
    ByteSizeTest,
    DesktopIdentityTest,
    DonationTest,
    ElapsedTest,
    EventBridgeTest,
    FontProviderTest,
    IconProviderTest,
    IdleWatchTest,
    MainThreadTest,
    OtherProjectTest,
    PaginationTest,
    RatingPromptTest,
    ShortcutTest,
    TaglineProviderTest,
    TaskRunnerTest,
    TypographyTest,
    WorkerConfirmationTest,
    SettingsTest,
    ThemeTest,
    VersionTest,
    ApplyUpdateTest,
    AskClaudeTest,
    CheckFolderTest,
    CheckForUpdateTest,
    CompareBinaryTest,
    CompareFileNameTest,
    FolderSortToolsTest,
    KillProcessTest,
    ListDuplicateTest,
    ListIdleProcessTest,
    ListOldFilesTest,
    ListUnusedSoftwareTest,
    MemoryToolsTest,
    PlanSortTest,
    RemoveDuplicateTest,
    RemoveEmptyFileTest,
    RemoveEmptyFolderTest,
    RemoveOldFileTest,
    RemoveSoftwareTest,
    RemoveStaleDependencyTest,
    ResolveCategoryTest,
    ResolvePictureSizeTest,
    RunPerSourceTest,
    ScheduleRatingTest,
    SortFileTest,
    SpaceToolsTest,
    ToolArgumentsTest,
    UpdateSoftwareTest,
    WatchProcessTest,
    LogFileLoggerTest,
    ClaudeRepositoryTest,
    FileInfoRepositoryTest,
    FileSystemRepositoryTest,
    ImageRepositoryTest,
    InstalledSoftwareRepositoryTest,
    ProcessRepositoryTest,
    ProcessSightingRepositoryTest,
    SettingsRepositoryTest,
    SoftwareUpdateRepositoryTest,
    StaleDependencyRepositoryTest,
    TmpStorageRepositoryTest,
    RunDirectoryTest,
    CommandRunnerTest,
    DpkgCatalogTest,
    FlatpakCatalogTest,
    HomebrewCatalogTest,
    LastAccessTest,
    MacApplicationCatalogTest,
    PacmanCatalogTest,
    RpmCatalogTest,
    AptAutoremoveTest,
    DnfUnneededTest,
    HomebrewAutoremoveTest,
    PacmanOrphansTest,
    SnapUnusedDependenciesTest,
    AptUpdatesTest,
    DnfUpdatesTest,
    FlatpakUpdatesTest,
    HomebrewUpdatesTest,
    NpmUpdatesTest,
    PacmanUpdatesTest,
    PipUpdatesTest,
    SnapUpdatesTest,
    WingetUpdatesTest,
    YarnUpdatesTest,
    WindowsApplicationCatalogTest,
    WindowsUserAssistTest,
    ViewManagerTest,
]


def suite():
    loader = TestLoader()
    suite = TestSuite()

    for test_case in test_cases:
        suite.addTests(loader.loadTestsFromTestCase(test_case))

    return suite


if __name__ == '__main__':
    runner = TextTestRunner()
    runner.run(suite())
