"""Export the coded vocabularies as a data file for the site.

Run from the repo root:

    python3 -m exporters.vocabularies

Writes docs/vocabularies.json: every coded enum in the domain,
each member with its code, its display label, and its
description. The site reads its vocabulary from here instead
of keeping its own copies, so a code's meaning is stated once,
in the model, and the front end cannot drift from it.
"""

import json
import logging
from pathlib import Path

from fec.candidate import Office, Party, State
from fec.coded_enum import CodedEnum
from fec.committee import CommitteeType, OrganizationType
from fec.labels import label
from fec.linkage import Designation
from fec.transaction import TransactionKind
from results.race import Stage
from results.result import Outcome

REPO_ROOT = Path(__file__).parent.parent
OUT = REPO_ROOT / "docs" / "vocabularies.json"

VOCABULARIES: dict[str, type[CodedEnum]] = {
    "committee_type": CommitteeType,
    "organization_type": OrganizationType,
    "office": Office,
    "party": Party,
    "state": State,
    "designation": Designation,
    "transaction_kind": TransactionKind,
    "outcome": Outcome,
    "stage": Stage,
}


def entries(enum: type[CodedEnum]) -> list[dict[str, str]]:
    return [
        {"code": member.code, "label": label(member), "description": member.description}
        for member in enum
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    vocabularies = {name: entries(enum) for name, enum in VOCABULARIES.items()}
    OUT.write_text(json.dumps(vocabularies, indent=2) + "\n")
    members = sum(len(v) for v in vocabularies.values())
    logging.info(
        f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(vocabularies)} vocabularies, {members} members."
    )


if __name__ == "__main__":
    main()
