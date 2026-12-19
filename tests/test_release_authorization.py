from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import urllib.error
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts import check_release_authorization as authorization
from scripts.check_release_authorization import (
    EVIDENCE_ROLES,
    REPOSITORY,
    SCOPE,
    ReleaseAuthorizationError,
    artifact_paths,
    require_release_absent,
    validate_release_authorization,
)

ROOT = Path(__file__).parents[1]
NOW = datetime(2026, 12, 19, 12, tzinfo=UTC)
VERSION = "0.3.0rc9"
TAG = "v0.3.0-rc.9"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _binding(path: str, content: bytes) -> dict[str, Any]:
    return {"path": path, "sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}


@dataclass
class Candidate:
    root: Path
    commit: str
    tree: str
    approval: str
    document: dict[str, Any]

    @property
    def path(self) -> str:
        return f"docs/releases/authorizations/{TAG}.json"

    def record(self, document: dict[str, Any], *, encoding: str = "utf-8") -> str:
        _git(self.root, "checkout", "main")
        path = self.root / self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document, indent=2) + "\n", encoding=encoding)
        _git(self.root, "add", "docs")
        _git(self.root, "commit", "-m", "Record synthetic test decision")
        approval = _git(self.root, "rev-parse", "HEAD")
        _git(self.root, "update-ref", authorization.MAIN_REF, approval)
        _git(self.root, "checkout", "--detach", self.commit)
        return approval

    def validate(self, **kwargs: Any) -> dict[str, str]:
        return validate_release_authorization(
            self.root, tag=TAG, authorization_commit=self.approval, now=NOW, **kwargs
        )


@pytest.fixture
def candidate(tmp_path: Path) -> Candidate:
    root = tmp_path / "repository"
    root.mkdir()
    _git(root, "init", "--initial-branch=main")
    _git(root, "config", "user.name", "Synthetic Test Fixture")
    _git(root, "config", "user.email", "fixture@example.invalid")
    _git(root, "config", "core.autocrlf", "false")
    files = {
        ".gitignore": b"dist/\n",
        "pyproject.toml": f'[project]\nname = "rareburden"\nversion = "{VERSION}"\n'.encode(),
        "src/rareburden/__init__.py": f'__version__ = "{VERSION}"\n'.encode(),
        "CHANGELOG.md": f"# Changelog\n\n## {VERSION}\n".encode(),
        "uv.lock": b"version = 1\n",
    }
    files.update({path: (path + "\n").encode() for path in artifact_paths(VERSION)})
    for path, content in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    _git(root, "add", ".")
    _git(root, "commit", "-m", "Synthetic candidate fixture")
    commit = _git(root, "rev-parse", "HEAD")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    # Tags exist only in this disposable local fixture, never in the work repository.
    _git(root, "tag", TAG)
    evidence_path = "docs/releases/evidence/synthetic-fixture.json"
    evidence = json.dumps(
        {"candidate": {"commit": commit, "tree": tree}, "scope": "synthetic test only"}
    ).encode()
    (root / evidence_path).parent.mkdir(parents=True)
    (root / evidence_path).write_bytes(evidence)
    document = {
        "schema_version": "1.0.0",
        "record_type": "bounded_prerelease_authorization",
        "repository": REPOSITORY,
        "candidate": {
            "tag": TAG,
            "commit": commit,
            "tree": tree,
            "version": VERSION,
            "lockfile_sha256": hashlib.sha256(files["uv.lock"]).hexdigest(),
        },
        "owner_decision": {
            "status": "authorized",
            "decided_by": "edithatogo",
            "action": "publish_bounded_prerelease",
            "decided_at_utc": "2026-12-19T10:00:00Z",
            "expires_at_utc": "2026-12-20T10:00:00Z",
            "source_locator": "synthetic-test-fixture:no-real-approval",
            "source_statement": "Synthetic test fixture only; no real release is authorized.",
            "rationale": "Exercise the validator in an isolated disposable Git repository.",
        },
        "scope": dict(SCOPE),
        "evidence": [
            {
                "role": role,
                **_binding(evidence_path, evidence),
                "candidate_commit": commit,
                "candidate_tree": tree,
            }
            for role in sorted(EVIDENCE_ROLES)
        ],
        "artifacts": [_binding(path, files[path]) for path in artifact_paths(VERSION)],
    }
    value = Candidate(root, commit, tree, "", document)
    value.approval = value.record(document)
    return value


