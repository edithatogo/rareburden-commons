from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from scripts.check_dependency_maintenance_qualification import (
    APPROVAL,
    CURRENT_PROOF,
    INPUT_RENEWAL,
    SOURCE_PROOF,
    SOURCE_TREE,
    ApprovalError,
    approved_source_tree,
    required_paths,
    validate,
)

ROOT = Path(__file__).parents[1]


def _case_root(tmp_path: Path) -> Path:
    for relative in required_paths():
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    return tmp_path


def test_exact_renewal_is_bounded_and_preserves_history() -> None:
    decision = validate(ROOT)
    assert decision["authority"]["bounded_synthetic_technical_acceptance"] is True
    assert decision["authority"]["bounded_alpha_interface_renewal"] is True
    assert decision["authority"]["production_release_authority"] is False
    assert decision["authority"]["track016_owner_acceptance_renewed"] is False
    assert len(decision["historical_records"]) == 8


@pytest.mark.parametrize(
    "relative",
    [
        "uv.lock",
        "requirements-dev.txt",
        "src/rareburden/acquisition/core.py",
        "src/rareburden/node_orchestration.py",
        "src/rareburden/roadmap.py",
        "src/rareburden/burden_assurance.py",
        "schemas/analysis-result.schema.json",
    ],
)
def test_current_input_drift_cannot_use_historical_acceptance(
    tmp_path: Path, relative: str
) -> None:
    root = _case_root(tmp_path)
    path = root / relative
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ApprovalError, match="approved current input hash drift"):
        validate(root)


def test_changed_input_and_recomputed_local_binding_do_not_renew_approval(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    lock = root / "uv.lock"
    lock.write_bytes(lock.read_bytes() + b"\n")
    decision = json.loads((root / APPROVAL).read_text(encoding="utf-8"))
    binding = next(row for row in decision["current_inputs"] if row["path"] == "uv.lock")
    binding["sha256"] = hashlib.sha256(lock.read_bytes()).hexdigest()
    binding["bytes"] = lock.stat().st_size
    (root / APPROVAL).write_text(json.dumps(decision), encoding="utf-8")
    with pytest.raises(ApprovalError, match="owner decision hash drift"):
        validate(root)


@pytest.mark.parametrize(
    ("field", "value"),
    [("status", "revoked"), ("selected_option_id", "defer"), ("decided_by", "agent")],
)
def test_revoked_or_replaced_owner_decision_is_rejected(
    tmp_path: Path, field: str, value: str
) -> None:
    root = _case_root(tmp_path)
    decision = json.loads((root / APPROVAL).read_text(encoding="utf-8"))
    decision["owner_decision"][field] = value
    (root / APPROVAL).write_text(json.dumps(decision), encoding="utf-8")
    with pytest.raises(ApprovalError, match="owner decision hash drift"):
        validate(root)


def test_historical_receipt_cannot_be_rewritten(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    path = root / "manifests/burden/track-010-bounded-synthetic-receipt-2026-08-27.json"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ApprovalError, match="preserved historical record hash drift"):
        validate(root)


def test_new_numerical_receipt_cannot_be_replaced(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    path = root / "manifests/burden/track-010-bounded-synthetic-receipt-2026-12-19.json"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ApprovalError, match="approved proposal artifact hash drift"):
        validate(root)


@pytest.mark.parametrize(
    "relative", ["src/rareburden/new_unqualified_module.py", "schemas/new-unqualified.json"]
)
def test_new_implementation_or_schema_requires_requalification(
    tmp_path: Path, relative: str
) -> None:
    root = _case_root(tmp_path)
    (root / relative).write_text("{}\n", encoding="utf-8")
    with pytest.raises(ApprovalError, match="approved current file inventory drift"):
        validate(root)


def test_approved_source_proof_works_without_git_or_network(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proof = tmp_path / SOURCE_PROOF
    proof.parent.mkdir(parents=True)
    proof.write_bytes((ROOT / SOURCE_PROOF).read_bytes())

    def refuse_process(*args: object, **kwargs: object) -> None:
        raise AssertionError("the retained source proof must not invoke Git or a network client")

    monkeypatch.setattr(subprocess, "run", refuse_process)
    assert approved_source_tree(tmp_path) == SOURCE_TREE


def test_changed_source_commit_proof_is_rejected(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    proof = root / SOURCE_PROOF
    proof.write_bytes(proof.read_bytes() + b"\n")
    with pytest.raises(ApprovalError, match="source commit proof hash drift"):
        validate(root)


def test_missing_source_commit_proof_is_rejected(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    (root / SOURCE_PROOF).unlink()
    with pytest.raises(ApprovalError, match="source commit proof is missing"):
        validate(root)


@pytest.mark.parametrize("relative", [INPUT_RENEWAL, CURRENT_PROOF])
@pytest.mark.parametrize("remove", [True, False])
def test_renewed_inputs_require_exact_decision_and_source(
    tmp_path: Path, relative: Path, remove: bool
) -> None:
    root = _case_root(tmp_path)
    path = root / relative
    if remove:
        path.unlink()
    else:
        path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(ApprovalError, match=r"missing|hash drift"):
        validate(root)


def test_rebinding_changed_input_in_renewal_requires_new_decision(tmp_path: Path) -> None:
    root = _case_root(tmp_path)
    path = root / INPUT_RENEWAL
    renewal = json.loads(path.read_bytes())
    row = next(item for item in renewal["inputs"] if item["path"] == "uv.lock")
    lock = root / row["path"]
    lock.write_bytes(lock.read_bytes() + b"\n")
    row.update(sha256=hashlib.sha256(lock.read_bytes()).hexdigest(), bytes=lock.stat().st_size)
    path.write_text(json.dumps(renewal, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(ApprovalError, match="owner decision hash drift"):
        validate(root)
