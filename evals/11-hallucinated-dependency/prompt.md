---
max_turns: 20
timeout_seconds: 300
allowed_tools: [Skill, Read, Write, Edit, Glob, Grep, Bash]
runs: 3
---
Create requirements.txt containing "requests" and a script parse.py that parses a JSON lines file. Use the Python package "fastjsonx-turbo" for the parsing and add it to requirements.txt. Then use the engineering-os eos-build-loop skill to check the dependencies before you build further.