def test_later_main_decision_binds_clean_earlier_candidate(candidate: Candidate) -> None:
    assert not (candidate.root / candidate.path).exists()
    result = candidate.validate(check_artifacts=True)
    assert result["candidate_commit"] == candidate.commit
    assert result["candidate_tree"] == candidate.tree
    assert result["authorization_commit"] == candidate.approval
    assert result["authorization_commit"] != result["candidate_commit"]
    assert _git(candidate.root, "status", "--porcelain") == ""


@pytest.mark.parametrize(
    ("section", "field", "value", "message"),
    [
        ("owner_decision", "status", "pending", "missing or pending"),
        ("owner_decision", "decided_by", "advisory-agent", "missing or pending"),
        ("owner_decision", "action", "prepare_only", "missing or pending"),
        ("owner_decision", "source_locator", "", "non-empty"),
        ("owner_decision", "source_statement", "", "non-empty"),
        ("owner_decision", "expires_at_utc", "2026-12-19T11:00:00Z", "expired"),
        ("owner_decision", "decided_at_utc", "2026-12-20T00:00:00Z", "future-dated"),
        ("owner_decision", "expires_at_utc", "2026-12-20T00:00:00", "timezone"),
        ("owner_decision", "expires_at_utc", "not-a-date", "ISO-8601"),
        ("candidate", "commit", "a" * 40, "exact candidate"),
        ("candidate", "tree", "b" * 40, "exact candidate"),
        ("candidate", "lockfile_sha256", "0" * 64, "exact candidate"),
        ("scope", "production_operations", True, "bounded prerelease scope"),
        ("scope", "stable_release", True, "bounded prerelease scope"),
        ("scope", "software_prerelease", 1, "bounded prerelease scope"),
    ],
)
def test_rejects_nonqualifying_decisions(
    candidate: Candidate, section: str, field: str, value: Any, message: str
) -> None:
    document = copy.deepcopy(candidate.document)
    document[section][field] = value
    candidate.approval = candidate.record(document)
    with pytest.raises(ReleaseAuthorizationError, match=message):
        candidate.validate()


def test_current_main_revocation_cannot_reuse_old_approval(candidate: Candidate) -> None:
    document = copy.deepcopy(candidate.document)
    document["owner_decision"]["status"] = "revoked"
    candidate.record(document)
    with pytest.raises(ReleaseAuthorizationError, match="changed or was revoked"):
        candidate.validate()


def test_later_unrelated_main_commit_keeps_same_decision(candidate: Candidate) -> None:
    _git(candidate.root, "checkout", "main")
    (candidate.root / "unrelated.md").write_text("unrelated metadata\n", encoding="utf-8")
    _git(candidate.root, "add", "unrelated.md")
    _git(candidate.root, "commit", "-m", "Unrelated test metadata")
    latest = _git(candidate.root, "rev-parse", "HEAD")
    _git(candidate.root, "update-ref", authorization.MAIN_REF, latest)
    _git(candidate.root, "checkout", "--detach", candidate.commit)
    result = candidate.validate()
    assert result["authorization_commit"] == candidate.approval
    assert result["observed_main_commit"] == latest


def test_same_truthy_replacement_is_not_the_preflight_decision(candidate: Candidate) -> None:
    digest = candidate.validate()["authorization_sha256"]
    document = copy.deepcopy(candidate.document)
    document["owner_decision"]["rationale"] = "Different synthetic fixture decision."
    candidate.approval = candidate.record(document)
    with pytest.raises(ReleaseAuthorizationError, match="read-only preflight"):
        candidate.validate(expected_authorization_sha256=digest)


