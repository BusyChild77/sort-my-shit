from time import monotonic, sleep

from src.domain.entity.RunningProcess import RunningProcess
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.ProcessRepositoryInterface import ProcessRepositoryInterface
from src.domain.task.CancellationInterface import CancellationInterface


class ListIdleProcess:
    """The processes of this user that did nothing while they were watched, most memory
    first, see .claude/recipes/domain-layer.md:150.

    PROTECTED_NAMES are what a desktop session stands on: ending one logs the user out,
    takes the sound or the windows with it, or is refused anyway. They are compared in
    lower case, since Windows and macOS do not agree on how to write them.
    """

    SAMPLE_SECONDS = 3.0
    POLL_SECONDS = 0.1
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
        cancellation: CancellationInterface,
    ):
        self.event_manager = event_manager
        self.process_repository = process_repository
        self.cancellation = cancellation

    def list_idle_processes(self) -> list[RunningProcess]:
        self.event_manager.trigger("status", f"Watching the running processes for {self.SAMPLE_SECONDS:.0f} seconds")

        before = {process.pid: process for process in self.process_repository.fetch_all()}

        if not self.__watched():
            self.event_manager.trigger("status", "Analysis cancelled")
            return []

        after = self.process_repository.fetch_all()
        spared = self.__own_lineage(after)
        user = self.process_repository.current_user()

        idle = [
            process for process in after
            if process.pid not in spared and self.__is_idle(process, before.get(process.pid), user)
        ]
        idle.sort(key=lambda process: process.memory, reverse=True)

        megabytes = sum(process.memory for process in idle) / self.BYTES_PER_MEGABYTE
        self.event_manager.trigger("status", f"Done. {len(idle)} idle process(es) holding {megabytes:.0f} MB.")

        return idle

    def __watched(self) -> bool:
        """False when cancelled while watching."""
        deadline = monotonic() + self.SAMPLE_SECONDS

        while monotonic() < deadline:
            if self.cancellation.is_cancelled():
                return False

            sleep(self.POLL_SECONDS)

        return not self.cancellation.is_cancelled()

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

    def __is_idle(self, process: RunningProcess, earlier: RunningProcess | None, user: str) -> bool:
        """A process first seen during the watch, or one whose pid was handed to another
        process meanwhile, was not watched for the whole of it."""
        return (
            earlier is not None
            and earlier.created == process.created
            and earlier.cpu_time == process.cpu_time
            and process.username == user
            and process.memory > 0
            and process.name.lower() not in self.PROTECTED_NAMES
        )
