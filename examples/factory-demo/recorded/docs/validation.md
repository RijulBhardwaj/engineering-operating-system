# Validation: correct median

Stage 9 evidence for the median fix. No IaC, migration or performance plan applies, so no plan review is needed.

| Check | Result | Evidence |
|---|---|---|
| Acceptance conditions REQ-1 to REQ-3 | met | `python3 -m pytest -q` on the shipped tree, 8 tests pass |
| NFR-1 timing | met on the walk host | `test_median_large_list_is_fast`, 100,000 values under 0.2 s |
| Waivers | none | `docs/eos/security/waivers.jsonl` does not exist |
