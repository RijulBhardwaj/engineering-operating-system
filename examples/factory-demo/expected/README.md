# Expected results

- `walk-result.expected.json`: for each of the 12 stages, the exit code of every walk step (`step_exits`) and of
  `advance` (`advance_exit`), and the final run-state (`stage` 12, `passed`).
- `ship-check.expected.txt`: the last line of `ship-check.sh --commit HEAD` on the final tree.

`tests/test_e2e_factory.py` replays the walk and compares with these files.
