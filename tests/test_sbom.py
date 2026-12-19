from __future__ import annotations

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from scripts.build_sbom import SbomError, build_sbom, check_sbom, write_sbom

ROOT = Path(__file__).parents[1]


def test_sbom_is_deterministic_and_tracks_locked_dependencies(tmp_path: Path) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text(
        """version = 1
revision = 3
requires-python = ">=3.11"

[[package]]
name = "Example_App"
version = "1.0.0"
dependencies = [{ name = "Dependency" }]

[[package]]
name = "dependency"
version = "2.0.0"
""",
        encoding="utf-8",
    )
    first = build_sbom(lock)
    second = build_sbom(lock)
    assert first == second
    assert first["bomFormat"] == "CycloneDX"
    assert first["specVersion"] == "1.5"
    assert str(first["serialNumber"]).startswith("urn:uuid:")
    assert [component["name"] for component in first["components"]] == [
        "dependency",
        "example-app",
    ]
    app_ref = next(
        component["bom-ref"]
        for component in first["components"]
        if component["name"] == "example-app"
    )
    dependency_ref = next(
        component["bom-ref"]
        for component in first["components"]
        if component["name"] == "dependency"
    )
    relation = next(item for item in first["dependencies"] if item["ref"] == app_ref)
    assert relation["dependsOn"] == [dependency_ref]
    output = tmp_path / "sbom.json"
    write_sbom(lock, output)
    assert json.loads(output.read_text(encoding="utf-8")) == first
    assert check_sbom(lock, output) == first


def test_tracked_sbom_matches_current_lock_exactly() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    check_sbom(ROOT / "uv.lock", ROOT / "rareburden.cdx.json", version=version)


@pytest.mark.parametrize("changed", ["lock", "sbom", "missing_sbom"])
def test_sbom_check_rejects_drift_without_rewriting(tmp_path: Path, changed: str) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text('[[package]]\nname = "dependency"\nversion = "2.0.0"\n')
    output = tmp_path / "current.cdx.json"
    write_sbom(lock, output)
    if changed == "lock":
        lock.write_text(lock.read_text().replace('"2.0.0"', '"3.0.0"'))
    elif changed == "sbom":
        output.write_bytes(output.read_bytes() + b"\n")
    else:
        output.unlink()
    before = output.read_bytes() if output.exists() else None
    with pytest.raises(SbomError, match=r"current SBOM|Current SBOM"):
        check_sbom(lock, output)
    assert (output.read_bytes() if output.exists() else None) == before


def test_current_sbom_check_runs_in_a_source_archive_without_git(tmp_path: Path) -> None:
    for relative in ("scripts/build_sbom.py", "uv.lock", "pyproject.toml", "rareburden.cdx.json"):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    version = tomllib.loads((tmp_path / "pyproject.toml").read_text())["project"]["version"]
    result = subprocess.run(
        [sys.executable, "scripts/build_sbom.py", "--version", version, "--check"],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "SBOM verified" in result.stdout


@pytest.mark.parametrize(
    "content",
    [
        "not toml = [",
        "version = 1\n",
        '[[package]]\nname = "missing-version"\n',
        '[[package]]\nname = "a"\nversion = "1"\ndependencies = "bad"\n',
    ],
)
def test_sbom_rejects_invalid_lock_documents(tmp_path: Path, content: str) -> None:
    lock = tmp_path / "uv.lock"
    lock.write_text(content, encoding="utf-8")
    with pytest.raises(SbomError):
        build_sbom(lock)