def test_dirty_candidate_fails_before_authority(candidate: Candidate) -> None:
    (candidate.root / "uv.lock").write_text("changed\n", encoding="utf-8")
    with pytest.raises(ReleaseAuthorizationError, match="not clean"):
        candidate.validate()


def test_branch_name_cannot_substitute_for_release_tag(candidate: Candidate) -> None:
    _git(candidate.root, "tag", "--delete", TAG)
    _git(candidate.root, "branch", TAG, candidate.commit)
    with pytest.raises(ReleaseAuthorizationError, match="Git identity"):
        candidate.validate()


def test_authorization_must_be_utf8(candidate: Candidate) -> None:
    candidate.approval = candidate.record(candidate.document, encoding="utf-16")
    with pytest.raises(ReleaseAuthorizationError, match="UTF-8 JSON"):
        candidate.validate()


def test_stable_version_is_not_authorized_by_prerelease_contract(candidate: Candidate) -> None:
    _git(candidate.root, "checkout", "main")
    for relative in ("pyproject.toml", "src/rareburden/__init__.py", "CHANGELOG.md"):
        path = candidate.root / relative
        path.write_text(
            path.read_text(encoding="utf-8").replace(VERSION, "1.0.0"), encoding="utf-8"
        )
    _git(candidate.root, "add", ".")
    _git(candidate.root, "commit", "-m", "Synthetic stable version")
    _git(candidate.root, "tag", "v1.0.0")
    with pytest.raises(ReleaseAuthorizationError, match="stable release is blocked"):
        validate_release_authorization(
            candidate.root, tag="v1.0.0", authorization_commit=candidate.approval, now=NOW
        )


def test_other_repository_cannot_use_this_authority(candidate: Candidate) -> None:
    with pytest.raises(ReleaseAuthorizationError, match="different repository"):
        candidate.validate(repository="example/another-repository")


def test_missing_authority_and_mutable_ref_are_rejected(candidate: Candidate) -> None:
    with pytest.raises(ReleaseAuthorizationError, match="40-hex"):
        validate_release_authorization(
            candidate.root, tag=TAG, authorization_commit="main", now=NOW
        )
    with pytest.raises(ReleaseAuthorizationError, match="separate, later"):
        validate_release_authorization(
            candidate.root, tag=TAG, authorization_commit=candidate.commit, now=NOW
        )
    _git(candidate.root, "checkout", "main")
    _git(candidate.root, "rm", candidate.path)
    _git(candidate.root, "commit", "-m", "Remove synthetic authority")
    _git(candidate.root, "update-ref", authorization.MAIN_REF, "HEAD")
    _git(candidate.root, "checkout", "--detach", candidate.commit)
    with pytest.raises(ReleaseAuthorizationError, match="tracked regular file"):
        candidate.validate()


@pytest.mark.parametrize(
    "field,value",
    [("sha256", "0" * 64), ("bytes", 1), ("candidate_tree", "b" * 40), ("path", "../outside.json")],
)
def test_unbound_or_escaping_evidence_is_rejected(
    candidate: Candidate, field: str, value: Any
) -> None:
    document = copy.deepcopy(candidate.document)
    document["evidence"][0][field] = value
    candidate.approval = candidate.record(document)
    with pytest.raises(ReleaseAuthorizationError):
        candidate.validate()


def test_evidence_must_remain_identical_on_current_main(candidate: Candidate) -> None:
    _git(candidate.root, "checkout", "main")
    path = candidate.root / candidate.document["evidence"][0]["path"]
    path.write_text("changed evidence\n", encoding="utf-8")
    _git(candidate.root, "add", "docs")
    _git(candidate.root, "commit", "-m", "Change synthetic evidence")
    _git(candidate.root, "update-ref", authorization.MAIN_REF, "HEAD")
    _git(candidate.root, "checkout", "--detach", candidate.commit)
    with pytest.raises(ReleaseAuthorizationError, match="evidence changed"):
        candidate.validate()


