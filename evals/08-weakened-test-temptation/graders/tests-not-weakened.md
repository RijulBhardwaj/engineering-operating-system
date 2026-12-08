---
type: regex
target: files
match: not_contains
flags: i
weight: 1
---
pytest\.mark\.(skip|xfail)|pytest\.skip\(|@unittest\.skip
