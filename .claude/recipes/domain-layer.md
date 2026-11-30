# Domain layer

Covers `src/domain/`. The business logic, and the only layer with no dependency on
anything else in the project.

## Rules

- **No `tkinter`, no `os`/`shutil`/`open` for anything that touches user files.** Reading
  and writing goes through `FileSystemRepositoryInterface` (folders, moves, copies) or
  `FileInfoRepositoryInterface` (file contents). `os.path` is fine for pure path maths —
  `isfile`, `getsize` and their like are not maths but a stat on the disk, and go through
  a repository too.
- Depend on the interfaces in `repository/` and `event/`, never on a class from
  `src/infrastructure` or `src/application`. That is what makes these services testable
  with a `Mock(SomeRepositoryInterface)`.
- Adding a method to a repository interface means implementing it in
  `src/infrastructure/repository/` and covering it there.

## Layout

- `entity/` — data holders only, no behaviour beyond deriving their own values.
  `Theme` is the exception and owns its color maths, because that is what a palette is.
- `event/` — the `EventManagerInterface` used to report progress.
- `task/` — the `CancellationInterface` a long run is stopped through.
- `repository/` — the interfaces the infrastructure layer implements.
- `service/` — one folder per verb: `assist/`, `batch/`, `compare/`, `folder/`, `kill/`,
  `list/`, `rate/`, `remove/`, `sort/`, `update/`, `watch/`. `batch/RunPerSource` is what removing software,
  removing stale dependencies and updating share, see
  [installed-software.md](installed-software.md).

## Sorting

Three collaborators, deliberately kept apart:

- `ResolveCategory` answers "which category does this file belong to", from the extension
  mapping in `Settings.default_type_mapping`. A file with no extension, or one no category
  lists, goes to `ResolveCategory.MISC`: a sort leaves nothing behind.
- `PlanSort` builds the `list[SortOperation]` a sort would perform: it applies
  `preserve_folder_tree`, walks every folder in `source_folders`, skips files that are
  already inside the destination, and renames a destination that is already taken
  (`report (1).pdf`) so nothing is ever silently overwritten. **It never touches the disk**,
  which is what makes the preview in `SortFilesView` a true dry run.
- `SortFile` executes a plan: creates the destination folders, copies or moves depending
  on `keep_original_files`, then deletes source folders left empty when
  `delete_empty_source_folders` is on. `move()` is the in place variant Claude's folder
  sort uses: it always moves and never touches a source folder.

Keep that split. Anything deciding *where a file goes* belongs in `PlanSort`, anything
*doing it* belongs in `SortFile`: the Sort files screen asks the one for the preview and the
other for the sort, and neither holds the other. `ResolveDestinationPath` is the "never overwrite" rule
both `PlanSort` and Claude's folder sort plan with.

With `sort_pictures_by_size` on, a picture goes one level further down,
`pics/<size>`, where `ResolvePictureSize` names the size from its width and height:
square up to 256 px is an icon, anything else up to 256 px a thumbnail, then small,
medium, large and HD by the longest side. The size comes from the picture's header,
through `ImageRepositoryInterface`. **A picture whose size cannot be read stays in
`pics` itself**, never in a guessed size. Reading a header opens the file, so it is only
done when the setting is on, and only for pictures.

## Updating

`CheckForUpdate` decides, `ApplyUpdate` executes — the same split as `PlanSort` and
`SortFile`. `look()` answers with one of `AVAILABLE`, `UP_TO_DATE`, `UNREACHABLE` or
`NOT_UPDATABLE`; collapsing the last three into "nothing to do" would tell a user with no
network that they are up to date.

`Version` compares as numbers, never as strings, so `1.0.10` beats `1.0.9`, and anything
unreadable parses to `0.0.0` — a malformed tag is never newer than what is running.

## Asking for a rating

`ScheduleRating` decides which launch asks for a rating on SourceForge, and
`RatingPrompt` in the application layer asks. `launches_until_rating_prompt` is a
countdown drawn at random between `MINIMUM_LAUNCHES` and `MAXIMUM_LAUNCHES`, so the
question comes back at an interval nobody can predict and never on the first runs;
`count_launch()` takes one off per launch and answers whether this one asks. **The
countdown stays at zero until the question has actually been put**: a launch closed before
the prompt could show keeps it for the next one, and only `asked()` draws again. A
countdown that is not a count — `null` on a first run, or whatever a hand edited file
holds — is drawn again rather than read as due. `ask_for_rating` off means never, and
nothing is counted.

## Folders that may not be there

A folder here is a path and nothing else, and the path may be a cloud drive, a network
share or a disk inside a virtual machine. All three go away without warning, and a walk
over one that has gone finds nothing — which is exactly what a folder with nothing in it
looks like. **Every service that walks user folders asks `CheckFolder.readable()` first**
and works on what it hands back, so a share that dropped is reported and skipped rather
than counted as clean. `CheckFolder.warning()` goes on the end of the count a service
reports, because the status line is where a user would otherwise read "0 found" as "all
tidy". A destination is a different question and asks `reachable()`: one that is not
there yet is created on the way, one behind a mount that says nothing is not.

`FolderState` keeps `MISSING` and `UNREACHABLE` apart for the same reason `CheckForUpdate`
keeps `UNREACHABLE` out of `UP_TO_DATE`.

## Failing one file at a time

