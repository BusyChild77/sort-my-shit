# Installed software

**Software nothing can date is left out and counted, never listed as unused.** Not knowing
when something was last used is not the same as it never being used, and the screen is
read as a list of things to uninstall: putting an undated package on it invites removing
software that runs every day. `ListUnusedSoftware` therefore reports how many it could
not date on the status line, the same way a folder that did not answer is reported
rather than counted as clean.

## Layers

`ListUnusedSoftware` decides (the cutoff from `unused_software_age_days`, the order, the
counts) and asks `InstalledSoftwareRepositoryInterface` two questions: what is installed,
and when one piece of it was last used. It checks cancellation between two of them, since
dating a package is a walk over its files.

`InstalledSoftwareRepository` asks every catalog in `src/infrastructure/software/` whose
`is_available()` says yes, and hands each piece back to the catalog whose `SOURCE` listed
it. A catalog that fails costs what it would have listed and goes out on `output`. The
catalogs implement `SoftwareCatalogInterface`, which lives in infrastructure: the domain
has no say in how a package manager is read.

## Dating from access times

`LastAccess` reads the access time of the files that are **run or loaded** — anything
executable, and shared libraries — and ignores the rest. Running a program or loading a
library stamps its access time; a manual page, an icon or a font is read by whatever
indexes the disk and says nothing. A package with nothing that runs (fonts, documentation,
pure Python modules, whose compiled files are not in the package list) cannot be dated.
A symlink is followed: `gcc` ships its command as a link to the `gcc-13` binary, and runs
whenever that does.

Every error goes the safe way. Anything else that reads a binary — an upgrade unpacking
it, a virus scan — makes it look used, never unused. A volume mounted `noatime` freezes
access times, which would make everything look unused: that is the one wrong direction,
and a known gap: no stat tells a frozen access time from an old one. `relatime`, the default,
moves an access time at most once a day, well within a threshold counted in days.

## Per platform

- **Linux** — `DpkgCatalog` (one `.list` per package; `apt`'s `extended_states` marks
  dependencies), `RpmCatalog` (one `rpm` query for every package and file; rpm records
  no reason, so everything is a package), `PacmanCatalog` (`%REASON%` 1 is a dependency),
  `FlatpakCatalog` (applications, and runtimes as dependencies). Snaps are not listed:
  they run from read only squashfs images, which record no access time at all.
- **macOS** — `MacApplicationCatalog` (Spotlight's `kMDItemLastUsedDate`, or the
  access time of the bundle's executables when later), `HomebrewCatalog` (also on Linux;
  `installed_on_request` in each receipt tells a dependency apart).
- **Windows** — `WindowsApplicationCatalog` lists the Uninstall keys behind Apps &
  features, leaving out components, updates and hotfixes, and dates an application from
  its executables. `WindowsUserAssist` says when this user last started each one from
  Explorer, and needs no administrator rights, unlike Prefetch. The access time of the
  executables only counts when `NtfsDisableLastAccessUpdate` says Windows keeps it up to
  date: when it does not, or the value cannot be read, it is the install date, frozen.
  Store apps are not listed.

`winreg` only exists on Windows, so both Windows classes import it guarded, and their
tests swap it for `tests/infrastructure/software/FakeRegistry.py`. Each catalog keeps
its paths in class constants, which a test points at its own folder under `tests/`.

## Running the package managers

Every command goes through `CommandRunner`, which a test replaces with a mock. What is
read is read with `LC_ALL=C`, since it is parsed; what changes the system streams its
output to the console and, when it needs root, asks for it with `pkexec`, the graphical
prompt Linux desktops ship. Programs are looked for on the PATH, and Homebrew in its own
`bin` folders too: an app started from the desktop does not get a terminal's PATH.

**A program is given the system's libraries, never the app's.** A PyInstaller build
points `LD_LIBRARY_PATH` at what it bundles, and every program it starts would inherit
that: in the AppImage, flatpak loaded the bundled OpenSSL 3.0 under a system libcurl
needing 3.2, died before printing a line, and the screen said there was nothing to
update. `CommandRunner` hands back the path the app was started with, kept in
`LD_LIBRARY_PATH_ORIG`, or none, so nothing may start a program around it — rpm used to.
A run from the sources keeps the user's own. Flatpak's update listing also raises when
its command fails, rather than reading as empty: empty means up to date.

**Removing software refuses rather than cascades.** The user ticked what goes, and nothing
else may go with it: `dpkg --remove` rather than `apt-get --yes`, `rpm --erase` rather than
`dnf`, `pacman --remove` without `--cascade`, `brew uninstall`, all of which refuse to
remove what something else needs. A macOS application goes to the Trash through Finder, a
Windows one through its own uninstaller.

## Updates

`ListSoftwareUpdate` and `UpdateSoftware`, behind one catalog per manager in
`software/update/`: apt, snap, Flatpak, dnf, pacman, Homebrew, npm, yarn, pip and winget.
The domain groups what is selected by source, so **each manager runs once for everything
picked from it**, which is one administrator prompt rather than one per package — that is
`RunPerSource`, shared with the removal of software and of stale dependencies, which differ
in their words and nothing else. Two of them do not do exactly what was ticked: pacman, because Arch does not support updating
part of a system, upgrades all of it; pip only ever touches the user's own packages, and a
distribution marking its Python as externally managed refuses even those, on the console.

## Stale dependencies

`ListStaleDependency` and `RemoveStaleDependency`, behind `software/stale/`: what each
manager itself says nothing needs any more — apt's autoremove read from a simulated run,
dnf's unneeded packages, pacman's orphans, Homebrew's autoremove dry run, and for snap,
which has no autoremove, the snaps nothing uses. **Listing never changes anything.** Flatpak is left
out for that reason: the only way it lists unused runtimes is `flatpak uninstall --unused`,
which offers to remove them and waits for an answer.

**A snap is listed only when it is a dependency, never an application.** The screen is
read as "safe to remove", so a snap is on it only when it is a dependency — a base, or a snap that shares
content and has nothing for a person to run, services aside — and no other snap is built
on it or connected to it. `SnapUnusedDependencies` reads both from snapd's API through
`snap debug api`, which needs no administrator. The legacy `core` counts as the base of
every snap naming none, and as in use wherever the snapd snap is not installed, since it
then carries snapd. The disabled revisions snapd keeps for rolling back are not listed:
listing them put Slack, Thunderbird and snapd itself on a list of dependencies, and
snapd prunes them on its own (`refresh.retain`).

Snaps are still not on the unused software list: they record no access time, and a snap
dated from what it writes would look unused whenever it ran without writing anything.
