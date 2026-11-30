from datetime import datetime
from math import ceil
from time import time

from src.domain.entity.ProcessSighting import ProcessSighting
from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.service.watch.WatchProcess import WatchProcess


class ListIdleProcess:
    """The processes of this user that have not run for IDLE_SECONDS or more, most memory
    first, see .claude/recipes/domain-layer.md:163.

    PROTECTED_NAMES are what a desktop session stands on: ending one logs the user out,
    takes the sound or the windows with it, or is refused anyway. They are compared in
    lower case, since Windows and macOS do not agree on how to write them.
    """

    IDLE_SECONDS = 60 * 60
    SECONDS_PER_MINUTE = 60
    BYTES_PER_MEGABYTE = 1024 * 1024

    PROTECTED_NAMES = frozenset({
        "systemd", "init", "dbus-daemon", "dbus-broker", "dbus-launch", "gnome-shell", "gnome-session-binary",
        "gnome-session", "gnome-keyring-daemon", "gsd-xsettings", "xorg", "xwayland", "mutter", "kwin_wayland",
        "kwin_x11", "plasmashell", "ksmserver", "kded5", "kded6", "pipewire", "pipewire-pulse", "wireplumber",
        "pulseaudio", "at-spi-bus-launcher", "at-spi2-registryd", "xdg-desktop-portal", "xdg-document-portal",
        "xdg-permission-store", "ibus-daemon", "ssh-agent", "gpg-agent", "polkit-gnome-authentication-agent-1",
        "polkit-kde-authentication-agent-1", "gdm-wayland-session", "gdm-x-session", "sddm", "lightdm",
        "explorer.exe", "dwm.exe", "csrss.exe", "winlogon.exe", "svchost.exe", "sihost.exe", "ctfmon.exe",
        "fontdrvhost.exe", "taskhostw.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
        "searchhost.exe", "textinputhost.exe", "lsass.exe", "services.exe",
        "launchd", "finder", "dock", "windowserver", "loginwindow", "systemuiserver", "controlcenter",
        "cfprefsd", "usernoted", "universalaccessd", "coreaudiod",
    })

    def __init__(
        self,
        event_manager: EventManagerInterface,
        process_repository: ProcessRepositoryInterface,
        watch_process: WatchProcess,
    ):
        self.event_manager = event_manager
        self.process_repository = process_repository
        self.watch_process = watch_process

    def list_idle_processes(self) -> list[RunningProcess]:
        """A process is idle when it has not run since an hour ago, and busy when it ran
        after that. One that ran some time either side of it, not watched closely enough
        to say which, is neither: it is counted and left out."""
        self.event_manager.trigger("status", "Looking at the running processes")

        processes, sightings = self.watch_process.look()
        candidates = self.__candidates(processes)
        an_hour_ago = time() - self.IDLE_SECONDS

        idle = [process for process in candidates if sightings[process.pid].quiet_since <= an_hour_ago]
        idle.sort(key=lambda process: process.memory, reverse=True)

        undecided = [
            sightings[process.pid] for process in candidates
            if sightings[process.pid].ran_after < an_hour_ago < sightings[process.pid].quiet_since
        ]

        megabytes = sum(process.memory for process in idle) / self.BYTES_PER_MEGABYTE
        self.event_manager.trigger(
            "status",
            f"Done. {len(idle)} process(es) idle for an hour or more, holding {megabytes:.0f} MB.{self.__undecided(undecided)}",
        )

        return idle

    def __candidates(self, processes: list[RunningProcess]) -> list[RunningProcess]:
        spared = self.__own_lineage(processes)
        user = self.process_repository.current_user()

        return [
            process for process in processes
            if process.pid not in spared
            and process.username == user
            and process.memory > 0
            and process.name.lower() not in self.PROTECTED_NAMES
        ]

    def __own_lineage(self, processes: list[RunningProcess]) -> set[int]:
        """This application and every process it was started from: ending the terminal
        or the launcher it runs under ends it too."""
        parents = {process.pid: process.parent_pid for process in processes}
        lineage = set()
        pid = self.process_repository.own_pid()

        while pid and pid not in lineage:
            lineage.add(pid)
            pid = parents.get(pid)

        return lineage

    def __undecided(self, sightings: list[ProcessSighting]) -> str:
        """Appended to the count, so a process the app has not watched for long enough
        is never left to read as a busy one. By the minute given, every one of them has
        been watched for the hour, as long as the app stayed open to look."""
        if not sightings:
            return ""

        decided = max(sighting.quiet_since for sighting in sightings) + self.IDLE_SECONDS
        minute = ceil(decided / self.SECONDS_PER_MINUTE) * self.SECONDS_PER_MINUTE

        return f" {len(sightings)} more may be: look again at {datetime.fromtimestamp(minute):%H:%M} with the app still open."