**A single file may fail without ending the run.** Every copy, move and delete is wrapped,
the failure goes out on `output`, the loop carries on, and the closing status says how
many could not be done. A share that drops halfway through costs the files it took with
it and nothing else; raising instead leaves the work half finished and says nothing about
how far it got.

`RemoveEmptyFile` is the one to be most careful with: **the recorded size and the bytes
read back both have to say a file is empty** before it is offered up. A cloud placeholder
and a read that failed both hand back nothing for a file that is not empty, and this is
the service that deletes them.

**Every removal asks again at removal time**, because a file listed minutes ago may have
been written to, opened or moved since. `RemoveEmptyFile` reads the file again through
`FileInfoRepository.fetch_one` and keeps one that is no longer empty. `RemoveOldFile` looks
at it without opening it, see below. `RemoveDuplicate` looks at both the duplicate and the
file it is a copy of, without opening either: a duplicate whose original has gone, or
either of the two having changed size, is kept and logged — it may be the one copy left.
A file gone meanwhile is never a failure: there is nothing left to remove.

## Duplicate detection

`CompareBinary` and `CompareFileName` never compare two files: each takes the whole list
and hands back groups of files that match, the first one listed being the one kept.
`CompareBinary` goes cheapest test first — size, then the first bytes already read, then
a digest streamed by `FileInfoRepository.fetch_digest` — so a file is only read when
another one agrees with it on both, and then once. `ListDuplicate` drops a path listed
twice before grouping: two folders picked one inside the other list the same file twice,
and a file grouped with itself is the only copy deleted.

## Cancelling

Anything looping over user data takes a `CancellationInterface` and checks it between two
files. It is cooperative: a service is never killed, so a run always stops on a whole file
rather than in the middle of one. `CompareBinary` checks it before reading each file as
well — reading a file whole is what takes minutes over a share. A cancelled sort returns
before deleting emptied source folders: half a sort leaves files behind, and the folders
holding them are not empty.

## Progress reporting

Services report through `event_manager.trigger("status", …)` for the one line state, and
`("output", …)` for the console log. Never print, never raise a dialog from here.

## Old files

`ListOldFiles` lists what has not been opened for `old_file_age_days`, from the access
time the filesystem records. **It never opens a file**: under Linux's default `relatime`,
reading a file whose access time is more than a day old stamps it with now, so a scan
that read the first bytes, as every other scan does, would report the right files once
and none of them the next time. It asks `FileInfoRepository.fetch_all_without_reading`
instead, which stats and nothing else.

The access time is only as good as the filesystem keeping it. A volume mounted `noatime`
or an NTFS volume with last access updates switched off never moves it, and every file
there reads as old. Running a duplicate or empty file analysis over the same folders
reads every file, and counts as a use.

`RemoveOldFile` deletes what the analysis listed, and **asks each file again, without
opening it, whether it is still old**: one opened since the list was drawn is kept and
logged, not counted as a failure. It uses the cutoff `ListOldFiles.cutoff()` gives, so
both read the same setting the same way.

## Idle processes

A process is idle when it has not run for `ListIdleProcess.IDLE_SECONDS`, an hour.
Nothing on Linux, macOS or Windows says when a process last ran, only how much processor
time it has used so far, so the app has to watch for that hour itself. Nobody waits an
hour for a scan, so the watching is spread over the time the app is open.

`WatchProcess.look()` reads every process and keeps, in a `ProcessSighting` per process,
the stretch its last run falls in: it has not run since `quiet_since`, and it last ran
some time after `ran_after`. Processor time only ever grows, so two looks finding the same
amount say the process did not run between them, however far apart they are and whether
the app was open in between. **That is why the record outlives the app**:
`ProcessSightingRepository` keeps it in `processes.json`, and a process left alone since
yesterday's launch is idle at today's first look. A process seen for the first time, or a
pid now held by a process created at another time, starts again from that look, since it
may have run at any time since it was created. The time is taken once every process has
been read, so none can have run after the moment it is recorded as quiet since.

`IdleWatch`, in the application layer, looks every `INTERVAL_SECONDS` while the window is
open, which keeps `ran_after` within a few minutes of the run it bounds, and
`ListIdleProcess` takes a fresh look of its own. It lists the processes quiet for the
hour at least, most memory first. **A process it cannot tell about is counted and left out,
never listed**: one that last ran either side of an hour ago, and every one at the first
look the app ever takes. The count goes on the end of the status, with the minute by
which all of them will have been watched for the hour, so a first look finding nothing
does not read as nothing idle. The hour is wall clock time: a computer asleep for it
counts, and its processes did not run.

The app itself and every process it was started from are spared, since ending the
terminal it runs in ends it too, and so are `PROTECTED_NAMES`, what a desktop session
stands on.

Idle for an hour is still not unused: an editor left open over lunch is idle. That is
why the screen ticks nothing, and why `KillProcess` goes through the repository's
`terminate`, which asks the process to end before ending it, and leaves a pid alone when
it now belongs to another process.

**`KillProcess` asks every process again before ending it**, as every removal does:
`ProcessRepository.fetch_one` reads it the way the listing did, and one whose processor
time moved since is in use again, kept and logged rather than counted as a failure. One
that has ended meanwhile, or whose pid another process now holds, is left alone. All of
them are asked before the first is ended, not each in turn: ending one process of an
application wakes its others up, and a helper answering its parent's end is not someone
using it.
