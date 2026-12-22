"""rrl check <file-or-dir>... — validate .rrl files at PR time.

Prints plain-English errors and the live escape-hatch count, and
exits 1 when any file fails. A directory is checked as a ruleset
(roster completeness included).
"""

import sys
from pathlib import Path

from .check import validate_file, validate_ruleset


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "check":
        print("usage: python -m rrl check <file-or-dir>...")
        return 2
    errors, warnings = [], []
    for target in argv[1:]:
        path = Path(target)
        if path.is_dir():
            errs, warns = validate_ruleset(path)
        else:
            errs, warns = validate_file(path)
        errors.extend(errs)
        warnings.extend(warns)
    for warning in warnings:
        print(warning)
    if warnings:
        print(
            f"escape hatches live: {len(warnings)} (pilot only; the count must be zero at cutover)"
        )
    for err in errors:
        print(err)
    if errors:
        print(f"{len(errors)} error(s)")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
