from __future__ import annotations

import hashlib
import tomllib
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from scripts.build_sbom import SbomError, check_sbom
from scripts.historical_validation_artifacts import (
    OPERATIONS_RECORD,
    RECORD_SHA256,
    SBOM_PATH,
    SBOM_PROOF,
    SBOM_SHA256,
    read_historical_sbom,
)
from scripts.sync_validation_artifacts import (
    REPORTS,
    ValidationArtifactError,
    check,
    sync,
)

ROOT = Path(__file__).parents[1]


def _original_snapshot_root(tmp_path: Path) -> Path:
    paths = {
        *(Path(name) for name in REPORTS),
        *(Path(name) for name in RECORD_SHA256 if name != OPERATIONS_RECORD.as_posix()),
        SBOM_PROOF,
        Path("uv.lock"),
        Path("pyproject.toml"),
    }
    for relative in paths:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    return tmp_path


def _fixture(tmp_path: Path) -> Path:
    root = tmp_path
    (root / "docs").mkdir()
    for name in REPORTS:
        (root / name).write_text(f"report:{name}\n", encoding="utf-8")
    artifacts = [{"path": name, "sha256": "0" * 64, "size_bytes": 0} for name in REPORTS]
    manifest = {
        "repository": {"commit": None, "tree_state": "dirty", "tag": "candidate"},
        "artefacts": deepcopy(artifacts),
        "summary": {"artefact_count": 0, "artefact_bytes": 0, "material_count": 0},
    }
    report = {"source_commit": "pending", "artifacts": deepcopy(artifacts)}
    reconciliation = {"artifacts": deepcopy(artifacts)}
    for name, document in (
        ("release-manifest-candidate-2026-08-03.yml", manifest),
        ("validation-report-artifacts-2026-08-03.yml", report),
        ("release-candidate-evidence-reconciliation-2026-08-04.yml", reconciliation),
    ):
        (root / "docs" / name).write_text(yaml.safe_dump(document), encoding="utf-8")
    return root


def test_sync_binds_all_reports_and_exact_commit(tmp_path: Path) -> None:
    root = _fixture(tmp_path)
    commit = "a" * 40
    sync(root, commit=commit)
    check(root)
    manifest = yaml.safe_load((root / "docs/release-manifest-candidate-2026-08-03.yml").read_text())
    assert manifest["repository"] == {
        "commit": commit,
        "tree_state": "clean",
        "tag": "candidate",
    }
    assert manifest["summary"]["artefact_count"] == 4
    assert manifest["summary"]["artefact_bytes"] > 0


def test_check_fails_closed_when_a_tracked_report_changes(tmp_path: Path) -> None:
    root = _fixture(tmp_path)
    sync(root, commit="b" * 40)
    (root / "junit.xml").write_text("changed\n", encoding="utf-8")
    with pytest.raises(ValidationArtifactError, match=r"drift detected: junit\.xml"):
        check(root)


def test_original_records_resolve_history_in_a_source_archive(tmp_path: Path) -> None:
    root = _original_snapshot_root(tmp_path)
    check(root)
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    check_sbom(root / "uv.lock", root / SBOM_PATH, version=version)


def test_valid_history_cannot_satisfy_current_sbom_freshness(tmp_path: Path) -> None:
    root = _original_snapshot_root(tmp_path)
    historical = read_historical_sbom(
        root,
        record_path=Path("docs/validation-report-artifacts-2026-08-03.yml"),
        logical_path=SBOM_PATH,
        expected_sha256=SBOM_SHA256,
    )
    (root / SBOM_PATH).write_bytes(historical)
    check(root)  # Original dated records still bind their original bytes.
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    with pytest.raises(SbomError, match="not the exact projection"):
        check_sbom(root / "uv.lock", root / SBOM_PATH, version=version)


def test_original_records_cannot_rebind_historical_sbom_to_current_bytes(tmp_path: Path) -> None:
    root = _original_snapshot_root(tmp_path)
    digest = hashlib.sha256((root / SBOM_PATH).read_bytes()).hexdigest()
    assert digest != SBOM_SHA256
    for name in RECORD_SHA256:
        if name == OPERATIONS_RECORD.as_posix():
            continue
        path = root / name
        document = yaml.safe_load(path.read_text())
        key = "artefacts" if "artefacts" in document else "artifacts"
        item = next(item for item in document[key] if item["path"] == SBOM_PATH)
        item["sha256"] = digest
        item["size_bytes"] = (root / SBOM_PATH).stat().st_size
        path.write_text(yaml.safe_dump(document, sort_keys=False))
    with pytest.raises(ValidationArtifactError, match="historical evidence record identity drift"):
        check(root)
