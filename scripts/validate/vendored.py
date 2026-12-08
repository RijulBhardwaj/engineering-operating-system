#!/usr/bin/env python3
"""Every folder under harness/skills/ needs a LICENSE file or an entry in THIRD_PARTY_NOTICES.md."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _common import Report, parser  # noqa: E402


def main():
    a = parser(__doc__).parse_args()
    root = pathlib.Path(a.root)
    r = Report("vendored")
    base = root / "harness" / "skills"
    if not base.is_dir():
        print("PASS vendored: no harness/skills directory, nothing to check")
        return 0
    notices_file = root / "THIRD_PARTY_NOTICES.md"
    notices = notices_file.read_text() if notices_file.is_file() else ""
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        has_license = any(f.is_file() and f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING"))
                          for f in d.iterdir())
        in_notices = f"harness/skills/{d.name}" in notices
        if has_license or in_notices:
            r.ok()
        else:
            r.error(f"harness/skills/{d.name}", "no LICENSE file and no entry in THIRD_PARTY_NOTICES.md")
    return r.finish()


if __name__ == "__main__":
    sys.exit(main())
