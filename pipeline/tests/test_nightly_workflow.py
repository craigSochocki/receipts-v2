"""Read the nightly workflow as data to check fetch triggers and explainer safeguards."""

from pathlib import Path

from yaml import safe_load

from fec.fetch_plan import OWN, SHARED, sources_for

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "pipeline-nightly.yml"


def test_dry_run_paths_cover_fetch_owners() -> None:
    # The planner matches whole folders, but only fetch code starts a PR dry run.
    selected = {
        "pipeline/fec/": ("fetch_plan.py", "fetch_raw.py"),
        "pipeline/lobbying/": ("lda.py",),
        "pipeline/votes/": ("congress.py", "files.py", "house.py", "senate.py"),
    }
    expected = set()
    for owner in [*OWN, *SHARED]:
        if owner.endswith("/"):
            expected.update(owner + name for name in selected.get(owner, ("**",)))
        else:
            expected.add(owner)

    # These paths trigger a build using restored data, without choosing a fresh source.
    build_only = {
        "pipeline/bills/congressgov.py",
        "pipeline/publish/diff.py",
        "rules/models/promises/**",
    }
    doc = safe_load(WORKFLOW.read_text())
    # PyYAML parses the unquoted key "on" as True.
    paths = doc[True]["pull_request"]["paths"]
    assert set(paths) == expected | build_only
    for path in paths:
        target = ROOT / path.removesuffix("/**")
        assert target.exists(), path
        assert bool(sources_for([path])) == (path not in build_only), path


def steps() -> dict:
    doc = safe_load(WORKFLOW.read_text())
    return {step["name"]: step for step in doc["jobs"]["build"]["steps"] if "name" in step}


def test_a_failed_explainer_restore_fails_the_run() -> None:
    restore = steps()["Restore the explainer state"]
    assert restore.get("continue-on-error") is not True


def test_the_plan_step_submits_only_on_a_real_run() -> None:
    run = steps()["Plan the plain-English explainers"]["run"]
    assert "--submit" in run
    assert "${{ github.event_name }}" in run and '!= "pull_request"' in run
    assert "${{ inputs.dry_run }}" in run and '!= "true"' in run
