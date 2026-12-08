# Gate fixtures

`canned/` holds text that stands in for the output of external tools (mutmut, pip-audit, osv-scanner, syft,
pip-licenses). **Format unverified**: these files encode the format the gate scripts assume, taken from the
tools' public documentation as remembered by the builder, not captured from real runs. They test parsing
only. A real run of each tool is a live check (register rows G-016, G-017, G-060: "Ext").

`steps.d/` holds dummy plug-in steps used by `tests/test_gate.py`.

Fake secrets are never stored here; tests build them at run time so that the history secret scan does not
flag this repository.
