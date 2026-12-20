from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import historical_validation_artifacts as history
from scripts.check_v1_evidence_index import V1EvidenceIndexError, validate_v1_index

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "manifests/release/v1-evidence-index-2026-08-16.json"


def _payload() -> dict:
    return json.loads(INDEX.read_text(encoding="utf-8"))


def _fixture_root(tmp_path: Path) -> Path:
    root = tmp_path / "source-archive"
    paths = {
        history.V1_INDEX_RECORD,
        history.V1_CONTRACT_PROOF,
        *(Path(binding["artifact"]) for binding in _payload()["evidence_bindings"]),
    }
    for relative in paths:
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    return root


def test_all_v1_criteria_are_indexed_without_release_acceptance() -> None:
    assert validate_v1_index(_payload(), ROOT) == {
        "scope": "historical_criterion_index",
        "current_acceptance_contract_validated": False,
        "criterion_count": 67,
        "group_count": 12,
        "index_complete": True,
        "release_acceptance_complete": False,
        "pending_release_action_count": 2,
    }


def test_missing_criterion_fails_closed() -> None:
    payload = _payload()
    payload["criterion_groups"][0]["criteria"].pop()
    with pytest.raises(V1EvidenceIndexError, match="coverage mismatch"):
        validate_v1_index(payload, ROOT)


def test_duplicate_criterion_fails_closed() -> None:
    payload = _payload()
    payload["criterion_groups"][0]["criteria"].append("V1-PROD-01")
    with pytest.raises(V1EvidenceIndexError, match="must not be duplicated"):
        validate_v1_index(payload, ROOT)


def test_evidence_hash_drift_fails_closed() -> None:
    payload = _payload()
    payload["evidence_bindings"][0]["sha256"] = "0" * 64
    with pytest.raises(V1EvidenceIndexError, match="original complete record"):
        validate_v1_index(payload, ROOT)


def test_unbound_group_evidence_fails_closed() -> None:
    payload = _payload()
    payload["criterion_groups"][0]["evidence"] = ["docs/unbound.md"]
    with pytest.raises(V1EvidenceIndexError, match="must be hash-bound"):
        validate_v1_index(payload, ROOT)


@pytest.mark.parametrize("field", ["release_acceptance_complete", "all_v1_criteria_satisfied"])
def test_index_cannot_be_promoted_to_release_acceptance(field: str) -> None:
    payload = _payload()
    if field in payload:
        payload[field] = True
    else:
        payload["claims"][field] = True
    with pytest.raises(V1EvidenceIndexError, match="must remain"):
        validate_v1_index(payload, ROOT)


def test_original_index_and_proof_retain_exact_historical_identities() -> None:
    assert hashlib.sha256(INDEX.read_bytes()).hexdigest() == history.V1_INDEX_SHA256
    proof = (ROOT / history.V1_CONTRACT_PROOF).read_bytes()
    assert hashlib.sha256(proof).hexdigest() == history.V1_CONTRACT_PROOF_SHA256
    assert hashlib.sha1(proof).hexdigest() == history.V1_CONTRACT_GIT_BLOB
    payload = history.read_historical_v1_contract(
        ROOT, logical_path=history.V1_CONTRACT_PATH, expected_sha256=history.V1_CONTRACT_SHA256
    )
    assert len(payload) == history.V1_CONTRACT_SIZE
    assert hashlib.sha256(payload).hexdigest() == history.V1_CONTRACT_SHA256
    assert b"Primary and privacy-preserving backup operational roles" in payload
    assert payload != (ROOT / history.V1_CONTRACT_PATH).read_bytes()


