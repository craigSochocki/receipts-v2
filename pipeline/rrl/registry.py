"""The sealed-input registry: the fields a publish block may read.

Built from the dbt manifest when one is on disk; each field carries
the unit the strict type checker enforces. Models in the staging
layer (and anything that is not a dbt model) are left out, so a
publish block cannot read un-cleaned data.
"""

import json
from pathlib import Path

# The funding subset's inputs, with units. Marks and campaign
# summaries are money, in integer cents (locked in the funding
# session, Dec 21, 2026; see RRL.md).
FUNDING_UNITS: dict[str, dict[str, str]] = {
    "marks": {
        "corporate_pac_kept": "cents",
        "aipac_kept": "cents",
        "udp_for": "cents",
    },
    "campaign_summaries": {
        "individual": "cents",
        "committee": "cents",
        "party": "cents",
        "own_money": "cents",
        "loans": "cents",
        "transfers": "cents",
    },
}

# The votes record's inputs: the facts about each member's procedural votes
# (rules/models/votes/member_procedural_votes.sql). All are named states.
VOTES_UNITS: dict[str, dict[str, str]] = {
    "procedural": {
        "roll_call_kind": "kind",
        "side": "side",
        "carried": "answer",
        "final_vote_after": "answer",
        "last_gate": "answer",
        "leader_no": "answer",
    },
}


class Registry:
    def __init__(self, models: dict[str, dict[str, str]]):
        self.models = models

    def unit_of(self, model: str, field: str) -> str | None:
        return self.models.get(model, {}).get(field)

    def has_model(self, model: str) -> bool:
        return model in self.models


def funding_registry() -> Registry:
    return Registry({m: dict(f) for m, f in FUNDING_UNITS.items()})


def rules_registry() -> Registry:
    """Every sealed input the production ruleset reads."""
    return Registry({m: dict(f) for m, f in (FUNDING_UNITS | VOTES_UNITS).items()})


def from_manifest(path: str | Path, units: dict[str, dict[str, str]]) -> Registry:
    """Registry from a dbt manifest.json; staging models are excluded."""
    manifest = json.loads(Path(path).read_text())
    models: dict[str, dict[str, str]] = {}
    for node in manifest.get("nodes", {}).values():
        if node.get("resource_type") != "model":
            continue
        if "/staging/" in node.get("original_file_path", ""):
            continue
        name = node["name"]
        models[name] = {
            col: units.get(name, {}).get(col, "cents") for col in node.get("columns", {})
        }
    return Registry(models)
