from src.application.service.DesktopIdentity import DesktopIdentity
from src.application.service.EventManager import EventManager
from src.application.service.FontProvider import FontProvider
from src.application.service.IconProvider import IconProvider
from src.application.service.SMSRenderer import SMSRenderer
from src.application.service.TaglineProvider import TaglineProvider
from src.application.service.TaskRunner import TaskRunner
from src.application.service.ThemeProvider import ThemeProvider
from src.application.service.UpdatePrompt import UpdatePrompt
from src.application.view.AppearanceView import AppearanceView
from src.application.view.ClaudeView import ClaudeView
from src.application.view.ConsoleView import ConsoleView
from src.application.view.MemoryView import MemoryView
from src.application.view.OldFilesView import OldFilesView
from src.application.view.RemoveDuplicatesView import RemoveDuplicatesView
from src.application.view.RemoveEmptyFilesView import RemoveEmptyFilesView
from src.application.view.RemoveEmptyFoldersView import RemoveEmptyFoldersView
from src.application.view.SettingsView import SettingsView
from src.application.view.SoftwareUpdatesView import SoftwareUpdatesView
from src.application.view.SortFilesView import SortFilesView
from src.application.view.StaleDependenciesView import StaleDependenciesView
from src.application.view.UnusedSoftwareView import UnusedSoftwareView

from src.domain.service.assist.AskClaude import AskClaude
from src.domain.service.assist.FolderSortTools import FolderSortTools
from src.domain.service.assist.MemoryTools import MemoryTools
from src.domain.service.assist.SpaceTools import SpaceTools
from src.domain.service.compare.CompareBinary import CompareBinary
from src.domain.service.compare.CompareFileName import CompareFileName
from src.domain.service.folder.CheckFolder import CheckFolder
from src.domain.service.kill.KillProcess import KillProcess
from src.domain.service.list.ListDuplicate import ListDuplicate
from src.domain.service.list.ListIdleProcess import ListIdleProcess
from src.domain.service.list.ListOldFiles import ListOldFiles
from src.domain.service.list.ListSoftwareUpdate import ListSoftwareUpdate
from src.domain.service.list.ListStaleDependency import ListStaleDependency
from src.domain.service.list.ListUnusedSoftware import ListUnusedSoftware
from src.domain.service.remove.RemoveDuplicate import RemoveDuplicate
from src.domain.service.remove.RemoveEmptyFile import RemoveEmptyFile
from src.domain.service.remove.RemoveEmptyFolder import RemoveEmptyFolder
from src.domain.service.remove.RemoveOldFile import RemoveOldFile
from src.domain.service.remove.RemoveSoftware import RemoveSoftware
from src.domain.service.remove.RemoveStaleDependency import RemoveStaleDependency
from src.domain.service.sort.PlanSort import PlanSort
from src.domain.service.sort.ResolveCategory import ResolveCategory
from src.domain.service.sort.ResolveDestinationPath import ResolveDestinationPath
from src.domain.service.sort.ResolvePictureSize import ResolvePictureSize
from src.domain.service.sort.SortFile import SortFile
from src.domain.service.update.ApplyUpdate import ApplyUpdate
from src.domain.service.update.CheckForUpdate import CheckForUpdate
from src.domain.service.update.UpdateSoftware import UpdateSoftware

from src.infrastructure.logger.LogFileLogger import LogFileLogger
from src.infrastructure.repository.ClaudeRepository import ClaudeRepository
from src.infrastructure.repository.FileInfoRepository import FileInfoRepository
from src.infrastructure.repository.FileSystemRepository import FileSystemRepository
from src.infrastructure.repository.GitHubReleaseRepository import GitHubReleaseRepository
from src.infrastructure.repository.ImageRepository import ImageRepository
from src.infrastructure.repository.InstallationRepository import InstallationRepository
from src.infrastructure.repository.InstalledSoftwareRepository import InstalledSoftwareRepository
from src.infrastructure.repository.ProcessRepository import ProcessRepository
from src.infrastructure.repository.SettingsRepository import SettingsRepository
from src.infrastructure.repository.SoftwareUpdateRepository import SoftwareUpdateRepository
from src.infrastructure.repository.StaleDependencyRepository import StaleDependencyRepository
from src.infrastructure.repository.TmpStorageRepository import TmpStorageRepository
from src.infrastructure.RunDirectory import RunDirectory

