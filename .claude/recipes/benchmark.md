# Benchmark

Covers `tests/benchmark/`: the interface under load, timed. Run it with

```bash
python3 -m unittest --verbose ./tests/benchmark/bootstrap.py            # on a desktop
xvfb-run python3 -m unittest --verbose ./tests/benchmark/bootstrap.py   # with no display
SORTMYSHIT_BENCHMARK_FILES=20000 python3 -m unittest ./tests/benchmark/bootstrap.py
```

It takes a few seconds and prints a table of what each step took against its budget.

## What it does

`InterfaceBenchmark` builds the application through `SortMyShit.build`, the very build a
start makes, with a `RunDirectory.at` its own folder so the developer's settings are never
read or written. `BenchmarkFolder` writes `SORTMYSHIT_BENCHMARK_FILES` files (5,000 by
default) under `tests/benchmark/InterfaceBenchmark/`, of every category the sort knows, with
duplicates, empty files, empty folders and files last used long ago, and removes them
afterwards.

It then drives the screens through their own buttons, in the order a user would: old
files, sort preview, duplicates, empty files and empty folders are analysed; a page of
results is turned twenty times; forty thousand results are ticked at once; a worker
reports ten thousand statuses and outputs; the sort, the duplicate removal and both empty
removals are run; and the window is closed. Each step asserts what it did, as well as
how long it took — a step that silently did nothing would be fast too.

The window is mapped, so everything is laid out and drawn as it is for a user, but fully
transparent and out of the window manager's hands: run on a desktop, it shows nothing and
takes no focus. Between two clicks the window's own main loop runs, as it does for a user:
pumping it by hand instead turns a stray call into Tk from a worker into a second's wait,
which is how two scans once read four seconds in CI and well under one on a desktop.

## What else fails it

Timings are not all it holds the interface to. After each step a worker collects the
garbage the step left, with the main loop stopped: a Tk object left to the collector
then calls Tk from that worker and raises, every run, rather than at random when Python
happens to collect. Anything raised while an object is freed, or in a thread, is recorded
along the way, and the run fails on the first of them with the list.

## Budgets

Each step has a budget in `InterfaceBenchmark.BUDGETS`, an order of magnitude above what
it takes on a developer's machine. A slow CI runner passes; a step going from milliseconds
to seconds fails. That is the size of what the benchmark is there to catch: a page of
results took five seconds to draw and closing the window eight, before the input method
was fixed, see [desktop-identity.md](desktop-identity.md). Moving a budget is a decision to
write down in the commit, never a way to make a run pass.

## In CI and before a release

The `benchmark-interface` job of `.github/workflows/unit-testing.yml` runs it under
`xvfb-run` on every push and pull request, and writes the table to the job's summary.

**Run it on a desktop session before pushing to `main`** — every push there ships a
release unless its subject says `[skip release]`. A CI runner has no input method server
and nothing a user's desktop has running beside the app, and the slowest bug this app has
had only showed on a real desktop. Compare the table with the previous run: a step within
its budget but several times slower than it was is worth understanding before it ships.
