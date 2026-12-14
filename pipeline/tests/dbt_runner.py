"""Runs the dbt project against a folder of raw FEC files, as the nightly job does."""

import fcntl
import os
import shutil
import subprocess
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).parents[2]
DBT_PROJECT = REPO_ROOT / "pipeline" / "dbt"
RULES = REPO_ROOT / "rules"
FIXTURES = Path(__file__).parent / "fixtures" / "raw"


def run_dbt(
    raw_dir: Path,
    work_dir: Path,
    *args: str,
    project: Path = DBT_PROJECT,
    packages_dir: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "RECEIPTS_RAW_DIR": str(raw_dir),
        "RECEIPTS_DUCKDB": str(work_dir / "receipts.duckdb"),
        "RECEIPTS_OUT_DIR": str(work_dir / "published"),
        "DBT_TARGET_PATH": str(work_dir / "target"),
        "DBT_LOG_PATH": str(work_dir / "logs"),
        "RECEIPTS_DBT_PACKAGES": str(packages_dir or work_dir / "dbt_packages"),
    }
    (work_dir / "published").mkdir(parents=True, exist_ok=True)
    command = ["dbt", *args, "--project-dir", str(project), "--profiles-dir", str(project)]
    return subprocess.run(command, check=False, env=env, cwd=REPO_ROOT, capture_output=True, text=True)


# The shared project's packages, installed once per test worker and reused by every build after.
_shared_packages: Path | None = None


def build(
    raw_dir: Path, work_dir: Path, project: Path = DBT_PROJECT, select: str = ""
) -> subprocess.CompletedProcess[str]:
    """Builds the project; select narrows it to the models and checks a test reads (dbt's --select syntax)."""
    global _shared_packages
    packages_dir = _shared_packages if project == DBT_PROJECT else None
    if packages_dir is None:
        deps = install_packages(raw_dir, work_dir, project)
        if deps.returncode != 0:
            return deps
        if project == DBT_PROJECT:
            _shared_packages = work_dir / "dbt_packages"
    selection = ("--select", select, "--indirect-selection", "cautious") if select else ()
    return run_dbt(raw_dir, work_dir, "build", *selection, project=project, packages_dir=packages_dir)


def install_packages(
    raw_dir: Path, work_dir: Path, project: Path
) -> subprocess.CompletedProcess[str]:
    """dbt deps rewrites the project's package-lock.yml, so parallel tests take turns."""
    with open(project / "package-lock.yml", "rb") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        return run_dbt(raw_dir, work_dir, "deps", project=project)


def copy_project(work_dir: Path, rules_dir: Path = RULES) -> Path:
    """A copy of the dbt project to change in a test, reading its bloc rules from rules_dir."""
    project = work_dir / "dbt"
    shutil.copytree(
        DBT_PROJECT, project, ignore=shutil.ignore_patterns("dbt_packages", "target", "logs", ".user.yml")
    )
    (project / "packages.yml").write_text(f"packages:\n  - local: {rules_dir}\n")
    return project


def query(work_dir: Path, sql: str) -> list[tuple]:
    with duckdb.connect(str(work_dir / "receipts.duckdb"), read_only=True) as connection:
        return connection.execute(sql).fetchall()


def copy_fixtures(work_dir: Path) -> Path:
    raw = work_dir / "raw"
    shutil.copytree(FIXTURES, raw)
    return raw


def drop_votes(raw_dir: Path) -> None:
    """For a test world with a roster of its own: the shared roll calls name members who are not on it."""
    for folder in [*raw_dir.glob("*/house_votes"), *raw_dir.glob("*/senate_votes")]:
        shutil.rmtree(folder)


def copy_rules(work_dir: Path) -> Path:
    rules = work_dir / "rules"
    shutil.copytree(RULES, rules, ignore=shutil.ignore_patterns("target", "logs", "dbt_packages"))
    return rules