from pysman.service_manager import ServiceManager
from src.manager.ViewManager import ViewManager


class SortMyShit:
    services = [
        DesktopIdentity,
        EventManager,
        TaskRunner,
        SettingsRepository,
        FileInfoRepository,
        FileSystemRepository,
        ImageRepository,
        ProcessRepository,
        TmpStorageRepository,
        GitHubReleaseRepository,
        InstallationRepository,
        LogFileLogger,
        ThemeProvider,
        IconProvider,
        FontProvider,
        TaglineProvider,
        CompareFileName,
        CompareBinary,
        CheckFolder,
        ResolveCategory,
        ResolvePictureSize,
        ResolveDestinationPath,
        PlanSort,
        SortFile,
        ListDuplicate,
        ListOldFiles,
        InstalledSoftwareRepository,
        ListUnusedSoftware,
        RemoveSoftware,
        StaleDependencyRepository,
        ListStaleDependency,
        RemoveStaleDependency,
        SoftwareUpdateRepository,
        ListSoftwareUpdate,
        UpdateSoftware,
        ListIdleProcess,
        KillProcess,
        RemoveEmptyFolder,
        RemoveEmptyFile,
        RemoveDuplicate,
        RemoveOldFile,
        ClaudeRepository,
        MemoryTools,
        SpaceTools,
        FolderSortTools,
        AskClaude,
        CheckForUpdate,
        ApplyUpdate,
        UpdatePrompt,
        SMSRenderer,
    ]

    aliases = {
        "SettingsRepositoryInterface": SettingsRepository,
        "FileInfoRepositoryInterface": FileInfoRepository,
        "FileSystemRepositoryInterface": FileSystemRepository,
        "TmpStorageRepositoryInterface": TmpStorageRepository,
        "EventManagerInterface": EventManager,
        "CancellationInterface": TaskRunner,
        "ReleaseRepositoryInterface": GitHubReleaseRepository,
        "InstallationRepositoryInterface": InstallationRepository,
        "InstalledSoftwareRepositoryInterface": InstalledSoftwareRepository,
        "ImageRepositoryInterface": ImageRepository,
        "ProcessRepositoryInterface": ProcessRepository,
        "SoftwareUpdateRepositoryInterface": SoftwareUpdateRepository,
        "StaleDependencyRepositoryInterface": StaleDependencyRepository,
        "AssistantRepositoryInterface": ClaudeRepository,
    }

    views = {
        "sort_files": SortFilesView,
        "remove_duplicates": RemoveDuplicatesView,
        "remove_empty_files": RemoveEmptyFilesView,
        "remove_empty_folders": RemoveEmptyFoldersView,
        "old_files": OldFilesView,
        "unused_software": UnusedSoftwareView,
        "stale_dependencies": StaleDependenciesView,
        "software_updates": SoftwareUpdatesView,
        "memory": MemoryView,
        "claude": ClaudeView,
        "console": ConsoleView,
        "settings": SettingsView,
        "appearance": AppearanceView,
    }

    def main():
        service_manager = ServiceManager()
        view_manager = ViewManager()
        view_manager.set_service_manager(service_manager)

        service_manager.register_aliases(SortMyShit.aliases)
        service_manager.autoload_services(SortMyShit.services)
        service_manager.get_service("SettingsRepository").runDir = RunDirectory.resolve()
        service_manager.get_service("LogFileLogger").activate_logging()

        root = service_manager.get_service("DesktopIdentity").window()

        view_manager.set_views(SortMyShit.views)

        service_manager.get_service("SMSRenderer").render(root, view_manager)

        root.mainloop()


if __name__ == "__main__":
    SortMyShit.main()
