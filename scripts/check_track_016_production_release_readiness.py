#!/usr/bin/env python3
"""Validate Track 016 readiness while keeping accountable gates fail closed."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml


class Track016ReadinessError(ValueError):
    """Raised when the Track 016 readiness contract is inconsistent."""


COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
FALSE_CLAIMS = {
    "backup_owner_handoff_complete",
    "production_operations_enabled",
    "independent_operator_review_complete",
    "independent_security_review_complete",
    "release_authorized",
    "stable_release",
    "track_complete",
}
CURRENT_FALSE_CLAIMS = FALSE_CLAIMS | {
    "exact_candidate_owner_disposed",
    "controlled_data_activation",
    "empirical_activation",
    "public_aggregate_execution",
    "publication_authority",
}
CURRENT_READINESS = Path("docs/track-016-production-release-readiness-2026-12-27.yml")
LEGACY_READINESS = Path("docs/track-016-production-release-readiness-2026-08-21.yml")
METADATA = Path("conductor/tracks/016-security-reliability-operations/metadata.json")
PREPARATION_COMMIT = "e91b3ef6855f370238fccc0ac0cb29408c57e87b"
PREPARATION_TREE = "15633e56b4850826080ae2e904c2a8ef67beb7b7"
CURRENT_SCOPE = "reversible repository-owned synthetic/public preparation and security engineering"
GOVERNANCE_BINDINGS = {
    "docs/decisions/ADR-0009-agent-panel-owner-governance.md": (
        "74ce4e9c51e6d0308242d3f3ccd8f59bfbb973ab78ce97c3b741e7f7796bc211"
    ),
    "docs/decisions/ADR-0011-single-accountable-human-enforcement.md": (
        "f5382f614b7bcc865257c4e0accdb2f66dfe652c76226094bb6440d3b602cb32"
    ),
    "docs/decisions/2026-09-08-single-person-repository-operating-model.yml": (
        "b33bbade3e70bbb72b18704d716275e2bdf805784e80ea43f701870259557e9c"
    ),
    "docs/single-owner-agent-governance.yml": (
        "2f4c4d218e5e24ebf17606c323608438817fb1fdb967c19ceb64698e5b54650b"
    ),
    "docs/v1-acceptance-criteria.md": (
        "558c730c4e7fd0a39c1160c054fa99dba6d5a582acfcc4105b6fa1aa4115d9b5"
    ),
}
HISTORICAL_BINDINGS = {
    "docs/track-016-production-release-readiness-2026-12-20.yml": (
        "9e4a99caa6944e0679e809362476de3475d6545d83a725161d982dc1e2ab0a5f"
    ),
    LEGACY_READINESS.as_posix(): "4adcc1dc4d07745341d1b0197318f75fee9121bf53f6be3b324c2fd94678e5f3",
    "docs/decisions/2026-08-21-track-016-owner-exact-candidate-disposition.md": (
        "febff28e33d111babd670b4253ff7f1ac21133fd580024ca9f5da96e9f5d792b"
    ),
    "docs/track-016-owner-operated-exercise-receipt-2026-08-16.json": (
        "b31435c60e2e3986eb1befaf33d2682fe9747e09ee416e423f7e62f754b95c58"
    ),
    "manifests/operations/track-016-bounded-operations-2026-08-16.json": (
        "e36ed4a3d91a8f4fbcbf1dc592f0e5e7e929a6dd5b85c9e0fed3170258823dde"
    ),
}
PREPARATION_BINDINGS = {
    "uv.lock": "9a7be212df1e0d5a3d8f677b59bfc19b5fe01d96d19babf89e012742e70252f4",
    "rareburden.cdx.json": "9c71a1c6de06710d50c3a1b46d4a7670e608fc7fc42f58e1233259aadccd00d7",
    "docs/decisions/2026-12-19-pr-383-bounded-dependency-requalification.json": (
        "820bcdfbb14b713cd7ddfdbe2f5a2ad22dd823bc3b246e93058e5a4e792f659d"
    ),
}

# This version is a preparation contract. Later owner acceptance or release
# authorization needs its own attributable, exact-candidate decision.
CURRENT_SECTIONS: dict[str, Any] = {
    "schema_version": "2.0.0",
    "readiness_id": "track-016-sole-owner-preparation-2026-12-27",
    "track": "016-security-reliability-operations",
    "status": "blocked",
    "prepared_at": "2026-12-27",
    "scope": CURRENT_SCOPE,
    "governance": {
        "sole_accountable_human": "edithatogo",
        "repository_panel_output": "simulated_role_separated_advisory_panel",
        "agent_recommendation_is_approval": False,
        "owner_disposition": "owner_operated_not_independent_review",
        "second_human_repository_approval_required": False,
        "production_operations": "disabled",
        "release_runtime": "python3.13",
    },
    "continuity": {
        "accountable_owner": "edithatogo",
        "backup_owner_or_co_maintainer": "none",
        "recovery_material_confers_authority": False,
        "owner_unavailable_action": "freeze_protected_changes_production_and_release",
        "credential_compromise_action": "freeze_protected_changes_production_and_release",
        "future_human_role_requires_dated_governance_transition": True,
        "recovery_scope": "repository_owned_synthetic_offline_only",
        "owner_acceptance": "pending",
    },
    "production_operations_gate": {
        "state": "pending",
        "required_controls": {
            "support_and_security_fix_policy": "prepared_not_activated",
            "deployment_and_runbook": "prepared_not_exercised_in_production",
            "monitoring_and_incident_response": "synthetic_only",
            "backup_restore_and_rollback": "synthetic_only",
            "access_and_retention": "synthetic_public_scope_only",
            "capacity_and_resource_budget": "synthetic_only",
            "production_environment_receipt": None,
        },
        "blocked_by_tracks": ["004-federated-node-runner", "014-atlas-api-release"],
    },
    "qualifying_reviews": {
        "agent_panel": {
            "state": "pending",
            "receipt_locator": None,
            "advisory_only": True,
            "independent_human_review": False,
        },
        "independent_operator": {"state": "not_claimed", "receipt_locator": None},
        "independent_security": {"state": "not_claimed", "receipt_locator": None},
    },
    "external_fact_boundaries": {
        "third_party_rights": "scope_matched_evidence_required_when_applicable",
        "custodian_environment": "approved_environment_evidence_required_when_applicable",
        "independent_human_claims": "attributable_independent_evidence_required",
        "owner_or_agent_may_substitute_for_external_facts": False,
    },
    "exact_candidate_owner_disposition": {
        "state": "pending",
        "authority_model": "owner_operated_not_independent_review",
        "receipt_locator": None,
        "exact_candidate_commit": None,
        "exact_candidate_tree": None,
        "expires_at": None,
    },
    "previous_owner_disposition": {
        "state": "expired",
        "receipt_locator": (
            "docs/decisions/2026-08-21-track-016-owner-exact-candidate-disposition.md"
        ),
        "exact_candidate_commit": "fb4a0443fa207e13d15fbf326d46bf5df56f0ab5",
        "exact_candidate_tree": "7694ec20137fbac76ebf2a72df863f244caeafb8",
        "expires_at": "2026-09-20T00:00:00+10:00",
        "current_acceptance": False,
    },
    "release_authority": {
        "state": "pending",
        "accountable_owner": "edithatogo",
        "receipt_locator": None,
        "exact_candidate_commit": None,
        "exact_candidate_tree": None,
    },
    "claims": dict.fromkeys(CURRENT_FALSE_CLAIMS, False),
}


def required_paths() -> tuple[Path, ...]:
    """Return the fixed current-envelope inputs for source-archive validation."""
    return tuple(
        sorted(
            {
                CURRENT_READINESS,
                METADATA,
                *(Path(name) for name in GOVERNANCE_BINDINGS),
                *(Path(name) for name in HISTORICAL_BINDINGS),
                *(Path(name) for name in PREPARATION_BINDINGS),
            }
        )
    )


def _load(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise Track016ReadinessError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise Track016ReadinessError("readiness document must contain a mapping")
    return value


def _require_candidate(commit: Any, tree: Any, label: str) -> None:
    if not COMMIT.fullmatch(str(commit or "")) or not COMMIT.fullmatch(str(tree or "")):
        raise Track016ReadinessError(f"{label} requires exact commit and tree hashes")


def _receipt_gate(gate: dict[str, Any], label: str, *, independent: bool = False) -> None:
    state = gate.get("state")
    if state not in {"pending", "satisfied"}:
        raise Track016ReadinessError(f"{label} state must be pending or satisfied")
    if state == "satisfied":
        if not gate.get("receipt_locator"):
            raise Track016ReadinessError(f"{label} requires a receipt locator")
        _require_candidate(
            gate.get("exact_candidate_commit"), gate.get("exact_candidate_tree"), label
        )
        if independent and gate.get("reviewer_independent_of_owner_and_panel") is not True:
            raise Track016ReadinessError(f"{label} requires reviewer independence")


def _validate_v1(path: Path, root: Path) -> None:
    """Retain the received legacy contract; public use authenticates its bytes."""
    document = _load(path)
    if (
        document.get("schema_version") != "1.0.0"
        or document.get("track") != "016-security-reliability-operations"
    ):
        raise Track016ReadinessError("unexpected Track 016 readiness identity")
    metadata = json.loads(
        (root / "conductor/tracks/016-security-reliability-operations/metadata.json").read_text(
            encoding="utf-8"
        )
    )
    if document.get("status") != metadata.get("status"):
        completion_decision = (
            root / "docs/decisions/2026-09-06-track-016-owner-reference-disposition.yml"
        )
        if (
            document.get("status") == "planned"
            and metadata.get("status") == "complete"
            and completion_decision.is_file()
        ):
            pass
        else:
            raise Track016ReadinessError("readiness status must match Track 016 metadata")

    governance = document.get("governance", {})
    if governance.get("repository_panel_output") != "advisory":
        raise Track016ReadinessError("panel output must remain advisory")
    if governance.get("owner_disposition") != "owner_operated_not_independent_review":
        raise Track016ReadinessError("owner disposition cannot be independent review")
    if (
        governance.get("production_operations") != "disabled"
        or governance.get("release_runtime") != "python3.13"
    ):
        raise Track016ReadinessError(
            "production must remain disabled on the Python 3.13 release runtime"
        )

    candidate = document.get("candidate_input", {})
    _require_candidate(candidate.get("commit"), candidate.get("tree"), "candidate input")
    if candidate.get("exact_release_candidate") is not False:
        raise Track016ReadinessError(
            "preparation input cannot be promoted to an exact release candidate"
        )
    for evidence in candidate.get("evidence", []):
        evidence_path = root / str(evidence.get("path", ""))
        expected = str(evidence.get("sha256", ""))
        if not SHA256.fullmatch(expected) or not evidence_path.is_file():
            raise Track016ReadinessError(
                "candidate evidence requires an existing SHA-256-bound file"
            )
        observed = hashlib.sha256(evidence_path.read_bytes()).hexdigest()
        if observed != expected:
            raise Track016ReadinessError(f"candidate evidence hash drift: {evidence_path}")

    backup = document.get("backup_owner_handoff", {})
    if backup.get("state") not in {"pending", "satisfied"}:
        raise Track016ReadinessError("backup handoff state must be pending or satisfied")
    if (
        backup.get("primary_owner") != "edithatogo"
        or backup.get("backup_identity") != "privacy_preserving_private_role"
    ):
        raise Track016ReadinessError(
            "bounded primary and privacy-preserving backup roles must remain explicit"
        )
    if backup.get("state") == "satisfied":
        receipt = backup.get("required_receipt", {})
        required = ("locator", "scope", "escalation_path", "expires_at", "revocation_method")
        if (
            any(not receipt.get(field) for field in required)
            or receipt.get("handoff_exercise_passed") is not True
        ):
            raise Track016ReadinessError(
                "backup handoff requires scoped, expiring exercised receipt"
            )
        _require_candidate(
            receipt.get("candidate_commit"), receipt.get("candidate_tree"), "backup handoff"
        )
        try:
            expiry = datetime.fromisoformat(str(receipt["expires_at"]).replace("Z", "+00:00"))
        except ValueError as exc:
            raise Track016ReadinessError("backup handoff expiry must be ISO-8601") from exc
        if expiry <= datetime.now(UTC):
            raise Track016ReadinessError("backup handoff receipt is expired")

    operations = document.get("production_operations_gate", {})
    if operations.get("state") not in {"pending", "satisfied"}:
        raise Track016ReadinessError("production operations state must be pending or satisfied")
    if operations.get("state") == "satisfied":
        controls = operations.get("required_controls", {})
        if any(
            value
            in {
                None,
                "synthetic_only",
                "prepared_not_activated",
                "prepared_not_exercised_in_production",
                "owner_operated_synthetic_only",
                "synthetic_public_scope_only",
            }
            for value in controls.values()
        ):
            raise Track016ReadinessError(
                "production operations require qualifying control receipts"
            )

    reviews = document.get("qualifying_reviews", {})
    _receipt_gate(reviews.get("independent_operator", {}), "independent operator", independent=True)
    _receipt_gate(reviews.get("independent_security", {}), "independent security", independent=True)
    _receipt_gate(document.get("exact_candidate_owner_disposition", {}), "owner disposition")
    owner_disposition = document.get("exact_candidate_owner_disposition", {})
    if owner_disposition.get("authority_model") != "owner_operated_not_independent_review":
        raise Track016ReadinessError("owner disposition authority must remain owner-operated")
    disposed = owner_disposition.get("state") == "satisfied"
    if document.get("claims", {}).get("exact_candidate_owner_disposed") is not disposed:
        raise Track016ReadinessError("owner disposition claim must match its receipt gate")
    if disposed:
        receipt_path = root / str(owner_disposition.get("receipt_locator", ""))
        if not receipt_path.is_file():
            raise Track016ReadinessError("owner disposition receipt must exist")
        try:
            expiry = datetime.fromisoformat(
                str(owner_disposition.get("expires_at", "")).replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise Track016ReadinessError("owner disposition expiry must be ISO-8601") from exc
        if expiry <= datetime.now(UTC):
            raise Track016ReadinessError("owner disposition is expired")
    _receipt_gate(document.get("release_authority", {}), "release authority")

    claims = document.get("claims", {})
    if any(claims.get(name) is not False for name in FALSE_CLAIMS):
        raise Track016ReadinessError("blocked Track 016 claims must remain false")


def _exact(observed: Any, expected: Any, label: str) -> None:
    # JSON distinguishes false from 0 and rejects additional authority fields.
    try:
        matches = json.dumps(observed, sort_keys=True, allow_nan=False) == json.dumps(
            expected, sort_keys=True, allow_nan=False
        )
    except (TypeError, ValueError) as exc:
        raise Track016ReadinessError(
            f"{label} must match the current preparation contract"
        ) from exc
    if not matches:
        raise Track016ReadinessError(f"{label} must match the current preparation contract")


def _bound_file(root: Path, relative: Any, expected: Any, label: str) -> Path:
    if (
        not isinstance(relative, str)
        or "\\" in relative
        or ":" in relative
        or any(part in {"", ".", ".."} for part in relative.split("/"))
        or Path(relative).is_absolute()
        or not isinstance(expected, str)
        or not SHA256.fullmatch(expected)
    ):
        raise Track016ReadinessError(f"{label} requires a relative SHA-256-bound file")
    try:
        path = (root / relative).resolve(strict=True)
        path.relative_to(root.resolve())
        if not path.is_file():
            raise ValueError("not a file")
        observed = hashlib.sha256(path.read_bytes()).hexdigest()
    except (OSError, RuntimeError, ValueError) as exc:
        raise Track016ReadinessError(
            f"{label} requires an existing contained file: {relative}"
        ) from exc
    if observed != expected:
        raise Track016ReadinessError(f"{label} hash drift: {relative}")
    return path


def _bindings(root: Path, rows: Any, expected: dict[str, str], label: str) -> None:
    if not isinstance(rows, list):
        raise Track016ReadinessError(f"{label} must contain the fixed file bindings")
    observed = {}
    for row in rows:
        if (
            not isinstance(row, dict)
            or set(row) != {"path", "sha256"}
            or not isinstance(row.get("path"), str)
            or row["path"] in observed
        ):
            raise Track016ReadinessError(f"{label} contains an invalid or duplicate file binding")
        observed[row["path"]] = row["sha256"]
    _exact(observed, expected, label)
    for relative, digest in expected.items():
        _bound_file(root, relative, digest, label)


def _recovery_receipt(path: Path, *, expected_commit: str, expected_tree: str) -> dict[str, Any]:
    try:
        from scripts.check_release_recovery import RecoveryError, validate_receipt
    except ModuleNotFoundError:
        try:
            from check_release_recovery import RecoveryError, validate_receipt
        except ImportError as exc:
            raise Track016ReadinessError("recovery receipt validator is unavailable") from exc
    try:
        return validate_receipt(path, expected_commit=expected_commit, expected_tree=expected_tree)
    except (RecoveryError, OSError) as exc:
        raise Track016ReadinessError(f"technical recovery receipt is invalid: {exc}") from exc


def _technical_recovery(root: Path, evidence: Any) -> None:
    pending = {
        "state": "pending",
        "scope": "offline_repository_recovery",
        "receipt_locator": None,
        "receipt_sha256": None,
        "candidate_commit": None,
        "candidate_tree": None,
    }
    if not isinstance(evidence, dict) or set(evidence) != set(pending):
        raise Track016ReadinessError("technical recovery evidence has unexpected fields")
    if evidence["state"] == "pending":
        _exact(evidence, pending, "pending technical recovery evidence")
        return
    if evidence["state"] != "recorded":
        raise Track016ReadinessError(
            "technical recovery evidence state must be pending or recorded"
        )
    _exact(evidence["scope"], pending["scope"], "technical recovery scope")
    commit, tree = evidence["candidate_commit"], evidence["candidate_tree"]
    if not all(isinstance(value, str) and COMMIT.fullmatch(value) for value in (commit, tree)):
        raise Track016ReadinessError("technical recovery requires exact commit and tree hashes")
    path = _bound_file(
        root, evidence["receipt_locator"], evidence["receipt_sha256"], "technical recovery receipt"
    )
    receipt = _recovery_receipt(path, expected_commit=commit, expected_tree=tree)
    if not isinstance(receipt, dict):
        raise Track016ReadinessError("technical recovery receipt must contain a mapping")
    for key, expected in {
        "record_type": "repository_release_recovery_qualification",
        "schema_version": "1.0",
        "scope": "offline_repository_recovery",
        "candidate": {"commit": commit, "tree": tree},
        "outcome": "passed",
        "executed_by": {"kind": "agent", "independent": False},
        "claims": {
            "owner_acceptance": False,
            "independent_review": False,
            "production_authorized": False,
            "release_authorized": False,
        },
    }.items():
        _exact(receipt.get(key), expected, f"technical recovery receipt {key}")


def validate(path: Path, root: Path, *, historical: bool = False) -> None:
    """Validate current preparation, or explicitly authenticate the legacy record."""
    document = _load(path)
    if historical:
        expected = HISTORICAL_BINDINGS[LEGACY_READINESS.as_posix()]
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise Track016ReadinessError("historical readiness must retain its received SHA-256")
        _validate_v1(path, root)
        return
    if document.get("schema_version") != "2.0.0":
        raise Track016ReadinessError(
            "current readiness requires version 2; use explicit historical mode for version 1"
        )
    expected_fields = set(CURRENT_SECTIONS) | {
        "governance_bindings",
        "historical_bindings",
        "candidate_input",
        "technical_recovery_evidence",
    }
    if set(document) != expected_fields:
        raise Track016ReadinessError("current readiness has unexpected or missing fields")
    for key, expected in CURRENT_SECTIONS.items():
        _exact(document[key], expected, key)
    metadata = _load(root / METADATA)
    _exact(metadata.get("id"), CURRENT_SECTIONS["track"], "Track 016 metadata identity")
    _exact(metadata.get("status"), "blocked", "Track 016 metadata status")
    _bindings(root, document["governance_bindings"], GOVERNANCE_BINDINGS, "governance bindings")
    _bindings(root, document["historical_bindings"], HISTORICAL_BINDINGS, "historical bindings")
    candidate = document["candidate_input"]
    if not isinstance(candidate, dict) or set(candidate) != {
        "commit",
        "tree",
        "exact_release_candidate",
        "purpose",
        "evidence",
    }:
        raise Track016ReadinessError("candidate input has unexpected or missing fields")
    _exact(
        {key: value for key, value in candidate.items() if key != "evidence"},
        {
            "commit": PREPARATION_COMMIT,
            "tree": PREPARATION_TREE,
            "exact_release_candidate": False,
            "purpose": "received technical preparation baseline; no current candidate acceptance",
        },
        "candidate input",
    )
    _bindings(root, candidate["evidence"], PREPARATION_BINDINGS, "preparation bindings")
    _technical_recovery(root, document["technical_recovery_evidence"])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("readiness", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--historical", action="store_true", help="authenticate the received version 1 record only"
    )
    args = parser.parse_args()
    try:
        validate(args.readiness.resolve(), args.root.resolve(), historical=args.historical)
    except (Track016ReadinessError, OSError, json.JSONDecodeError) as exc:
        print(f"Track 016 production/release readiness failed: {exc}")
        return 1
    scope = "historical record" if args.historical else "sole-owner preparation contract"
    print(
        f"Track 016 {scope} passed; current owner, production and release authority remain pending."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