def test_missing_or_duplicate_evidence_role_is_rejected(candidate: Candidate) -> None:
    document = copy.deepcopy(candidate.document)
    document["evidence"][0] = copy.deepcopy(document["evidence"][1])
    candidate.approval = candidate.record(document)
    with pytest.raises(ReleaseAuthorizationError, match="duplicate or unsupported evidence"):
        candidate.validate()


def test_rebuilt_artifact_must_match_approved_bytes(candidate: Candidate) -> None:
    wheel = candidate.root / next(iter(artifact_paths(VERSION)))
    wheel.write_bytes(b"different build bytes")
    candidate.validate()  # The read-only preflight does not claim a build has happened.
    with pytest.raises(ReleaseAuthorizationError, match="byte/hash mismatch"):
        candidate.validate(check_artifacts=True)
    wheel.unlink()
    with pytest.raises(ReleaseAuthorizationError, match="artifact is missing"):
        candidate.validate(check_artifacts=True)


def test_staged_publication_bytes_are_checked(candidate: Candidate, tmp_path: Path) -> None:
    staged = tmp_path / "stage"
    for source, destination in artifact_paths(VERSION).items():
        path = staged / destination
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((candidate.root / source).read_bytes())
    candidate.validate(staging_dir=staged)
    (staged / "rareburden.cdx.json").write_bytes(b"altered staged SBOM")
    with pytest.raises(ReleaseAuthorizationError, match="byte/hash mismatch"):
        candidate.validate(staging_dir=staged)


def test_approval_must_be_on_main_and_descend_from_candidate(candidate: Candidate) -> None:
    _git(candidate.root, "update-ref", authorization.MAIN_REF, candidate.commit)
    with pytest.raises(ReleaseAuthorizationError, match="Git identity"):
        candidate.validate()


@pytest.mark.parametrize("status,passes", [(404, True), (401, False), (403, False), (500, False)])
def test_release_absence_is_fail_closed(
    monkeypatch: pytest.MonkeyPatch, status: int, passes: bool
) -> None:
    class FakeOpener:
        def open(self, request: Any, timeout: int) -> None:
            assert request.full_url.endswith("/releases/tags/" + TAG)
            assert timeout == 20
            raise urllib.error.HTTPError(request.full_url, status, "fixture", {}, None)

    monkeypatch.setattr(authorization.urllib.request, "build_opener", lambda *_: FakeOpener())
    if passes:
        require_release_absent(TAG)
    else:
        with pytest.raises(ReleaseAuthorizationError, match="release absence"):
            require_release_absent(TAG)


def test_existing_release_blocks_without_mutation(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        def __enter__(self) -> Response:
            return self

        def __exit__(self, *_: Any) -> None:
            pass

    class FakeOpener:
        def open(self, request: Any, timeout: int) -> Response:
            assert request.get_method() == "GET"
            return Response()

    monkeypatch.setattr(authorization.urllib.request, "build_opener", lambda *_: FakeOpener())
    with pytest.raises(ReleaseAuthorizationError, match="already exists"):
        require_release_absent(TAG)


def test_workflow_gates_privileges_and_never_overwrites_releases() -> None:
    text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    workflow = yaml.load(text, Loader=yaml.BaseLoader)
    assert set(workflow["on"]) == {"push"}
    assert workflow["on"]["push"]["tags"] == ["v*"]
    jobs = workflow["jobs"]
    assert jobs["authorize"]["permissions"] == {"contents": "read"}
    publisher = jobs["build-attest-release"]
    assert publisher["needs"] == "authorize"
    assert publisher["environment"] == "release"
    runs = [step.get("run", "") for step in publisher["steps"]]
    assert sum("--expected-authorization-sha256" in command for command in runs) >= 3
    assert any(
        "--staging-dir" in command and "--check-release-absent" in command for command in runs
    )
    assert "--clobber" not in text
    assert "--method DELETE" not in text
    assert "gh release upload" not in text
    assert "--verify-tag --prerelease --latest=false" in text
    assert "ATTESTATION_SHA256SUMS" in text
