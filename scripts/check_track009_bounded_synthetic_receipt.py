#!/usr/bin/env python3
"""Validate the bounded Track 009 synthetic technical sub-completion."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from rareburden.schema import SchemaValidationError, validate_document_files
except ModuleNotFoundError:  # Direct script execution from a source checkout.
    sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
    from rareburden.schema import SchemaValidationError, validate_document_files

try:
    from scripts.build_track009_v04_candidate import build
    from scripts.check_dependency_maintenance_qualification import (
        APPROVAL,
        CURRENT_LOCK_SHA256,
        SOURCE_COMMIT,
        ApprovalError,
        approved_source_tree,
    )
    from scripts.check_dependency_maintenance_qualification import (
        validate as validate_approval,
    )
    from scripts.check_track009_candidate_containment import (
        ALLOWED_EXPORTS,
        ALLOWED_INPUTS,
        CandidateContainmentError,
    )
    from scripts.check_track009_candidate_containment import (
        validate as validate_containment,
    )
    from scripts.check_track009_source_profile_role import validate as validate_profile_role
except ModuleNotFoundError:  # Direct script execution has scripts/ on sys.path.
    from build_track009_v04_candidate import build
    from check_dependency_maintenance_qualification import (
        APPROVAL,
        CURRENT_LOCK_SHA256,
        SOURCE_COMMIT,
        ApprovalError,
        approved_source_tree,
    )
    from check_dependency_maintenance_qualification import (
        validate as validate_approval,
    )
    from check_track009_candidate_containment import (
        ALLOWED_EXPORTS,
        ALLOWED_INPUTS,
        CandidateContainmentError,
    )
    from check_track009_candidate_containment import (
        validate as validate_containment,
    )
    from check_track009_source_profile_role import validate as validate_profile_role


class Track009SyntheticReceiptError(ValueError):
    """Raised when scoped Track 009 completion escapes its synthetic boundary."""


ROOT = Path(__file__).parents[1]
RECEIPT = Path("docs/track-009-bounded-synthetic-technical-receipt-2026-12-19.yml")
SCHEMA = Path("schemas/track-009-bounded-synthetic-technical-receipt.schema.json")
MATRIX = Path("examples/ledger/source-profile-role-structural-synthetic.yml")
MATRIX_SCHEMA = Path("schemas/source-profile-role-structural-assessment.schema.json")
CURRENT_MANIFEST = Path("manifests/ledger/track-009-maintenance-proposed-2026-12-19.json")
CURRENT_MIGRATION = Path(
    "manifests/ledger/track-009-maintenance-proposed-migration-2026-12-19.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _resolve(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value:
        raise Track009SyntheticReceiptError("receipt path is missing")
    path = (root / value).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError as exc:
        raise Track009SyntheticReceiptError(f"receipt path escapes repository: {value}") from exc
    if not path.is_file():
        raise Track009SyntheticReceiptError(f"receipt artifact is missing: {value}")
    return path


def _git_tree(root: Path, commit: str) -> str:
    if commit == SOURCE_COMMIT:
        try:
            return approved_source_tree(root)
        except ApprovalError as exc:
            raise Track009SyntheticReceiptError(str(exc)) from exc
    # Mutation tests use an isolated artifact root without a .git directory;
    # production validation always runs from the repository root.
    git_root = root if (root / ".git").exists() else ROOT
    try:
        return subprocess.run(
            ["git", "rev-parse", f"{commit}^{{tree}}"],
            cwd=git_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise Track009SyntheticReceiptError("candidate commit cannot be resolved") from exc


def _git_tree_commit(root: Path, commit: str, expected_tree: str) -> str:
    tree = _git_tree(root, commit)
    if tree != expected_tree:
        raise Track009SyntheticReceiptError("candidate commit/tree binding drift")
    return commit


def _validate_current_renewal(
    root: Path,
    candidate: dict[str, Any],
    manifest: dict[str, Any],
    review_document: dict[str, Any],
) -> None:
    """Require the owner's current decision and replay the current locked candidate."""
    try:
        approval = validate_approval(root)
    except ApprovalError as exc:
        raise Track009SyntheticReceiptError(f"current dependency approval failed: {exc}") from exc
    # PR383 binds the original receipt to the original lock. The five-input
    # renewal binds the current checkout separately, before the export replay.
    if _sha256(_resolve(root, "uv.lock")) != CURRENT_LOCK_SHA256:
        raise Track009SyntheticReceiptError("candidate hash drift: uv.lock")
    source = approval["source"]
    if (
        candidate["repository_commit"] != source["commit"]
        or candidate["repository_tree"] != source["tree"]
        or candidate["commit"] != source["commit"]
        or candidate["tree"] != source["tree"]
        or candidate["lockfile"] != "uv.lock"
        or candidate["lockfile_sha256"] != source["lockfile_sha256"]
        or candidate["manifest"] != CURRENT_MANIFEST.as_posix()
        or candidate["migration_receipt"] != CURRENT_MIGRATION.as_posix()
        or candidate["profile_role_matrix"] != MATRIX.as_posix()
    ):
        raise Track009SyntheticReceiptError("current renewal candidate binding drift")
    if (
        APPROVAL.as_posix() not in review_document["evidence"]["references"]
        or review_document["owner_decision"]["decided_at_utc"] != approval["recorded_at_utc"]
    ):
        raise Track009SyntheticReceiptError("current renewal owner attribution drift")

    ledgers = [Path(row["path"]) for row in manifest["input_ledgers"]]
    exports = [Path(row["path"]) for row in manifest["exports"]]
    if {path.as_posix() for path in ledgers} != ALLOWED_INPUTS or {
        path.as_posix() for path in exports
    } != ALLOWED_EXPORTS:
        raise Track009SyntheticReceiptError("current renewal synthetic inventory drift")
    schema = Path(candidate["schema"])
    regenerated = [*exports, CURRENT_MANIFEST, CURRENT_MIGRATION]
    runs: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="track009-current-renewal-") as temporary:
        for index in range(2):
            run_root = Path(temporary) / f"run-{index + 1}"
            runs.append(run_root)
            for relative in [schema, *ledgers]:
                target = run_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(_resolve(root, relative.as_posix()), target)
            build(
                root=run_root,
                source_commit=source["commit"],
                source_tree=source["tree"],
                schema=schema,
                ledgers=ledgers,
                exports=exports,
                manifest=CURRENT_MANIFEST,
                migration=CURRENT_MIGRATION,
            )
        for relative in regenerated:
            first = (runs[0] / relative).read_bytes()
            if first != (runs[1] / relative).read_bytes():
                raise Track009SyntheticReceiptError(
                    f"current renewal nondeterministic regeneration: {relative}"
                )
            if first != _resolve(root, relative.as_posix()).read_bytes():
                raise Track009SyntheticReceiptError(
                    f"current renewal checked-in regeneration drift: {relative}"
                )


