from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

from scripts import historical_validation_artifacts as history

ROOT = Path(__file__).parents[1]
RECORD = Path("docs/validation-report-artifacts-2026-08-03.yml")


def _root(tmp_path: Path) -> Path:
    for relative in (RECORD, history.SBOM_PROOF):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    return tmp_path


def _read(root: Path) -> bytes:
    return history.read_historical_sbom(
        root,
        record_path=RECORD,
        logical_path=history.SBOM_PATH,
        expected_sha256=history.SBOM_SHA256,
    )


def test_historical_blob_is_exact_in_an_archive_without_git(tmp_path: Path) -> None:
    root = _root(tmp_path)
    (root / history.SBOM_PATH).write_bytes(b"unrelated current inventory\n")
    payload = _read(root)
    assert len(payload) == history.SBOM_SIZE
    assert hashlib.sha256(payload).hexdigest() == history.SBOM_SHA256
    canonical = f"blob {len(payload)}\0".encode("ascii") + payload
    assert hashlib.sha1(canonical).hexdigest() == history.SBOM_GIT_BLOB


@pytest.mark.parametrize("missing", ["git_executable", "git_object"])
def test_authenticated_proof_remains_available_without_git_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    root = _root(tmp_path)
    (root / ".git").mkdir()

    def unavailable(*args, **kwargs):
        if missing == "git_executable":
            raise FileNotFoundError("git unavailable")
        raise subprocess.CalledProcessError(128, args[0])

    monkeypatch.setattr(history.subprocess, "run", unavailable)
    assert hashlib.sha256(_read(root)).hexdigest() == history.SBOM_SHA256


@pytest.mark.parametrize("mutation", ["missing", "tampered", "line_endings"])
def test_git_availability_cannot_hide_missing_or_corrupt_archive_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    root = _root(tmp_path)
    historical = _read(root)
    (root / ".git").mkdir()
    monkeypatch.setattr(
        history.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(args, 0, stdout=historical),
    )
    proof = root / history.SBOM_PROOF
    if mutation == "missing":
        proof.unlink()
    elif mutation == "line_endings":
        proof.write_bytes(proof.read_bytes().replace(b"\n", b"\r\n"))
    else:
        proof.write_bytes(proof.read_bytes()[:-1] + b" ")
    with pytest.raises(history.HistoricalArtifactError, match="Git-blob proof"):
        _read(root)


def test_available_git_object_must_match_portable_proof(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _root(tmp_path)
    (root / ".git").mkdir()
    monkeypatch.setattr(
        history.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(args, 0, stdout=b"different"),
    )
    with pytest.raises(history.HistoricalArtifactError, match="differs from its fixed proof"):
        _read(root)


def test_historical_record_bytes_must_remain_original(tmp_path: Path) -> None:
    root = _root(tmp_path)
    (root / RECORD).write_bytes((root / RECORD).read_bytes() + b"\n")
    with pytest.raises(history.HistoricalArtifactError, match="record identity drift"):
        _read(root)


@pytest.mark.parametrize("mutation", ["new_record", "different_path", "different_digest"])
def test_arbitrary_record_or_artifact_cannot_select_old_evidence(
    tmp_path: Path, mutation: str
) -> None:
    root = _root(tmp_path)
    record = RECORD
    logical_path = history.SBOM_PATH
    digest = history.SBOM_SHA256
    if mutation == "new_record":
        record = Path("docs/new-current-record.yml")
        (root / record).write_bytes((root / RECORD).read_bytes())
    elif mutation == "different_path":
        logical_path = "new-current.cdx.json"
    else:
        digest = "f" * 64
    with pytest.raises(history.HistoricalArtifactError):
        history.read_historical_sbom(
            root, record_path=record, logical_path=logical_path, expected_sha256=digest
        )
