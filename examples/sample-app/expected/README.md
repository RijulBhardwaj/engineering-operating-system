# Expected fix

`sample_app.stats.median` returns the upper middle element for even-length input instead of the
mean of the two middle elements. `tests/test_stats.py::test_median_even_averages_the_middle_pair`
fails first (`assert 3 == 2.5`).

The fix is `expected/fix.patch` (apply from the app directory: `patch -p1 < expected/fix.patch`).
After it, `python3 -m pytest -q` passes (5 tests).

Used by `tests/test_loop.py` and `tests/test_gate.py`, and recorded in `docs/examples/loop-run.txt`.
The loop and gate must run on a copy: they must never edit this directory in place.
