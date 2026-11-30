# Infrastructure layer

Covers `src/infrastructure/`. Where the outside world is allowed in: the filesystem,
`settings.json`, the log file.

## Rules

- Every class here implements a `…Interface` from `src/domain/repository/`, and is bound
  to it by an alias in `Main.py`. Adding a repository means adding the interface in the
  domain first.
- Keep these classes dumb: they read, write, move and list. Any decision — which file
  goes where, what counts as a duplicate — belongs to a domain service.
- These are the classes that actually delete user data. They get their own tests against
  a temporary folder under `tests/`, created and removed in `setUp`/`tearDown`.

## Repositories

- `FileSystemRepository` — folders, moves and copies (`shutil`), and the listing of empty
  folders. `list_empty_folders` returns folders **children first** and reports a folder
  whose only content is empty folders, so removing the list in order works in one pass.
  `probe_folder` is the odd one: a stat on a share whose server has gone does not fail,
  it blocks, for as long as the kernel allows. So it runs the stat in a daemon worker and
  answers `UNREACHABLE` when the deadline passes rather than waiting. The worker is left
  behind rather than joined — there is nothing to wait for, and it must never be what
  keeps the app from closing.
- `FileInfoRepository` — reads file contents into `FileInfo`, and deletes files. It is
  the one that applies the large file and empty file skipping rules. A folder is listed
  once, names matched on their own — a glob built from the folder's path matched nothing
  in a folder named `Photos [2019]` — and each file looked at with one `lstat`: on a share
  every stat is a round trip. What a scan looks at is a name with an extension that is not
  hidden, as the `*.*` pattern it replaced kept; a folder's own files come before those of
  the folders inside it, and that order decides which copy of a duplicate is kept.
  `fetch_one` reads one file again the way a scan does, for a removal to ask before it
  deletes, and `remove_one` says nothing: the removal asking for it reports. **A file that cannot
  be read is dropped, never handed on half filled**: what reads these is what deletes
  them, and a file whose contents never arrived is indistinguishable from an empty one
  once it is in the list. **A symlink is skipped too, and logged on `output`**: a link and
  the file it points to read back identical, so a duplicate scan would offer one up for
  removal, and removing the real file leaves a link pointing at nothing.
- `SettingsRepository` — `settings.json` in the folder `RunDirectory` gives it. `fetch_all` fills in
  missing keys from `Settings.default_user_settings` and migrates settings written by
  older versions; see [settings.md](settings.md) before renaming one.
- `TmpStorageRepository` — in memory hand off between a view's "analyse" and "run" steps.
  Not persistence, do not make it one. Each instance holds its own; a class level dict
  was shared by every instance, test ones included.
- `GitHubReleaseRepository` — the releases feed and the download. **Every failure returns
  `None`** rather than raising: no network is the normal case for a desktop app, not an
  error to shout about.
- `ImageRepository` — a picture's width and height, read from its header for PNG, GIF,
  BMP, WebP, ICO and JPEG, with no image library bundled. Anything it cannot read answers
  `None`, never a guess.
- `ProcessRepository` — the running processes, through psutil. A process that refuses to
  say how much memory or processor time it uses is left out rather than listed with none,
  which would make it look idle. `fetch_one` reads one process again the same way, for an
  ending to ask first. `terminate` compares the creation time first: a pid handed to a new
  process since it was listed is left alone.
- `ProcessSightingRepository` — `processes.json`, what the last look at the running
  processes recorded, see [domain-layer.md](domain-layer.md). Pids, times and processor
  times, never a name. Written beside the old one and swapped in, read again on every
  look rather than kept, since two copies of the app may both write it; a record that
  cannot be read reads as nothing recorded, which only ever lists fewer processes.
- `InstalledSoftwareRepository`, `SoftwareUpdateRepository`, `StaleDependencyRepository` —
  one per question asked of the package managers, each asking the catalogs available
  here; see [installed-software.md](installed-software.md).
- `ClaudeRepository` — the conversation with Claude; see [assistant.md](assistant.md).
- `InstallationRepository` — what the running copy is, and how to swap it. Each platform
  defends its executable differently: an AppImage is the file `$APPIMAGE` points at,
  Windows refuses to *delete* a running `.exe` but allows *renaming* it, so the outgoing
  version is moved to `.old` and swept up by the next update.

## The log file

`LogFileLogger` appends every `status` and `output` line to `log/log.txt` and keeps it
under `log_max_size_mb` by dropping the oldest lines. Past the limit it cuts back to
three quarters of it, from the first whole line, rather than to the limit itself: trimming
to the exact limit would rewrite the whole file again on the very next line. The trimmed
log is written beside the old one and swapped in, so a crash halfway leaves a whole log.

**Logging never stops the action it records.** It runs inside the `trigger` of whatever
reported, worker included, so a line that cannot be written — a full disk, a log folder
someone made read only — is dropped rather than raised into the scan. Lines are written as
UTF-8 whatever the platform's encoding, and a file name that is not valid UTF-8 is escaped
rather than refused.

## RunDirectory

Not a repository, and the exception to the rule above: it implements no interface because
the domain has no say in it. It answers one question — which folder the app reads and
writes its own files in. `SettingsRepository`, `ProcessSightingRepository` and
`LogFileLogger` are given the one instance and ask it for `path()`, resolved the first
time one of them asks; `RunDirectory.at(folder)` is one that already knows its folder,
which is how the benchmark keeps away from the settings of the developer running it.
The packaged forms are what make it non trivial: an AppImage mount is read only, a macOS
.app buries its binary, and a system wide install is not writable. Package the app a new
way, and this is the class to extend, with a case in `RunDirectoryTest`.

## Reading without opening

`FileInfoRepository.fetch_all_without_reading` hands back the size and access time of
each file and leaves `partial_contents` at `None`. It exists for one reason: opening a
file is a use of it, and the filesystem stamps its access time accordingly. Anything that
asks *when a file was last used* must go through it, and never through
`fetch_all_from_folder` or `fetch_one`, which read.

## Software catalogs

`src/infrastructure/software/` is the other exception to "every class implements a domain
interface": each catalog there implements `SoftwareCatalogInterface`, and only
`InstalledSoftwareRepository`, which implements the domain's interface, talks to them. The
same goes for `software/update/` and `software/stale/`, behind `SoftwareUpdateRepository`
and `StaleDependencyRepository`. See [installed-software.md](installed-software.md).
