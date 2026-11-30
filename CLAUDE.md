# SortMyShit

Desktop app (Python 3.10+ / tkinter) that tidies up a computer: sorts files by type into a
destination folder; removes duplicates, empty files, empty folders and old files; removes
unused software and stale dependencies, updates software, ends idle processes; and sends
predefined requests to Claude.

## Commands

```bash
python3 -m venv .virtual && . .virtual/bin/activate   # first time only
pip install -r requirements.txt
python3 Main.py                                       # run the app
python3 -m unittest --failfast --verbose ./tests/bootstrap.py   # run the tests
python3 -m unittest --verbose ./tests/benchmark/bootstrap.py    # benchmark the interface (xvfb-run with no display)
flake8 . --max-line-length=160 --max-complexity=10    # lint (CI runs this)
sh compile.sh                                         # build a single executable
```

## Architecture

Layered, dependencies point inwards. Wiring happens once in `Main.py`, where every
service is registered in the [pysman](https://pypi.org/project/pysman/) `ServiceManager`
and every view in `ViewManager`. Both resolve constructor dependencies from **type
annotations**, so a new dependency is declared by annotating a constructor argument and
nothing else.

```
src/domain/          pure business logic, no tkinter, no os/shutil, no I/O
  entity/            plain data holders (FileInfo, InstalledSoftware, DuplicateMatch, SortOperation, Theme, Settings, Version, Release, FolderState,
                     RunningProcess, ProcessSighting, SoftwareUpdate, StaleDependency, AssistantTool)
  event/             EventManagerInterface
  task/              CancellationInterface
  repository/        interfaces the outer layers implement
  service/           the actual behaviour (assist/, batch/, compare/, folder/, kill/, list/, rate/, remove/, sort/, update/, watch/)
src/infrastructure/  the outside world: disk access, JSON settings, log file, package managers, processes, Claude
  repository/        implementations of the domain repository interfaces
  logger/            LogFileLogger
  software/          one catalog per package manager or applications folder, behind InstalledSoftwareRepository,
                     update/ and stale/ behind SoftwareUpdateRepository and StaleDependencyRepository, CommandRunner
  RunDirectory.py    where the app reads and writes its own files
src/application/     everything tkinter
  assets/            the icon, in the three formats the platforms want
  component/         reusable widgets, all prefixed SMS
  view/              one screen each, subclasses of SMSView, most through SMSAnalysisView or SMSSelectionView
  service/           EventManager, EventBridge, MainThread, TaskRunner, ThemeProvider, IconProvider, AssetPath, Typography, Pagination, Shortcut,
                     SMSRenderer, UpdatePrompt, RatingPrompt, IdleWatch, WorkerConfirmation, Elapsed, ByteSize
src/manager/         ViewManager
tests/               mirrors src/, one <ClassName>Test.py per class; benchmark/ times the interface under load
.claude/recipes/     the detail behind each area, read on demand — see below
```

Layer rules, in order of importance:

- **`domain` imports nothing from `application` or `infrastructure`**, and never touches
  the filesystem directly. It goes through `FileSystemRepositoryInterface` /
  `FileInfoRepositoryInterface` so the services stay unit testable.
- `infrastructure` implements domain interfaces and may import from `domain`.
- `application` may import from both, and is the only layer allowed to import `tkinter`.
- Services talk to the interface, never the implementation: annotate a constructor
  argument with `SettingsRepositoryInterface`, and let the alias in `Main.py` bind it to
  `SettingsRepository`.

## Conventions

- **One class per file, the file is named after the class** (`PascalCase.py`). No module
  holding several classes, no `utils.py`, no file that does everything: when a class
  starts covering two responsibilities, split it (`PlanSort` decides, `SortFile` executes).
- Private methods are `__prefixed`, and a method that is only a wrapper around another
  call does not deserve to exist.
- Imports are aliased when they shadow a builtin-ish name: `from os import path as os_path`.
- Views and components take a `Theme`, never raw color strings. Fonts come from
  `Typography`, never inline `("Arial", 14)` tuples.
- Progress is reported by triggering `status` and `output` events on the `EventManager`,
  never by printing.
- flake8 with `--max-line-length=160`; keep functions under a complexity of 10.
- Commits follow conventional commits: `type(scope): description`.
- **Benchmark before every release.** Every push to `main` ships one unless its subject
  says `[skip release]`, so before pushing there run the benchmark on a desktop session and
  check every step is within its budget, and not several times slower than the last run:
  see [benchmark.md](.claude/recipes/benchmark.md). CI runs it too, but a runner has no
  input method server, and the slowest bug this app had only showed on a real desktop.

## Recipes

The detail lives in `.claude/recipes/`, one file per area. This file is the whole of what
always applies; **read the recipe for the area you are about to touch** before changing it.

| Read this | Before |
| --- | --- |
| [domain-layer.md](.claude/recipes/domain-layer.md) | touching `src/domain/` — sorting, duplicate detection, removal, old files, idle processes, cancelling, progress reporting, and why a folder that did not answer is never an empty one |
| [application-layer.md](.claude/recipes/application-layer.md) | touching `src/application/` — views, components, the worker every action runs in, paging, theming, the side bar and the window chrome |
| [infrastructure-layer.md](.claude/recipes/infrastructure-layer.md) | touching `src/infrastructure/` — what each repository is allowed to do, and `RunDirectory` |
| [testing.md](.claude/recipes/testing.md) | writing or changing a test — the coverage that is not negotiable, the naming, and `tests/bootstrap.py` |
| [benchmark.md](.claude/recipes/benchmark.md) | releasing, or changing anything that draws, lists, reports progress or closes — what the benchmark drives, its budgets, and running it before a release |
| [settings.md](.claude/recipes/settings.md) | adding, renaming or reshaping a setting — migration is what keeps users from losing their configuration |
| [non-local-folders.md](.claude/recipes/non-local-folders.md) | anything to do with cloud drives, network shares, mapped drives or WSL paths |
| [installed-software.md](.claude/recipes/installed-software.md) | touching unused software, updates, stale dependencies or `src/infrastructure/software/` — what each platform can date, why software nothing can date is never listed as unused, and why a removal refuses rather than cascades |
| [assistant.md](.claude/recipes/assistant.md) | touching `src/domain/service/assist/`, `ClaudeRepository` or `ClaudeView` — what Claude may act on, and why nothing runs without the user's yes |
| [updating.md](.claude/recipes/updating.md) | touching the updater — what each platform installs, and why macOS is never overwritten |
| [icon-and-packaging.md](.claude/recipes/icon-and-packaging.md) | adding an asset read at runtime, or changing `SortMyShit.spec` / the release workflow — including what keeps Windows from flagging the `.exe`: version information and the compiled bootloader |
| [desktop-identity.md](.claude/recipes/desktop-identity.md) | changing the window title, the class name, the `.desktop` file or the bundle names |
| [fonts.md](.claude/recipes/fonts.md) | swapping the title font, or adding a heading — the face draws capitals and nothing else |
