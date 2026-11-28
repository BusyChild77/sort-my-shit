from threading import Thread

from src.application.component.SMSMessageDialog import SMSMessageDialog
from src.application.service.MainThread import MainThread
from src.application.service.ThemeProvider import ThemeProvider
from src.domain.entity.Version import Version
from src.domain.event.EventManagerInterface import EventManagerInterface
from src.domain.repository.InstallationRepositoryInterface import InstallationRepositoryInterface
from src.domain.repository.SettingsRepositoryInterface import SettingsRepositoryInterface
from src.domain.service.update.ApplyUpdate import ApplyUpdate
from src.domain.service.update.CheckForUpdate import CheckForUpdate


class UpdatePrompt:
    """Checks for a new version, and asks before installing it.

    Tk is single threaded and a network call is not instant, so the lookup and the
    download run in a worker and everything touching a widget is handed back through
    MainThread. Nothing is ever replaced without the user saying yes.
    """

    STARTUP_DELAY_IN_MS = 1500

    MESSAGES = {
        CheckForUpdate.UP_TO_DATE: "Up to date.",
        CheckForUpdate.UNREACHABLE: "Could not reach GitHub. Check your connection and try again.",
        CheckForUpdate.NOT_UPDATABLE: "Updates apply to the packaged app, not to a run from the sources.",
    }

    def __init__(
        self,
        check_for_update: CheckForUpdate,
        apply_update: ApplyUpdate,
        installation_repository: InstallationRepositoryInterface,
        settings_repository: SettingsRepositoryInterface,
        event_manager: EventManagerInterface,
        theme_provider: ThemeProvider,
        main_thread: MainThread,
    ):
        """The theme is read when a dialog opens rather than kept: it may have been
        changed since."""
        self.theme_provider = theme_provider
        self.check_for_update = check_for_update
        self.apply_update = apply_update
        self.installation_repository = installation_repository
        self.settings_repository = settings_repository
        self.event_manager = event_manager
        self.main_thread = main_thread
        self.busy = False

    def check_on_startup(self, widget):
        """The quiet check: it only ever speaks up when there is something to install."""
        if not self.settings_repository.fetch_one("check_for_updates_on_startup"):
            return

        widget.after(self.STARTUP_DELAY_IN_MS, lambda: self.check(widget))

    def check(self, widget, announce=None):
        """announce is called on the main thread with a line to display. Left out — the
        startup check — only an available update is worth interrupting for."""
        if self.busy:
            return

        self.busy = True
        self.__announce(announce, "Checking for updates...")

        Thread(target=lambda: self.__looked(widget, announce), daemon=True).start()

    def __looked(self, widget, announce):
        outcome, release = self.check_for_update.look()
        self.main_thread.call(self.__offer, widget, announce, outcome, release)

    def __offer(self, widget, announce, outcome, release):
        self.busy = False

        if outcome != CheckForUpdate.AVAILABLE:
            self.__announce(announce, self.__up_to_date_message(outcome))
            return

        self.__announce(announce, f"{release.version} is available.")

        if not SMSMessageDialog.ask(
            widget,
            self.theme_provider.get(),
            "Update available",
            f"{release.version} is available, you are running {Version.current()}.\n\nDownload and install it now?",
        ):
            return

        self.busy = True
        Thread(target=lambda: self.__applied(widget, announce, release), daemon=True).start()

    def __applied(self, widget, announce, release):
        """The failure is handed over as an argument: Python unbinds the name at the end
        of the except block."""
        try:
            outcome = self.apply_update.apply(release)
        except OSError as failure:
            self.main_thread.call(self.__failed, widget, announce, failure)
            return

        self.main_thread.call(self.__installed, widget, announce, outcome, release)

    def __installed(self, widget, announce, outcome, release):
        self.busy = False

        if outcome == ApplyUpdate.HANDED_OVER:
            self.__announce(announce, f"{release.version} downloaded.")
            SMSMessageDialog.inform(
                widget,
                self.theme_provider.get(),
                "Update downloaded",
                f"{release.version} has been downloaded and shown in Finder.\n\n"
                "Drag SortMyShit to your Applications folder to finish the update.",
            )
            return

        self.__announce(announce, f"Updated to {release.version}.")

        if SMSMessageDialog.ask(
            widget, self.theme_provider.get(), "Update installed", f"SortMyShit is now {release.version}.\n\nRestart to use it?"
        ):
            self.__restart(widget)

    def __restart(self, widget):
        """Windows spawns the new process and needs this one gone to release the file it
        just replaced; everywhere else execv takes the process over and never returns."""
        self.installation_repository.restart()
        widget.winfo_toplevel().destroy()

    def __failed(self, widget, announce, failure: OSError):
        self.busy = False
        self.__announce(announce, f"Update failed: {failure}")
        self.event_manager.trigger("output", f"Update failed: {failure}")
        SMSMessageDialog.inform(
            widget,
            self.theme_provider.get(),
            "Update failed",
            f"The update could not be installed.\n\n{failure}",
            SMSMessageDialog.ERROR,
        )

    def __up_to_date_message(self, outcome: str) -> str:
        if outcome == CheckForUpdate.UP_TO_DATE:
            return f"Up to date, running {Version.current()}."

        return self.MESSAGES[outcome]

    def __announce(self, announce, message: str):
        if announce is not None:
            announce(message)
