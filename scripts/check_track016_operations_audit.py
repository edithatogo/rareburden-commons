#!/usr/bin/env python3
"""Audit current Track 016 preparation without claiming an executed exercise."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_source_identity import inspect_source
from scripts.check_track_016_production_release_readiness import validate

REQUIRED = (
    "docs/track-016-production-release-readiness-2026-12-20.yml",
    "docs/decisions/2026-09-08-single-person-repository-operating-model.yml",
    "docs/track-016-owner-operated-exercise-receipt-2026-08-16.json",
    "docs/track-016-real-data-operations-boundary-2026-09-08.yml",
)


def audit(root: Path) -> dict[str, object]:
    validate(root / REQUIRED[0], root)
    hashes: dict[str, str] = {}
    for relative in REQUIRED:
        path = root / relative
        if not path.is_file():
            raise ValueError(f"missing Track 016 evidence: {relative}")
        hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    readiness = yaml.safe_load((root / REQUIRED[0]).read_text(encoding="utf-8"))
    return {
        "schema_version": "2.0.0",
        "track_id": "016-security-reliability-operations",
        "preparation_input": readiness["candidate_input"],
        "inspected_source": inspect_source(root),
        "evidence_sha256": hashes,
        "audit_result": "current_preparation_contract_consistent",
        "execution_evidence": "not_generated_by_this_metadata_audit",
        "owner_acceptance": False,
        "independent_security_review": False,
        "independent_operator_review": False,
        "production_operations": False,
        "release_authorized": False,
        "publication_verified": False,
        "status": "blocked_applicable_operations_and_release_gates_remain",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(audit(args.root), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
