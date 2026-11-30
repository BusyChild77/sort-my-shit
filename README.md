
# SortMyShit

[![Download SortMyShit](https://a.fsdn.com/con/app/sf-download-button)](https://sourceforge.net/projects/sortmyshit/files/latest/download)


SortMyShit is an open-source Python project designed to help you organize and manage your files effortlessly. It provides customizable sorting rules to keep your directories clean and structured.

## Download

Every push to `main` publishes a build, on the
[GitHub releases page](https://github.com/BusyChild77/sort-my-shit/releases) and
[on SourceForge](https://sourceforge.net/projects/sortmyshit/):

| Platform | File | Notes |
| --- | --- | --- |
| Linux | `SortMyShit-<version>-x86_64.AppImage` | `chmod +x` it and run it, nothing to install |
| Windows | `SortMyShit-<version>-windows-x86_64.exe` | Single executable |
| macOS | `SortMyShit-<version>-macos-arm64.dmg` | Apple Silicon, unsigned: open it from the right click menu the first time |

## Features

- Sort files by type, from **several source folders at once**, into a single destination folder.
- **Keep the original folder tree** and sort inside each level, or flatten everything into
  one folder per category. A file no category knows goes into `misc`.
- **Preview every move before it happens**: the dry run lists exactly which file lands
  where, and nothing touches the disk until you confirm.
- Choose whether the source files are **kept (copied) or moved**, and whether the source
  folders left empty are deleted.
- Never overwrites: a file whose name is already taken in the destination is numbered.
- **Sort pictures by size**: icons (small and square), thumbnails, then small, medium,
  large and HD pictures each get a folder of their own inside `pics`.
- Remove duplicate files, by binary comparison or by filename, **across several folders at
  once**, so a copy sitting in another folder is found too.
- Remove empty files and empty folders, including folders holding only empty folders.
- **Remove the files nobody has opened in a while**, oldest first, from the access time the
  filesystem records, each shown with the date it was last used and how long ago that was.
  The number of days is set in Settings, and the files are never opened while they are
  checked, so checking does not count as using them.
- **Remove the software you no longer use**: applications, packages and the dependencies
  they pulled in, not used for a number of days you choose. dpkg, rpm, pacman, Flatpak and
  Homebrew on Linux, applications and Homebrew on macOS, installed applications on Windows.
  Software nothing on the system can date is left out rather than guessed at, and nothing
  is removed that you did not tick.
- **Remove stale dependencies**: what apt, dnf, pacman and Homebrew say nothing needs any
  more, and the snap bases and shared libraries no installed snap uses: never a snap
  application, nor the old revisions snap keeps of one.
- **Update your software** from apt, snap, Flatpak, dnf, pacman, Homebrew, npm, yarn, pip
  and winget, picking what to update.
- **Free memory**: list the processes holding memory that have done nothing for an hour or
  more, and end the ones you pick. The app watches the processes while it is open, so the
  first look after installing it needs the app left open for that hour.
- **Ask Claude** to help you optimize memory, clear some space, or sort the files of a
  folder. Claude works through the app's own scans, and nothing is killed, deleted or
  moved until you say yes. Needs a Claude API key, set in Settings.
- **Customisable interface**: four built-in themes, and a color picker for each interface
  color, applied live.
- **Updates itself**: checks GitHub on startup and from a button in Settings, and installs
  the new version after asking.
- Resizable window: the layout re-flows to the size you give it.

## Installation

Clone the repository:

```bash
git clone https://github.com/noviplex/SortMyShit.git
cd SortMyShit
```

Create and use a virtual environment if needed (python3-venv required):

```bash
python3 -m venv .virtual
. .virtual/bin/activate 
```


Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the project:

```bash
python3 Main.py
```

Compile into a single executable for the platform you are on:

```bash
sh compile.sh
```

The recipe lives in `SortMyShit.spec`, which is also what the release workflow runs, so
a local build and a released one are the same thing. It picks the right icon per platform
and packs the window icon into the executable.

## Configuration

Everything is saved to `settings.json` next to the executable, as soon as you change it,
so the app stays portable: move the executable and its settings go with it. When that
folder cannot be written to — a system wide install, or the read only mount an AppImage
runs from — the settings go to the usual place for the platform instead
(`~/.config/SortMyShit`, `~/Library/Application Support/SortMyShit`, `%APPDATA%\SortMyShit`).
Settings written by an older version are migrated automatically.

**The folders each action works on are picked on that action's own screen**, so you can
change them without leaving what you are doing. Every one of them takes **as many folders
as you like**, except the sort destination — there is only one place files land:

| Folder | Picked on |
| --- | --- |
| `source_folders` | **Sort files** and **Remove empty folders** |
| `destination_folder` | **Sort files** |
| `remove_duplicates_folders` | **Remove duplicates**, **Remove empty files** and **Remove old files** |
| `assistant_sort_folder` | **Ask Claude**, beside *Help me sort my files in* |

The **Settings** screen holds the options that change how an action behaves:

| Setting | What it does |
| --- | --- |
| `preserve_folder_tree` | Mirror the source tree and sort inside each level, instead of flattening |
| `keep_original_files` | Copy instead of move, leaving the sources untouched |
| `delete_empty_source_folders` | Delete source folders left empty (only when files are moved) |
| `preview_before_sorting` | Ask for a confirmation before a sort runs |
| `sort_pictures_by_size` | Sort pictures into icons, thumbnails, small, medium, large and HD |
| `binary_search` | Compare file contents rather than filenames |
| `binary_search_large_files` | Include large files in the binary comparison |
| `old_file_age_days` | How many days without being opened before **Remove old files** lists a file (365) |
| `unused_software_age_days` | How many days without being used before **Remove unused software** lists an application or package (365) |
| `log_output_in_file` | Write the console output to `log/log.txt` |
| `log_max_size_mb` | How large `log/log.txt` may grow before its oldest lines are dropped (2) |
| `check_for_updates_on_startup` | Look for a new release on launch and offer to install it |
| `claude_api_key` | The Claude API key **Ask Claude** uses, kept in `settings.json` in plain text |
| `theme` | The five interface colors, edited from the **Appearance** screen |

## Updates

**Settings → Updates** holds a *Check for updates* button, and the app also looks on its
own each launch unless you turn `check_for_updates_on_startup` off. Nothing is ever
downloaded or replaced without you saying yes.

On Linux and Windows the new version is installed over the running one and the app offers
to restart into it. On macOS the disk image is downloaded and shown in Finder for you to
drag across instead: the bundle is not signed or notarised, and a copy replaced behind
Gatekeeper's back is quarantined and refuses to open.

Running from the sources there is nothing to replace, so the check reports that and stops.

## Ratings

Every few launches, at a random interval, the app asks whether you would rate it on
SourceForge. Tick *Don't ask me again* and it never will: the choice is kept in
`settings.json` as `ask_for_rating`. Clicking *Rate on SourceForge* stops the question
for good too.

## VSCode support

Comes pre-configured to run in debugging mode with VSCode

Comes pre-configured with linting on vscode using flake8 

Comes pre-configured for testing using unittest with VSCode

## Releasing

Pushing to `main` builds the three executables, tags the next patch version, creates the
GitHub release and mirrors the files to SourceForge. Add `[skip release]` to a commit
*subject* to land a change without releasing it — only the subject line is looked at, so
a commit body can mention it freely.

The SourceForge mirror is skipped, with a warning rather than a failure, until these
repository secrets are set:

| Secret | What it is |
| --- | --- |
| `SOURCEFORGE_USER` | The SourceForge user with release rights on the project |
| `SOURCEFORGE_SSH_KEY` | The private key whose public half is on that account |
| `SOURCEFORGE_API_KEY` | Optional, used to point the download button of each platform at its own file |

## Licensing and Contrubition

See CONTRIBUTING.md and LICENSE files for more details

## Acknowledgments

The titles are set in [Monometric](https://www.dafont.com/monometric.font) by Will
Stewart, released as 100% Free, which ships as `src/application/assets/title-font.otf`.
The copyright string inside the file names Adobe: that is the placeholder Fontself Maker
writes when the field is left empty, not a claim by Adobe — the file carries no licence
text, no vendor and no restriction on embedding it.

Thanks to the open-source community for inspiration and support!