def test_historical_index_is_portable_without_git_or_current_contract_acceptance(
    tmp_path: Path,
) -> None:
    root = _fixture_root(tmp_path)
    # Current readiness has a separate exact binding to current policy. The
    # historical index must neither certify it nor silently resolve through it.
    (root / history.V1_CONTRACT_PATH).write_text("different current policy\n", encoding="utf-8")
    result = validate_v1_index(_payload(), root)
    assert result["scope"] == "historical_criterion_index"
    assert result["current_acceptance_contract_validated"] is False
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    completed = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts/check_v1_evidence_index.py"),
            str(root / history.V1_INDEX_RECORD),
            "--root",
            str(root),
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        check=False,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert json.loads(completed.stdout) == result
    assert not (root / ".git").exists()


@pytest.mark.parametrize("mutation", ["candidate", "binding", "gap", "extra_field"])
def test_partially_modified_index_cannot_acquire_historical_substitution(mutation: str) -> None:
    payload = _payload()
    if mutation == "candidate":
        payload["candidate_commit"] = "a" * 40
    elif mutation == "binding":
        payload["evidence_bindings"][0]["sha256"] = hashlib.sha256(
            (ROOT / history.V1_CONTRACT_PATH).read_bytes()
        ).hexdigest()
    elif mutation == "gap":
        payload["criterion_groups"][-1]["gap"] = "new current review"
    else:
        payload["current_owner_acceptance"] = False
    with pytest.raises(V1EvidenceIndexError, match="original complete record"):
        validate_v1_index(payload, ROOT)


@pytest.mark.parametrize("mutation", ["missing", "whitespace", "candidate"])
def test_original_dated_index_must_be_present_and_byte_identical(
    tmp_path: Path, mutation: str
) -> None:
    root = _fixture_root(tmp_path)
    path = root / history.V1_INDEX_RECORD
    if mutation == "missing":
        path.unlink()
    elif mutation == "whitespace":
        path.write_bytes(path.read_bytes() + b"\n")
    else:
        payload = _payload()
        payload["candidate_commit"] = "a" * 40
        path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(V1EvidenceIndexError, match="historical v1 index"):
        validate_v1_index(_payload(), root)


@pytest.mark.parametrize("mutation", ["missing", "corrupt", "crlf", "current_policy"])
def test_historical_contract_proof_is_mandatory_and_immutable(
    tmp_path: Path, mutation: str
) -> None:
    root = _fixture_root(tmp_path)
    # The portable proof remains mandatory even if a Git directory is present.
    (root / ".git").mkdir()
    path = root / history.V1_CONTRACT_PROOF
    if mutation == "missing":
        path.unlink()
    elif mutation == "corrupt":
        raw = path.read_bytes()
        path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    elif mutation == "crlf":
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    else:
        payload = (root / history.V1_CONTRACT_PATH).read_bytes()
        path.write_bytes(f"blob {len(payload)}\0".encode("ascii") + payload)
    with pytest.raises(V1EvidenceIndexError, match="contract Git-blob proof"):
        validate_v1_index(_payload(), root)


@pytest.mark.parametrize("field", ["logical_path", "expected_sha256"])
def test_historical_contract_proof_cannot_be_rebound(field: str) -> None:
    arguments = {
        "logical_path": history.V1_CONTRACT_PATH,
        "expected_sha256": history.V1_CONTRACT_SHA256,
    }
    arguments[field] = "docs/other.md" if field == "logical_path" else "0" * 64
    with pytest.raises(history.HistoricalArtifactError, match="path/digest binding drift"):
        history.read_historical_v1_contract(ROOT, **arguments)


def test_available_git_contract_must_agree_with_portable_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _fixture_root(tmp_path)
    (root / ".git").mkdir()
    monkeypatch.setattr(
        history.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=b"changed")
    )
    with pytest.raises(V1EvidenceIndexError, match="Git v1 contract differs"):
        validate_v1_index(_payload(), root)


def test_other_historical_index_artifact_drift_still_fails(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    path = root / "docs/requirements-traceability.md"
    path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(V1EvidenceIndexError, match="evidence hash mismatch"):
        validate_v1_index(_payload(), root)
