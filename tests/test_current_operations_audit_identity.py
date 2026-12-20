from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.audit_source_identity import inspect_source
from scripts.check_track016_operations_audit import audit as audit_operations
from scripts.check_track017_release_audit import audit as audit_release

ROOT = Path(__file__).parents[1]


def _git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()


def test_audit_observes_real_checkout_and_reports_uncommitted_changes(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "Audit fixture")
    _git(tmp_path, "config", "user.email", "audit@example.invalid")
    record = tmp_path / "record.txt"
    record.write_text("recorded\n", encoding="utf-8")
    _git(tmp_path, "add", "record.txt")
    _git(tmp_path, "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
    observed = inspect_source(tmp_path)
    assert observed == {
        "kind": "git_checkout",
        "commit": _git(tmp_path, "rev-parse", "HEAD"),
        "tree": _git(tmp_path, "rev-parse", "HEAD^{tree}"),
        "clean": True,
    }
    record.write_text("changed\n", encoding="utf-8")
    changed = inspect_source(tmp_path)
    assert changed["commit"] == observed["commit"]
    assert changed["tree"] == observed["tree"]
    assert changed["clean"] is False


def test_source_archive_does_not_inherit_parent_checkout_identity(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    archive = tmp_path / "archive"
    archive.mkdir()
    assert inspect_source(archive) == {
        "kind": "source_archive",
        "commit": None,
        "tree": None,
        "clean": None,
    }


def test_broken_git_metadata_is_not_mislabelled_as_a_source_archive(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError, match="Git identity"):
        inspect_source(tmp_path)


def test_operations_audit_separates_preparation_input_and_observed_source() -> None:
    result = audit_operations(ROOT)
    assert result["preparation_input"]["exact_release_candidate"] is False
    assert result["inspected_source"] == inspect_source(ROOT)
    assert result["execution_evidence"] == "not_generated_by_this_metadata_audit"
    assert result["owner_acceptance"] is False
    assert result["release_authorized"] is False
    assert "candidate_commit" not in result
    assert "owner_operated_checks" not in result


def test_release_audit_does_not_relabel_historical_builds_as_current_execution() -> None:
    result = audit_release(ROOT)
    assert result["inspected_source"] == inspect_source(ROOT)
    assert result["current_candidate_builds_executed_by_this_audit"] == 0
    assert result["current_reproduction_executed_by_this_audit"] is False
    assert result["owner_acceptance"] is False
    assert result["stable_release_authorized"] is False
    assert "candidate_commit" not in result
    assert "owner_operated_clean_candidate_count" not in result


@pytest.mark.parametrize(
    "script", ["check_track016_operations_audit.py", "check_track017_release_audit.py"]
)
def test_audit_cli_runs_without_pythonpath(script: str, tmp_path: Path) -> None:
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-B", str(ROOT / "scripts" / script), "--root", str(ROOT)],
        cwd=tmp_path,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    assert report["inspected_source"] == inspect_source(ROOT)
    assert report["owner_acceptance"] is False
