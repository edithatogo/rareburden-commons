"""Resolve immutable August artifacts only for their original evidence records.

The current root SBOM is checked separately against the live lockfile. This
content-addressed Git blob preserves historical evidence in source archives;
it is never a replacement for the current dependency inventory.
The August v1 index similarly retains its original contract; current readiness
separately authenticates the corrected sole-owner acceptance contract.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

SBOM_PATH = "rareburden.cdx.json"
SBOM_SHA256 = "740b953c898794d043e9c4e533424de162b70bb908b6ab2248d314ade1c79be3"
SBOM_SIZE = 18130
SBOM_COMMIT = "3e746bc3c39552f5536324248ca72487a4a5ed2e"
SBOM_GIT_BLOB = "4e4f8d1414b5a7e97990e41ff4035bcb3737eb65"
SBOM_PROOF = Path("docs/history/2026-08-03-validation-sbom.git-blob")
SBOM_PROOF_SHA256 = "c9e49efd9563ae2a07f6b8caf3f3fa602ec64d917cc2716ed62a21d5fa5eb033"
REPORT_COMMIT = "660df4bd58a52908d8004e78d116ca113e1eefb6"
OPERATIONS_COMMIT = "abcf10813d9ad1dd88d8fac402622f65077558d4"
OPERATIONS_TREE = "ccc08ef01f5eb0fc973fac3541a0a5f4976f4944"
OPERATIONS_RECORD = Path("manifests/operations/track-016-bounded-operations-2026-08-16.json")
RECORD_SHA256 = {
    "docs/validation-report-artifacts-2026-08-03.yml": (
        "228d09b3e1aa3305830ddd96d3b513e85420ca0e5aa689bdbc1added34f1e2f9"
    ),
    "docs/release-manifest-candidate-2026-08-03.yml": (
        "6cbe420d8d570ab35fa68ccdddc11ec196a27aafd33e657a84909b4e4c2a3a27"
    ),
    "docs/release-candidate-evidence-reconciliation-2026-08-04.yml": (
        "8da971dca2173bb6fa17245a2d6c490d103abdc6c0df7e7fba17c653e44a7cb0"
    ),
    OPERATIONS_RECORD.as_posix(): (
        "e36ed4a3d91a8f4fbcbf1dc592f0e5e7e929a6dd5b85c9e0fed3170258823dde"
    ),
}
V1_INDEX_RECORD = Path("manifests/release/v1-evidence-index-2026-08-16.json")
V1_INDEX_SHA256 = "4a619919b930d60be1d65e7dcf3c26841b00dd8744b03dd950c7478c93c0f314"
V1_CONTRACT_PATH = "docs/v1-acceptance-criteria.md"
V1_CONTRACT_SHA256 = "f485eaf6483e3106fbf6c9b822c71994a2a16ba66d9f67697b10acd24e9fde0a"
V1_CONTRACT_SIZE = 13084
V1_CONTRACT_COMMIT = "3ded8be0a34f2ea88174b4140e4fb0b98a550132"
V1_CONTRACT_GIT_BLOB = "5721381e40b9b52a07546ec05d17f03026fabf6e"
V1_CONTRACT_PROOF = Path("docs/history/2026-08-16-v1-acceptance-contract.git-blob")
V1_CONTRACT_PROOF_SHA256 = "6d2064f1e551c69ec4abd1039403ca75e6ba04788c56aed50217c79fdb158cba"


class HistoricalArtifactError(ValueError):
    """Historical evidence identity is absent or differs from the original."""


def validate_historical_record(root: Path, record_path: Path) -> None:
    """Require one of the four original records, including its exact bytes."""
    expected = RECORD_SHA256.get(record_path.as_posix())
    if expected is None:
        raise HistoricalArtifactError("record is not an original historical SBOM record")
    try:
        raw = (root / record_path).read_bytes()
    except OSError as exc:
        raise HistoricalArtifactError(
            f"historical evidence record is missing: {record_path}"
        ) from exc
    if hashlib.sha256(raw).hexdigest() != expected:
        raise HistoricalArtifactError(f"historical evidence record identity drift: {record_path}")


def read_historical_sbom(
    root: Path, *, record_path: Path, logical_path: str, expected_sha256: str
) -> bytes:
    """Read only the old SBOM bound by an unchanged original dated record.

    The portable canonical Git object is mandatory, even in a warm clone.
    When the historical Git commit is available, its bytes must also agree.
    Missing Git history or a Git executable does not establish Git verification;
    the independently authenticated portable object supplies archive evidence.
    """
    if logical_path != SBOM_PATH or expected_sha256 != SBOM_SHA256:
        raise HistoricalArtifactError("historical SBOM path/digest binding drift")
    validate_historical_record(root, record_path)
    try:
        proof = (root / SBOM_PROOF).read_bytes()
    except OSError as exc:
        raise HistoricalArtifactError("historical SBOM Git-blob proof is missing") from exc
    header = f"blob {SBOM_SIZE}\0".encode("ascii")
    if (
        not proof.startswith(header)
        or len(proof) != len(header) + SBOM_SIZE
        or hashlib.sha1(proof).hexdigest() != SBOM_GIT_BLOB
        or hashlib.sha256(proof).hexdigest() != SBOM_PROOF_SHA256
    ):
        raise HistoricalArtifactError("historical SBOM Git-blob proof identity drift")
    payload = proof[len(header) :]
    if hashlib.sha256(payload).hexdigest() != SBOM_SHA256:
        raise HistoricalArtifactError("historical SBOM payload hash drift")
    if (root / ".git").exists():
        try:
            historical = subprocess.run(
                ["git", "show", f"{SBOM_COMMIT}:{SBOM_PATH}"],
                cwd=root,
                check=True,
                capture_output=True,
            ).stdout
        except (OSError, subprocess.CalledProcessError):
            # Source archives and shallow clones can use the exact portable
            # object. No current-file or caller-selected-hash fallback exists.
            historical = None
        if historical is not None and historical != payload:
            raise HistoricalArtifactError("historical Git SBOM differs from its fixed proof")
    return payload


def _read_v1_file(root: Path, relative: Path, label: str) -> bytes:
    try:
        path = (root / relative).resolve(strict=True)
        path.relative_to(root.resolve())
        return path.read_bytes()
    except (OSError, RuntimeError, ValueError) as exc:
        raise HistoricalArtifactError(f"historical v1 {label} is missing or not contained") from exc


def read_historical_v1_index(root: Path) -> bytes:
    """Authenticate the only index allowed to resolve the original contract."""
    raw = _read_v1_file(root, V1_INDEX_RECORD, "index")
    if hashlib.sha256(raw).hexdigest() != V1_INDEX_SHA256:
        raise HistoricalArtifactError("historical v1 index identity drift")
    return raw


def read_historical_v1_contract(root: Path, *, logical_path: str, expected_sha256: str) -> bytes:
    """Return the original index's contract without substituting current policy.

    The portable canonical Git object is mandatory. A warm clone additionally
    checks its source commit; a source archive needs no Git object or executable.
    The caller must authenticate the supplied index against the original record
    before using this payload to satisfy any evidence binding.
    """
    if logical_path != V1_CONTRACT_PATH or expected_sha256 != V1_CONTRACT_SHA256:
        raise HistoricalArtifactError("historical v1 contract path/digest binding drift")
    read_historical_v1_index(root)
    proof = _read_v1_file(root, V1_CONTRACT_PROOF, "contract Git-blob proof")
    header = f"blob {V1_CONTRACT_SIZE}\0".encode("ascii")
    if (
        not proof.startswith(header)
        or len(proof) != len(header) + V1_CONTRACT_SIZE
        or hashlib.sha1(proof).hexdigest() != V1_CONTRACT_GIT_BLOB
        or hashlib.sha256(proof).hexdigest() != V1_CONTRACT_PROOF_SHA256
    ):
        raise HistoricalArtifactError("historical v1 contract Git-blob proof identity drift")
    payload = proof[len(header) :]
    if hashlib.sha256(payload).hexdigest() != V1_CONTRACT_SHA256:
        raise HistoricalArtifactError("historical v1 contract payload hash drift")
    if (root / ".git").exists():
        try:
            historical = subprocess.run(
                ["git", "show", f"{V1_CONTRACT_COMMIT}:{V1_CONTRACT_PATH}"],
                cwd=root,
                check=True,
                capture_output=True,
            ).stdout
        except (OSError, subprocess.CalledProcessError):
            historical = None
        if historical is not None and historical != payload:
            raise HistoricalArtifactError("historical Git v1 contract differs from its fixed proof")
    return payload
