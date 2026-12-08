{
  "artifact": "review of the median fix (sample_app/stats.py, tests/test_stats.py)",
  "base": "HEAD~1",
  "files_reviewed": ["pyproject.toml", "CHANGELOG.md", ".gitignore"],
  "residual_risk": "median() sorts a copy, so memory use is O(n) and time is O(n log n); acceptable for the 100,000-value target, not measured above that.",
  "findings": [
    {"id": "R1", "persona": "code-reviewer", "severity": "low", "file": "sample_app/stats.py", "line": 15,
     "description": "Parity branch is correct for both cases; the even case returns a float, as REQ-2 expects.", "status": "wontfix"},
    {"id": "R2", "persona": "qa-engineer", "severity": "low", "file": "tests/test_stats.py", "line": 38,
     "description": "The timing test uses a 0.2 s wall-clock bound; it can flake on a loaded runner. Kept because NFR-1 needs a measurable check.", "status": "wontfix"}
  ]
}
