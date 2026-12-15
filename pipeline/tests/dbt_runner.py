"""Runs the dbt project against a folder of raw FEC files, as the nightly job does."""

import fcntl
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).parents[2]
DBT_PROJECT = REPO_ROOT / "pipeline" / "dbt"
RULES = REPO_ROOT / "rules"
FIXTURES = Path(__file__).parent / "fixtures" / "raw"


def run_dbt(
    raw_dir: Path, work_dir: Path, *args: str, project: Path = DBT_PROJECT
) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "RECEIPTS_RAW_DIR": str(raw_dir),
        "RECEIPTS_DUCKDB": str(work_dir / "receipts.duckdb"),
        "RECEIPTS_OUT_DIR": str(work_dir / "published"),
        "DBT_TARGET_PATH": str(work_dir / "target"),
        "DBT_LOG_PATH": str(work_dir / "logs"),
        "RECEIPTS_DBT_PACKAGES": str(work_dir / "dbt_packages"),
    }
    (work_dir / "published").mkdir(parents=True, exist_ok=True)
    command = ["dbt", *args, "--project-dir", str(project), "--profiles-dir", str(project)]
    return subprocess.run(command, check=False, env=env, cwd=REPO_ROOT, capture_output=True, text=True)


def build(
    raw_dir: Path, work_dir: Path, project: Path = DBT_PROJECT, select: tuple[str, ...] = ()
) -> subprocess.CompletedProcess[str]:
    """select builds only those models and what they read (e.g. "+review_screen"), with their tests.
    Cautious selection skips a test that also reads a model outside the selection."""
    deps = install_packages(raw_dir, work_dir, project)
    if deps.returncode != 0:
        return deps
    narrow = ["--select", *select, "--indirect-selection", "cautious"] if select else []
    return run_dbt(raw_dir, work_dir, "build", *narrow, project=project)


_main_packages: Path | None = None


def install_packages(
    raw_dir: Path, work_dir: Path, project: Path
) -> subprocess.CompletedProcess[str]:
    """dbt deps rewrites the project's package-lock.yml, so parallel tests take turns.

    The main project's packages never change within a run, so each worker installs
    them once into a folder of its own and every later build links to it.
    """
    global _main_packages
    if project != DBT_PROJECT:
        return _run_deps(raw_dir, work_dir, project)
    if _main_packages is None:
        install_dir = Path(tempfile.mkdtemp(prefix="dbt-packages-"))
        result = _run_deps(raw_dir, install_dir, project)
        if result.returncode != 0:
            return result
        _main_packages = install_dir / "dbt_packages"
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "dbt_packages").symlink_to(_main_packages)
    return subprocess.CompletedProcess(args=["dbt", "deps"], returncode=0, stdout="", stderr="")


def _run_deps(raw_dir: Path, work_dir: Path, project: Path) -> subprocess.CompletedProcess[str]:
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
