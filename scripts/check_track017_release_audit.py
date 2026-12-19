#!/usr/bin/env python3
"""Audit retained Track 017 evidence without inventing current build execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_source_identity import inspect_source

REQUIRED = (
    "docs/v1-release-candidate-checklist-017.md",
    "docs/v1-evidence-index-2026-08-16.md",
    "docs/track-017-real-data-adoption-guidance-2026-09-08.yml",
    "manifests/release/v1-evidence-index-2026-08-16.json",
    "manifests/release/track-017-bounded-exercises-2026-08-16.json",
)


def audit(root: Path) -> dict[str, object]:
    hashes: dict[str, str] = {}
    for relative in REQUIRED:
        path = root / relative
        if not path.is_file():
            raise ValueError(f"missing Track 017 evidence: {relative}")
        hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    metadata = json.loads(
        (root / "conductor/tracks/017-documentation-adoption-v1/metadata.json").read_text(
            encoding="utf-8"
        )
    )
    if metadata.get("status") != "blocked":
        raise ValueError("Track 017 metadata must remain blocked")
    return {
        "schema_version": "2.0.0",
        "track_id": "017-documentation-adoption-v1",
        "inspected_source": inspect_source(root),
        "evidence_sha256": hashes,
        "evidence_scope": "retained_dated_records_not_current_candidate_execution",
        "current_candidate_builds_executed_by_this_audit": 0,
        "current_reproduction_executed_by_this_audit": False,
        "owner_acceptance": False,
        "independent_review": False,
        "stable_release_authorized": False,
        "tag_created": False,
        "publication_verified": False,
        "post_publication_verification": False,
        "status": "blocked_applicable_release_gates_remain",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(audit(args.root), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
