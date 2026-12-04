"""Keep the match review issue in step with the staged matches.

Run by the match-review workflow (and by hand with --dry-run):

    python3 update_match_issue.py [--dry-run]

Reads the pinned general results and candidate master, runs
the matcher, and makes the repo's standing "Match review
queue" issue show the staged proposals as checkboxes, one
per pair the matcher would not make on its own. Checking a
box is the approval; checked boxes are carried forward when
the issue updates, so a refresh never erases a decision.

Phase one (MATCHER.md): a person translates the checked
boxes into entries in results/match_overrides.py. This
script never writes an override itself.
"""

import json
import logging
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fec.candidate_reader import read_candidates
from fec.files import FILES as FEC_FILES
from results.files import FILES as RESULT_FILES
from results.match_overrides import MATCH_OVERRIDES
from results.matcher import Proposal, match_results, parties_agree
from results.result_reader import read_results

REPO_ROOT = Path(__file__).parent
CANDIDATES_PIN = REPO_ROOT / FEC_FILES["cn"].pinned_path(2026)
RESULTS_PIN = REPO_ROOT / RESULT_FILES["general"].pinned_path(2026)
TITLE = "Match review queue"
LABEL = "match-review"
BODY_LIMIT = 60_000  # the API's own limit for an issue body is 65,536


def proposal_prefix(proposal: Proposal) -> str:
    """The stable part of a proposal's line: who, to whom, where.
    Scores can move between runs; this is what a check mark
    attaches to."""
    p = proposal
    return (
        f"{p.result.name} → {p.candidate.display_name} "
        f"({p.candidate.id.value}, {p.result.race.title})"
    )


def proposal_line(proposal: Proposal, checked: bool) -> str:
    p = proposal
    margin = f"{p.margin:.3f}" if p.margin is not None else "—"
    agreement = (
        "parties agree" if parties_agree(p.result.party, p.candidate.party) else "parties disagree"
    )
    box = "x" if checked else " "
    return (
        f"- [{box}] {proposal_prefix(p)} · score {p.score:.3f} · margin {margin} "
        f"· {agreement} · {p.reason}"
    )


def checked_prefixes(body: str) -> set[str]:
    """The prefixes of the checked lines in an issue body."""
    found = set()
    for line in body.splitlines():
        if line.startswith("- [x] "):
            found.add(line[len("- [x] ") :].split(" · score ")[0])
    return found


def build_body(staged: list[Proposal], checked: set[str]) -> str:
    lines = [
        "The matcher's staged proposals for the 2026 general results: the",
        "pairs it would not make on its own (MATCHER.md). Check a box to",
        "approve the match. Checked boxes are carried forward when this",
        "issue updates, and are translated into overrides in",
        "results/match_overrides.py by hand.",
        "",
        f"**{len(staged)} staged.** The full record is the match report",
        "beside the results pin.",
        "",
    ]
    staged = sorted(staged, key=lambda p: (-p.score, p.result.name))
    shown = 0
    for proposal in staged:
        line = proposal_line(proposal, proposal_prefix(proposal) in checked)
        if len("\n".join(lines)) + len(line) > BODY_LIMIT:
            break
        lines.append(line)
        shown += 1
    if shown < len(staged):
        lines.append(f"- …and {len(staged) - shown} more, in the match report")
    return "\n".join(lines) + "\n"


def api(method: str, path: str, payload: dict | None = None) -> dict:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read() or b"{}")


def find_issue() -> dict | None:
    issues = api("GET", f"issues?state=all&labels={LABEL}&per_page=1")
    return issues[0] if issues else None


def ensure_label() -> None:
    try:
        api("GET", f"labels/{LABEL}")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        api(
            "POST",
            "labels",
            {"name": LABEL, "color": "fbca04", "description": "The matcher's staged proposals"},
        )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = [c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026]
    results = read_results(RESULTS_PIN)
    staged = match_results(results, candidates, MATCH_OVERRIDES).staged

    if "--dry-run" in sys.argv:
        print(build_body(staged, set()))
        return

    issue = find_issue()
    if not staged:
        if issue and issue["state"] == "open":
            api("POST", f"issues/{issue['number']}/comments", {"body": "The staged queue is empty; closing."})
            api("PATCH", f"issues/{issue['number']}", {"state": "closed", "state_reason": "completed"})
            logging.info("Queue empty; closed the review issue.")
        else:
            logging.info("Queue empty; no open review issue.")
        return

    checked = checked_prefixes(issue["body"]) if issue and issue.get("body") else set()
    body = build_body(staged, checked)
    if issue is None:
        ensure_label()
        created = api("POST", "issues", {"title": TITLE, "body": body, "labels": [LABEL]})
        logging.info(f"Opened the review issue: #{created['number']} with {len(staged)} staged.")
        return
    if issue["state"] == "closed":
        api("PATCH", f"issues/{issue['number']}", {"state": "open", "body": body})
        api(
            "POST",
            f"issues/{issue['number']}/comments",
            {"body": f"Reopened: {len(staged)} matches are staged for review."},
        )
        logging.info(f"Reopened the review issue with {len(staged)} staged.")
        return
    if issue.get("body") == body:
        logging.info("The review issue is already current.")
        return
    api("PATCH", f"issues/{issue['number']}", {"body": body})
    carried = len(checked & {proposal_prefix(p) for p in staged})
    api(
        "POST",
        f"issues/{issue['number']}/comments",
        {
            "body": f"Queue updated: {len(staged)} staged, "
            f"{carried} checked and awaiting translation into overrides."
        },
    )
    logging.info(f"Updated the review issue: {len(staged)} staged, {carried} checked.")


if __name__ == "__main__":
    main()
