"""rrl check <file-or-dir>... — validate .rrl files at PR time.

Prints plain-English errors and the live escape-hatch count, and
exits 1 when any file fails. A directory is checked as a ruleset
(roster completeness included).

rrl generate <file-or-dir>... --out <dir> — generate the dbt
model and Python tests for each publish factor (RRL.md step 3).
Validation runs first; on any error nothing is written.

rrl artifacts <file>... --out <dir> — generate the remaining
artifacts for the ruleset named by the files: each publish
factor's published registration, D1 schema entry, views entry
and ask-samples entry, plus the verdict spec JSON and the
method text (RRL.md steps 3-4). Fixture-proven only; nothing
is spliced into the real shared files.
"""

import sys
from pathlib import Path

from .artifacts import generate_artifacts_for_files
from .check import validate_file, validate_ruleset
from .generate import generate_file


def _targets(argv: list[str]) -> list[Path]:
    paths: list[Path] = []
    for target in argv:
        path = Path(target)
        if path.is_dir():
            paths.extend(sorted(path.glob("*.rrl")))
        else:
            paths.append(path)
    return paths


def _check(argv: list[str]) -> int:
    errors, warnings = [], []
    for target in argv:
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


def _generate(argv: list[str]) -> int:
    if "--out" not in argv or argv.index("--out") == len(argv) - 1:
        print("usage: python -m rrl generate <file-or-dir>... --out <dir>")
        return 2
    out_dir = Path(argv[argv.index("--out") + 1])
    targets = _targets(argv[: argv.index("--out")])
    errors, warnings = [], []
    outputs: dict[str, str] = {}
    for path in targets:
        errs, warns, files = generate_file(path)
        errors.extend(errs)
        warnings.extend(warns)
        outputs.update(files)
    for warning in warnings:
        print(warning)
    for err in errors:
        print(err)
    if errors:
        print(f"{len(errors)} error(s); nothing generated")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in sorted(outputs):
        (out_dir / name).write_text(outputs[name])
        print(f"wrote {out_dir / name}")
    return 0


def _artifacts(argv: list[str]) -> int:
    if "--out" not in argv or argv.index("--out") == len(argv) - 1:
        print("usage: python -m rrl artifacts <file>... --out <dir>")
        return 2
    out_dir = Path(argv[argv.index("--out") + 1])
    targets = _targets(argv[: argv.index("--out")])
    errors, warnings, outputs = generate_artifacts_for_files(targets)
    for warning in warnings:
        print(warning)
    for err in errors:
        print(err)
    if errors:
        print(f"{len(errors)} error(s); nothing generated")
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in sorted(outputs):
        (out_dir / name).write_text(outputs[name])
        print(f"wrote {out_dir / name}")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("check", "generate", "artifacts"):
        print("usage: python -m rrl check|generate|artifacts <file-or-dir>...")
        return 2
    if argv[0] == "check":
        return _check(argv[1:])
    if argv[0] == "artifacts":
        return _artifacts(argv[1:])
    return _generate(argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
