#!/usr/bin/env python3
"""Validate Track 010 alpha readiness without approving or freezing interfaces."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker, ValidationError


class Track010ReadinessError(ValueError):
    """Raised when the Track 010 alpha-readiness contract is inconsistent."""


FALSE_CLAIMS = {
    "scientific_approval",
    "engineering_approval",
    "patient_community_approval",
    "community_representation",
    "empirical_parameter_activation",
    "controlled_data_activation",
    "public_aggregate_execution",
    "publication_authority",
    "production_release_authority",
    "independent_review",
    "empirical_or_production_activation",
}
TRUE_CLAIMS = {"agent_panel_review_complete", "alpha_interface_frozen", "track_complete"}
FREEZE_DECISION_FALSE_CLAIMS = {
    "independent_review",
    "scientific_approval",
    "engineering_approval",
    "patient_community_approval",
    "community_representation",
    "empirical_parameter_activation",
    "controlled_data_activation",
    "public_aggregate_execution",
    "publication_authority",
    "production_release_authority",
}
REVIEW_RECEIPTS = {
    "scientific_statistical_agent_receipt": (
        "scientific_statistical_agent",
        ("scientific_approval",),
    ),
    "engineering_agent_receipt": (
        "engineering_reproducibility_security_agent",
        ("engineering_approval",),
    ),
    "simulated_community_harm_agent_receipt": (
        "simulated_community_harm_interpretation_agent",
        ("patient_community_approval", "community_representation"),
    ),
}
SHA256 = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
CANDIDATE_EFFECT = (
    "dormant_synthetic_preparation_only_no_dependency_satisfaction_review_"
    "alpha_freeze_or_track_003_eligibility"
)
BOUNDED_DISPOSITION_EFFECT = (
    "disposable_synthetic_pre_alpha_preparation_only_no_dependency_review_"
    "freeze_track_003_or_release_authority"
)
TRACK009_COMPLETION_DECISION = (
    "docs/decisions/2026-08-26-track-009-bounded-completion-authorization.yml"
)
TRACK009_PROHIBITED_EFFECTS = {
    "empirical_parameter_activation",
    "controlled_data_activation",
    "independent_review",
    "publication_authority",
    "release_authority",
}
TRACK010_ADVISORY_PACKET = "docs/decisions/2026-08-26-track-010-advisory-review.yml"
TRACK010_REVIEW_COMMIT = "f35fcf25a336bf6639b86a03f8ea172ab61177e2"
TRACK010_REVIEW_TREE = "d1496bdb8f3d8dca0e2362ad97ed3368466a02c4"
TRACK010_CORRECTED_COMMIT = "a8b44a5666dc3681f9113ef9289b97d0ee8fccaa"
TRACK010_CORRECTED_TREE = "b9665879958b12e629e2149a391c59532e006129"
TRACK010_RE_REVIEW_PACKET = "docs/decisions/2026-08-27-track-010-post-dependency-re-review.yml"
TRACK010_ALPHA_FREEZE_DECISION = "docs/decisions/2026-08-29-track-010-bounded-alpha-freeze.yml"
TRACK010_ALPHA_ASSURANCE_RECEIPT = "docs/track-010-alpha-assurance-receipt-2026-08-29.yml"
TRACK010_RE_REVIEW_COMMIT = "1ed8061483dd4c28528c30c48cc56602e224ea5c"
TRACK010_RE_REVIEW_TREE = "c8a01f386e16106e06f1b690c663097bc50c3575"


def _load(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise Track010ReadinessError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise Track010ReadinessError(f"{path} must contain a mapping")
    return value


def _sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise Track010ReadinessError(f"cannot hash {path}: {exc}") from exc


def _repository_path(root: Path, value: object) -> Path:
    if not isinstance(value, str) or not value:
        raise Track010ReadinessError("candidate evidence path is missing")
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise Track010ReadinessError("candidate evidence path escapes repository") from exc
    return candidate


def _git_tree(root: Path, commit: str) -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", f"{commit}^{{tree}}"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise Track010ReadinessError("cannot resolve candidate source revision") from exc


def _status(root: Path, track: str) -> str:
    active_path = root / "conductor" / "tracks" / track / "metadata.json"
    archive_path = root / "conductor" / "archive" / track / "metadata.json"
    path = active_path if active_path.is_file() else archive_path
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Track010ReadinessError(f"cannot read metadata {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise Track010ReadinessError(f"metadata {path} has no status")
    status = value.get("status")
    if not isinstance(status, str):
        raise Track010ReadinessError(f"metadata {path} has no status")
    return status


def validate(path: Path, root: Path) -> None:
    document = _load(path)
    if (
        document.get("schema_version") != "1.0.0"
        or document.get("track") != "010-public-burden-engine"
    ):
        raise Track010ReadinessError("unexpected Track 010 readiness identity")
    if document.get("candidate_interface") != "alpha" or document.get("freeze_order_position") != 3:
        raise Track010ReadinessError("Track 010 must remain third in the serial freeze order")
    if document.get("status") != _status(root, "010-public-burden-engine"):
        raise Track010ReadinessError("readiness status must match Track 010 metadata")

    dependency = document.get("upstream_dependency", {})
    if dependency.get("track") != "009-evidence-parameter-ledger":
        raise Track010ReadinessError("Track 009 must remain the direct dependency")
    observed = _status(root, "009-evidence-parameter-ledger")
    if (
        dependency.get("required_status") != "complete"
        or dependency.get("observed_status") != observed
    ):
        raise Track010ReadinessError("Track 009 dependency state drift")
    expected = "satisfied" if observed == "complete" else "pending"
    if dependency.get("state") != expected:
        raise Track010ReadinessError("Track 009 dependency gate state mismatch")
    if observed == "complete":
        decision_path = _repository_path(root, dependency.get("completion_decision"))
        decision_hash = str(dependency.get("completion_decision_sha256", ""))
        if (
            dependency.get("completion_decision") != TRACK009_COMPLETION_DECISION
            or not SHA256.fullmatch(decision_hash)
            or _sha256(decision_path) != decision_hash
            or dependency.get("completion_scope")
            != "bounded synthetic and exactly-receipted public-aggregate contract only"
            or set(dependency.get("prohibited_effects", [])) != TRACK009_PROHIBITED_EFFECTS
        ):
            raise Track010ReadinessError("Track 009 bounded completion binding drift")
        completion = _load(decision_path)
        completion_claims = completion.get("claims", {})
        if (
            completion.get("track_id") != "009-evidence-parameter-ledger"
            or completion.get("decision_type") != "bounded_track_completion_authorization"
            or completion.get("authorization", {}).get("track_complete") is not True
            or completion_claims.get("contract_frozen") is not True
            or any(completion_claims.get(name) is not False for name in TRACK009_PROHIBITED_EFFECTS)
        ):
            raise Track010ReadinessError("Track 009 completion authority scope drift")

    candidate = document.get("synthetic_candidate_preparation", {})
    source_commit = str(candidate.get("source_commit", ""))
    source_tree = str(candidate.get("source_tree", ""))
    if (
        candidate.get("status") != "prepared_synthetic_only_not_alpha_not_frozen"
        or candidate.get("effect") != CANDIDATE_EFFECT
        or not COMMIT.fullmatch(source_commit)
        or not COMMIT.fullmatch(source_tree)
        or _git_tree(root, source_commit) != source_tree
    ):
        raise Track010ReadinessError("synthetic candidate identity or bounded effect drift")
    for path_field, hash_field in (
        ("candidate_manifest", "candidate_manifest_sha256"),
        ("compatibility_receipt", "compatibility_receipt_sha256"),
    ):
        expected_hash = str(candidate.get(hash_field, ""))
        if (
            not SHA256.fullmatch(expected_hash)
            or _sha256(_repository_path(root, candidate.get(path_field))) != expected_hash
        ):
            raise Track010ReadinessError(f"synthetic candidate evidence drift: {path_field}")
    candidate_manifest = json.loads(
        _repository_path(root, candidate.get("candidate_manifest")).read_text(encoding="utf-8")
    )
    if (
        candidate_manifest.get("candidate_status") != "prepared_synthetic_only_not_alpha_not_frozen"
        or candidate_manifest.get("source_commit") != source_commit
        or candidate_manifest.get("source_tree") != source_tree
        or any(value is not False for value in candidate_manifest.get("claims", {}).values())
    ):
        raise Track010ReadinessError("synthetic candidate claims or provenance drift")

    disposition = document.get("bounded_owner_disposition", {})
    disposition_commit = str(disposition.get("exact_candidate_commit", ""))
    disposition_tree = str(disposition.get("exact_candidate_tree", ""))
    if (
        disposition.get("status") != "authorized_disposable_synthetic_pre_alpha_only"
        or not COMMIT.fullmatch(disposition_commit)
        or not COMMIT.fullmatch(disposition_tree)
        or _git_tree(root, disposition_commit) != disposition_tree
        or disposition.get("candidate_manifest_sha256")
        != candidate.get("candidate_manifest_sha256")
        or disposition.get("selected_option") != "A"
        or disposition.get("authority") != "repository_owner_sole_accountable_human"
        or disposition.get("governance_status") != "owner_operated_not_independent_review"
        or disposition.get("effect") != BOUNDED_DISPOSITION_EFFECT
    ):
        raise Track010ReadinessError("bounded owner disposition scope or candidate drift")
    decision_path = _repository_path(root, disposition.get("decision"))
    decision_sha256 = str(disposition.get("decision_sha256", ""))
    if not SHA256.fullmatch(decision_sha256) or _sha256(decision_path) != decision_sha256:
        raise Track010ReadinessError("bounded owner disposition receipt hash drift")
    decision = _load(decision_path)
    owner_decision = decision.get("owner_decision", {})
    if (
        decision.get("simulation_status") != "simulated_role_separated_advisory_panel"
        or decision.get("candidate", {}).get("commit") != disposition_commit
        or decision.get("candidate", {}).get("tree") != disposition_tree
        or decision.get("candidate", {}).get("evidence_manifest_sha256")
        != disposition.get("candidate_manifest_sha256")
        or owner_decision.get("status") != "recorded"
        or owner_decision.get("selected_option_id") != "A"
        or owner_decision.get("decided_by") != "edithatogo"
    ):
        raise Track010ReadinessError("bounded owner disposition receipt overstates authority")

    corrected = document.get("corrected_post_dependency_candidate", {})
    if (
        corrected.get("status") != "prepared_bounded_post_dependency_not_alpha_not_frozen"
        or corrected.get("source_commit") != TRACK010_CORRECTED_COMMIT
        or corrected.get("source_tree") != TRACK010_CORRECTED_TREE
        or _git_tree(root, TRACK010_CORRECTED_COMMIT) != TRACK010_CORRECTED_TREE
        or corrected.get("review_status")
        != "role_separated_agent_review_passed_owner_freeze_recorded"
    ):
        raise Track010ReadinessError("corrected post-dependency candidate identity drift")
    for path_field, hash_field in (
        ("candidate_manifest", "candidate_manifest_sha256"),
        ("compatibility_receipt", "compatibility_receipt_sha256"),
        ("engine_receipt", "engine_receipt_sha256"),
    ):
        expected_hash = str(corrected.get(hash_field, ""))
        if (
            not SHA256.fullmatch(expected_hash)
            or _sha256(_repository_path(root, corrected.get(path_field))) != expected_hash
        ):
            raise Track010ReadinessError(f"corrected candidate evidence drift: {path_field}")

    review = document.get("review_gate", {})
    if review.get("repository_panel_status") != "advisory":
        raise Track010ReadinessError("repository panel output must remain advisory")
    if review.get("owner_status") != "owner_operated_not_independent_review":
        raise Track010ReadinessError("owner disposition cannot be independent review")
    if review.get("state") == "satisfied":
        for field, (perspective, prohibited_authority) in REVIEW_RECEIPTS.items():
            receipt = _load(_repository_path(root, review.get(field)))
            reviewed = receipt.get("reviewed_candidate", {})
            authority = receipt.get("authority", {})
            if (
                receipt.get("track") != "010-public-burden-engine"
                or receipt.get("simulation_status") != "simulated_role_separated_advisory_panel"
                or receipt.get("perspective") != perspective
                or reviewed.get("commit") != TRACK010_CORRECTED_COMMIT
                or reviewed.get("tree") != TRACK010_CORRECTED_TREE
                or reviewed.get("manifest_sha256") != corrected.get("candidate_manifest_sha256")
                or receipt.get("disposition") != "pass_bounded_alpha_freeze"
                or receipt.get("unresolved_blocking_findings") != []
                or authority.get("independent_review") is not False
                or authority.get("recommendation_is_approval") is not False
                or any(authority.get(name) is not False for name in prohibited_authority)
            ):
                raise Track010ReadinessError("agent review receipt scope or identity drift")
    if review.get("state") not in {"pending", "satisfied"}:
        raise Track010ReadinessError("review gate state must be pending or satisfied")
    advisory_path = _repository_path(root, review.get("repository_advisory_packet"))
    advisory_hash = str(review.get("repository_advisory_packet_sha256", ""))
    if (
        review.get("repository_advisory_packet") != TRACK010_ADVISORY_PACKET
        or not SHA256.fullmatch(advisory_hash)
        or _sha256(advisory_path) != advisory_hash
    ):
        raise Track010ReadinessError("repository advisory packet binding drift")
    advisory = _load(advisory_path)
    schema = json.loads(
        (root / "schemas/agent-owner-decision-packet.schema.json").read_text(encoding="utf-8")
    )
    try:
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(advisory)
    except ValidationError as exc:
        raise Track010ReadinessError("repository advisory packet schema drift") from exc
    if (
        advisory.get("candidate", {}).get("commit") != TRACK010_REVIEW_COMMIT
        or advisory.get("candidate", {}).get("tree") != TRACK010_REVIEW_TREE
        or _git_tree(root, TRACK010_REVIEW_COMMIT) != TRACK010_REVIEW_TREE
        or advisory.get("recommendation", {}).get("option_id") != "A"
        or advisory.get("owner_decision", {}).get("status") != "recorded"
        or advisory.get("owner_decision", {}).get("selected_option_id") != "A"
        or advisory.get("owner_decision", {}).get("decided_by") != "edithatogo"
        or review.get("repository_recommendation") != "revise"
        or review.get("repository_owner_decision") != "recorded_option_a_bounded_remediation_only"
        or review.get("remediation_status")
        != "implemented_and_role_separated_advisory_re_review_passed"
        or review.get("unresolved_blocking_findings") != []
    ):
        raise Track010ReadinessError("repository advisory scope or bounded decision drift")

    re_review_path = _repository_path(root, review.get("post_dependency_re_review_packet"))
    re_review_hash = str(review.get("post_dependency_re_review_packet_sha256", ""))
    if (
        review.get("post_dependency_re_review_packet") != TRACK010_RE_REVIEW_PACKET
        or not SHA256.fullmatch(re_review_hash)
        or _sha256(re_review_path) != re_review_hash
    ):
        raise Track010ReadinessError("post-dependency re-review packet binding drift")
    re_review = _load(re_review_path)
    try:
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(re_review)
    except ValidationError as exc:
        raise Track010ReadinessError("post-dependency re-review packet schema drift") from exc
    if (
        re_review.get("candidate", {}).get("commit") != TRACK010_RE_REVIEW_COMMIT
        or re_review.get("candidate", {}).get("tree") != TRACK010_RE_REVIEW_TREE
        or _git_tree(root, TRACK010_RE_REVIEW_COMMIT) != TRACK010_RE_REVIEW_TREE
        or re_review.get("recommendation", {}).get("option_id") != "A"
        or re_review.get("owner_decision", {}).get("status") != "recorded"
        or re_review.get("owner_decision", {}).get("selected_option_id") != "A"
        or re_review.get("owner_decision", {}).get("decided_by") != "edithatogo"
        or review.get("post_dependency_re_review_candidate_commit") != TRACK010_RE_REVIEW_COMMIT
        or review.get("post_dependency_re_review_candidate_tree") != TRACK010_RE_REVIEW_TREE
        or review.get("post_dependency_re_review_recommendation")
        != "accept_bounded_pre_alpha_candidate_only"
        or review.get("corrected_candidate_owner_disposition")
        != "recorded_option_a_bounded_pre_alpha_only"
    ):
        raise Track010ReadinessError("post-dependency re-review scope drift")

    claims = document.get("claims", {})
    if any(claims.get(name) is not False for name in FALSE_CLAIMS):
        raise Track010ReadinessError(
            "Track 010 external approval and activation claims must remain false"
        )
    if any(claims.get(name) is not True for name in TRUE_CLAIMS):
        raise Track010ReadinessError(
            "Track 010 bounded review, freeze and completion claims must be true"
        )
    freeze = document.get("alpha_freeze_gate", {})
    if freeze.get("state") == "satisfied":
        if freeze.get("exact_candidate_commit") != TRACK010_CORRECTED_COMMIT:
            raise Track010ReadinessError("freeze requires the exact corrected candidate commit")
        for field in (
            "engine_manifest_sha256",
            "track_009_ledger_manifest_sha256",
            "track_003_interface_manifest_sha256",
        ):
            if not SHA256.fullmatch(str(freeze.get(field, ""))):
                raise Track010ReadinessError(f"freeze requires an exact SHA-256 for {field}")
        required = (
            "compatibility_and_migration_receipt",
            "benchmark_and_reproducibility_receipt",
            "accountable_alpha_freeze_decision",
        )
        if review.get("state") != "satisfied" or not freeze.get("blocking_findings_resolved"):
            raise Track010ReadinessError("freeze requires satisfied review and resolved findings")
        if any(not freeze.get(field) for field in required):
            raise Track010ReadinessError(
                "freeze requires compatibility, assurance and decision evidence"
            )
        for field in required:
            _repository_path(root, freeze.get(field)).read_bytes()
        assurance_path = _repository_path(root, freeze.get("benchmark_and_reproducibility_receipt"))
        assurance_hash = str(freeze.get("benchmark_and_reproducibility_receipt_sha256", ""))
        if (
            freeze.get("engine_manifest_sha256") != corrected.get("candidate_manifest_sha256")
            or freeze.get("track_009_ledger_manifest_sha256")
            != _sha256(root / "manifests/ledger/track-009-v0.4-contract-freeze.json")
            or freeze.get("track_003_interface_manifest_sha256")
            != _sha256(root / "examples/demonstrators/003-ledger-profile.yml")
            or freeze.get("compatibility_and_migration_receipt")
            != corrected.get("compatibility_receipt")
            or freeze.get("benchmark_and_reproducibility_receipt")
            != TRACK010_ALPHA_ASSURANCE_RECEIPT
            or not SHA256.fullmatch(assurance_hash)
            or _sha256(assurance_path) != assurance_hash
            or freeze.get("accountable_alpha_freeze_decision") != TRACK010_ALPHA_FREEZE_DECISION
            or review.get("owner_disposition") != TRACK010_ALPHA_FREEZE_DECISION
        ):
            raise Track010ReadinessError("alpha freeze evidence binding drift")
        assurance = _load(assurance_path)
        assurance_checks = assurance.get("checks", {})
        full_gate = assurance_checks.get("full_repository_gate")
        if (
            assurance.get("schema_version") != "1.0.0"
            or assurance.get("track") != "010-public-burden-engine"
            or assurance.get("candidate_commit") != TRACK010_CORRECTED_COMMIT
            or assurance.get("candidate_tree") != TRACK010_CORRECTED_TREE
            or assurance.get("status") != "bounded_repository_assurance_passed"
            or assurance_checks.get("candidate_regeneration") != "passed_byte_for_byte"
            or assurance_checks.get("focused_identity_and_readiness_tests") != "18_passed"
            or assurance_checks.get("focused_cli_and_containment_tests") != "24_passed"
            or not isinstance(assurance_checks.get("memory_peak_bytes"), int)
            or not isinstance(assurance_checks.get("memory_limit_bytes"), int)
            or assurance_checks["memory_peak_bytes"] > assurance_checks["memory_limit_bytes"]
            or assurance_checks.get("benchmark_maximum_seconds") != 15.0
            or not isinstance(full_gate, str)
            or not re.fullmatch(r"[1-9][0-9]*_passed", full_gate)
        ):
            raise Track010ReadinessError("alpha assurance receipt scope or result drift")
        freeze_decision = _load(_repository_path(root, TRACK010_ALPHA_FREEZE_DECISION))
        decision = freeze_decision.get("decision", {})
        decision_claims = freeze_decision.get("claims", {})
        if (
            freeze_decision.get("track_id") != "010-public-burden-engine"
            or freeze_decision.get("decided_by") != "edithatogo"
            or freeze_decision.get("candidate", {}).get("commit") != TRACK010_CORRECTED_COMMIT
            or freeze_decision.get("candidate", {}).get("tree") != TRACK010_CORRECTED_TREE
            or decision.get("alpha_interface_frozen") is not True
            or decision.get("track_complete") is not True
            or decision_claims.get("agent_panel_review_complete") is not True
            or any(decision_claims.get(name) is not False for name in FREEZE_DECISION_FALSE_CLAIMS)
        ):
            raise Track010ReadinessError("accountable alpha freeze decision scope drift")
    elif freeze.get("state") != "pending":
        raise Track010ReadinessError("freeze gate state must be pending or satisfied")

    # The August record is historical and remains byte-for-byte unchanged.
    # Applying that bounded interface to the renewed dependency closure also
    # requires the current exact owner decision, source bindings and replay.
    # An old satisfied freeze is never a fallback for a changed current lock.
    try:
        from scripts.check_track010_post_dependency_candidate import (
            Track010PostDependencyError,
        )
        from scripts.check_track010_post_dependency_candidate import (
            validate as validate_current_dependency_renewal,
        )
    except ModuleNotFoundError:  # Direct execution places scripts/ on sys.path.
        from check_track010_post_dependency_candidate import (  # type: ignore[no-redef]
            Track010PostDependencyError,
        )
        from check_track010_post_dependency_candidate import (
            validate as validate_current_dependency_renewal,  # type: ignore[no-redef]
        )
    try:
        validate_current_dependency_renewal(root)
    except (OSError, Track010PostDependencyError) as exc:
        raise Track010ReadinessError(f"current bounded dependency renewal failed: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("readiness", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        validate(args.readiness.resolve(), args.root.resolve())
    except Track010ReadinessError as exc:
        print(f"Track 010 alpha readiness failed: {exc}")
        return 1
    print(
        "Track 010 bounded alpha readiness passed; the historical freeze and "
        "current dependency renewal are bound while independent review and "
        "broader activation remain false."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
