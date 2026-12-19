import copy
import hashlib
import json
from pathlib import Path

import pytest

from scripts.check_track016_bounded_operations import (
    OperationsEvidenceError,
    validate_bounded_operations,
    validate_exercise_receipt,
)
from scripts.historical_validation_artifacts import SBOM_PATH, SBOM_PROOF, SBOM_SHA256

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifests/operations/track-016-bounded-operations-2026-08-16.json"
PLAN = (
    ROOT / "docs/history/track016-plan-20260905.md"
    if (ROOT / "docs/history/track016-plan-20260905.md").is_file()
    else (ROOT / "conductor/tracks/016-security-reliability-operations/plan.md")
)


def _payload() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_track016_plan_preserves_open_review_and_authority_gates() -> None:
    plan = PLAN.read_text(encoding="utf-8")
    assert plan.count("- [ ]") == 4
    assert "- [~]" not in plan
    assert "Complete qualifying agent-panel security/operator challenge" in plan
    assert "Obtain qualifying owner-operated reproduction and agent-panel security" in plan
    assert "Exercise qualifying production operations after Tracks 004 and 014" in plan
    assert "Record the owner's exact-candidate release decision" in plan
    assert "Supersede the proposed private backup-owner role" in plan
    assert "owner-operated governance, not release authority" in plan


def test_bounded_operations_manifest_preserves_owner_and_independence_boundaries() -> None:
    result = validate_bounded_operations(_payload(), ROOT)
    assert result["status"] == "bounded_operations_evidence_valid"
    assert result["independent_evidence"] is False
    assert result["pending_gate_count"] == 5
    assert isinstance(result["candidate_git_object_verified"], bool)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("production_authorized", True),
        ("stable_release_authorized", True),
        ("independent_operator_evidence", True),
        ("independent_security_evidence", True),
        ("backup_handoff_complete", True),
        ("controlled_data_authorized", True),
    ],
)
def test_bounded_operations_rejects_authority_upgrades(field: str, value: bool) -> None:
    payload = _payload()
    payload["claims"][field] = value
    with pytest.raises(OperationsEvidenceError, match="claims must remain false"):
        validate_bounded_operations(payload, ROOT)


def test_bounded_operations_rejects_hash_path_and_candidate_drift() -> None:
    payload = _payload()
    payload["evidence"][0]["sha256"] = "0" * 64
    with pytest.raises(OperationsEvidenceError, match="hash mismatch"):
        validate_bounded_operations(payload, ROOT)

    payload = _payload()
    payload["evidence"][0]["path"] = "../private-receipt"
    with pytest.raises(OperationsEvidenceError, match="unsafe evidence path"):
        validate_bounded_operations(payload, ROOT)

    payload = _payload()
    payload["candidate"]["tree"] = "0" * 40
    with pytest.raises(
        OperationsEvidenceError, match=r"commit/tree binding mismatch|receipt identity"
    ):
        validate_bounded_operations(payload, ROOT)


def test_bounded_operations_cannot_rebind_old_receipt_to_current_sbom() -> None:
    payload = _payload()
    current_digest = hashlib.sha256((ROOT / SBOM_PATH).read_bytes()).hexdigest()
    assert current_digest != SBOM_SHA256
    sbom = next(item for item in payload["evidence"] if item["kind"] == "cyclonedx_sbom")
    sbom["sha256"] = current_digest
    with pytest.raises(OperationsEvidenceError, match="historical SBOM evidence binding"):
        validate_bounded_operations(payload, ROOT)


def test_bounded_operations_uses_exact_historical_proof_without_git(tmp_path: Path) -> None:
    payload = _payload()
    paths = {Path(item["path"]) for item in payload["evidence"]}
    paths.update(
        {
            MANIFEST.relative_to(ROOT),
            SBOM_PROOF,
            Path(payload["candidate"]["track_014_manifest"]),
            Path(payload["candidate"]["track_015_manifest"]),
            Path("docs/track-016-owner-operated-exercise-receipt-2026-08-16.json"),
        }
    )
    for relative in paths:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    result = validate_bounded_operations(payload, tmp_path)
    assert result["candidate_git_object_verified"] is False
    assert result["independent_evidence"] is False
    assert result["pending_gate_count"] == 5


def test_bounded_operations_rejects_duplicate_evidence_or_missing_gate() -> None:
    payload = _payload()
    payload["evidence"].append(copy.deepcopy(payload["evidence"][0]))
    with pytest.raises(OperationsEvidenceError, match="duplicate evidence path"):
        validate_bounded_operations(payload, ROOT)


def test_bounded_operations_rejects_missing_evidence_kind_or_bad_exercise_result() -> None:
    payload = _payload()
    payload["evidence"] = payload["evidence"][:-1]
    with pytest.raises(OperationsEvidenceError, match="evidence set is incomplete"):
        validate_bounded_operations(payload, ROOT)

    receipt_path = ROOT / "docs/track-016-owner-operated-exercise-receipt-2026-08-16.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    receipt["results"][0]["outcome"] = "fail"
    with pytest.raises(OperationsEvidenceError, match="results are incomplete"):
        validate_exercise_receipt(
            receipt,
            "abcf10813d9ad1dd88d8fac402622f65077558d4",
            "ccc08ef01f5eb0fc973fac3541a0a5f4976f4944",
        )

    payload = _payload()
    payload["pending_gates"] = payload["pending_gates"][:-1]
    with pytest.raises(OperationsEvidenceError, match="must remain pending"):
        validate_bounded_operations(payload, ROOT)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("independent_operator", True),
        ("independent_security", True),
        ("service_level_commitment", True),
        ("backup_state", "complete"),
    ],
)
def test_bounded_operations_rejects_operator_model_overstatement(field: str, value: object) -> None:
    payload = _payload()
    payload["operator_model"][field] = value
    with pytest.raises(OperationsEvidenceError, match=r"operator model|backup limitation"):
        validate_bounded_operations(payload, ROOT)