def validate(root: Path, receipt_path: Path = RECEIPT, schema_path: Path = SCHEMA) -> None:
    receipt = validate_document_files(root / receipt_path, root / schema_path)
    candidate = receipt["candidate"]
    if _git_tree(root, candidate["commit"]) != candidate["tree"]:
        raise Track009SyntheticReceiptError("candidate commit/tree binding drift")

    review = receipt["review_packet"]
    review_path = _resolve(root, review["path"])
    if _sha256(review_path) != review["sha256"]:
        raise Track009SyntheticReceiptError("review packet hash drift")
    if review["candidate_commit"] != _git_tree_commit(
        root, review["candidate_commit"], review["candidate_tree"]
    ):
        raise Track009SyntheticReceiptError("review packet candidate binding drift")
    if (
        candidate["repository_commit"] != review["candidate_commit"]
        or candidate["repository_tree"] != review["candidate_tree"]
    ):
        raise Track009SyntheticReceiptError("repository candidate binding drift")
    review_document = validate_document_files(
        review_path,
        root / "schemas/agent-owner-decision-packet.schema.json",
    )
    recommendation = review_document["recommendation"]
    owner_decision = review_document["owner_decision"]
    options = review_document["options"]
    option_a = next((option for option in options if option["id"] == "A"), None)
    if (
        recommendation["option_id"] != "A"
        or not isinstance(option_a, dict)
        or option_a["disposition"] != "accept"
        or owner_decision["status"] != "recorded"
        or owner_decision["selected_option_id"] != "A"
        or owner_decision["decided_by"] != "edithatogo"
        or review_document["candidate"]["commit"] != candidate["repository_commit"]
        or review_document["candidate"]["tree"] != candidate["repository_tree"]
        or review_document["candidate"]["evidence_manifest_sha256"] != candidate["manifest_sha256"]
    ):
        raise Track009SyntheticReceiptError("review packet does not accept this exact candidate")

    for path_field, hash_field in (
        ("manifest", "manifest_sha256"),
        ("migration_receipt", "migration_sha256"),
        ("schema", "schema_sha256"),
        ("profile_role_matrix", "profile_role_matrix_sha256"),
    ):
        path = _resolve(root, candidate[path_field])
        if _sha256(path) != candidate[hash_field]:
            raise Track009SyntheticReceiptError(f"candidate hash drift: {candidate[path_field]}")

    manifest = json.loads(_resolve(root, candidate["manifest"]).read_text(encoding="utf-8"))
    if (
        manifest.get("source_commit") != candidate["commit"]
        or manifest.get("source_tree") != candidate["tree"]
    ):
        raise Track009SyntheticReceiptError("candidate manifest source binding drift")
    if (
        manifest.get("schema", {}).get("path") != candidate["schema"]
        or manifest.get("migration_receipt", {}).get("path") != candidate["migration_receipt"]
    ):
        raise Track009SyntheticReceiptError("candidate artifact binding drift")
    if (
        manifest.get("candidate_status") != "prepared_synthetic_only_not_frozen"
        or manifest.get("track") != "009-evidence-parameter-ledger"
        or any(value is not False for value in manifest.get("claims", {}).values())
    ):
        raise Track009SyntheticReceiptError("candidate manifest overstates synthetic scope")

    _validate_current_renewal(root, candidate, manifest, review_document)
    validate_profile_role(root, MATRIX, MATRIX_SCHEMA)
    try:
        validate_containment(root)
    except CandidateContainmentError as exc:
        raise Track009SyntheticReceiptError(f"candidate containment drift: {exc}") from exc

    blocker_ids = [row["id"] for row in receipt["global_blockers"]]
    if blocker_ids != ["EPI-MED-01", "EPI-MED-02", "GOV-MED-01"]:
        raise Track009SyntheticReceiptError("global blockers must remain explicit and ordered")

    metadata_path = root / "conductor/archive/009-evidence-parameter-ledger/metadata.json"
    metadata: dict[str, Any] = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("status") not in {"blocked", "complete"}:
        raise Track009SyntheticReceiptError("global Track 009 status must remain bounded")
    if (
        receipt["status"] == "bounded_synthetic_nonclinical_candidate_complete"
        and receipt["owner_disposition"]["decision"] != "accept_bounded_subcompletion"
    ):
        raise Track009SyntheticReceiptError(
            "completed receipt requires accepted bounded subcompletion"
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path, nargs="?", default=RECEIPT)
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        validate(args.root.resolve(), args.receipt, args.schema)
    except (OSError, SchemaValidationError, Track009SyntheticReceiptError) as exc:
        print(f"Track 009 bounded synthetic receipt failed: {exc}")
        return 1
    print(
        "Track 009 current dependency renewal passed; original receipt and renewed live inputs "
        "match their decisions, exports regenerate, and empirical gates remain blocked."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
