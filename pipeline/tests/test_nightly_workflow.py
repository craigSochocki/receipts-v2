"""The nightly workflow's explainer steps, read as data: a failed restore of the
explainer state fails the run instead of starting empty, and no pull request or
dry run can reach a paid submission, however the repository variable is set."""

from pathlib import Path

from yaml import safe_load

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "pipeline-nightly.yml"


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
