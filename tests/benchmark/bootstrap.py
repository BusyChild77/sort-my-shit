"""The benchmark suite, kept apart from the unit tests: it needs a display and takes
the better part of a minute. Run it as

    python3 -m unittest --verbose ./tests/benchmark/bootstrap.py

with xvfb-run in front of it on a machine with no display, as CI does.
"""
from tests.benchmark.InterfaceBenchmark import InterfaceBenchmark  # noqa: F401
