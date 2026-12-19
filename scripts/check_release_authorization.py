#!/usr/bin/env python3
"""Require an exact, current owner decision before bounded prerelease publication.

The decision is read from a later protected-main commit, never from the tagged
candidate itself. This checks repository evidence; it is not a digital signature
or an independent, institutional or third-party approval service.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_release_identity import ReleaseIdentityError, validate_release_identity

REPOSITORY = "edithatogo/rareburden-commons"
MAIN_REF = "refs/remotes/origin/main"
COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SCOPE = {
    "software_prerelease": True,
    "synthetic_repository_evidence": True,
    "stable_release": False,
    "production_operations": False,
    "controlled_data": False,
    "empirical_validity": False,
    "independent_human_review": False,
    "external_authority": False,
}
EVIDENCE_ROLES = {
    "preparation",
    "owner_reproduction",
    "recovery",
    "agent_review",
    "scope_and_rights",
}


class ReleaseAuthorizationError(ValueError):
    """Publication lacks a current, exact and attributable owner decision."""


def _mapping(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != keys:
        raise ReleaseAuthorizationError(f"{label} must contain exactly: {', '.join(sorted(keys))}")
    return value


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReleaseAuthorizationError(f"{label} must be a non-empty string")
    return value


def _relative(value: Any) -> str:
    text = _text(value, "evidence path")
    path = PurePosixPath(text)
    if (
        path.is_absolute()
        or str(path) != text
        or ".." in path.parts
        or not re.fullmatch(r"[A-Za-z0-9_.\-/]+", text)
        or text == "."
    ):
        raise ReleaseAuthorizationError(
            "evidence path must be a canonical repository-relative path"
        )
    return text


def _git(root: Path, *arguments: str) -> bytes:
    try:
        return subprocess.run(["git", *arguments], cwd=root, check=True, capture_output=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ReleaseAuthorizationError("required Git identity or evidence is unavailable") from exc


def _commit(root: Path, value: str) -> str:
    result = _git(root, "rev-parse", "--verify", value + "^{commit}").decode().strip()
    if not COMMIT.fullmatch(result):
        raise ReleaseAuthorizationError("Git commit identity is invalid")
    return result


def _git_file(root: Path, commit: str, path: str) -> bytes:
    entry = _git(root, "ls-tree", commit, "--", path).split(b"\t", 1)[0].split()
    if len(entry) != 3 or entry[0] not in {b"100644", b"100755"} or entry[1] != b"blob":
        raise ReleaseAuthorizationError(f"evidence must be a tracked regular file: {path}")
    return _git(root, "show", f"{commit}:{path}")


def _object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ReleaseAuthorizationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _timestamp(value: Any, label: str) -> datetime:
    try:
        result = datetime.fromisoformat(_text(value, label).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReleaseAuthorizationError(f"{label} must be an ISO-8601 timestamp") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ReleaseAuthorizationError(f"{label} must include a timezone")
    return result.astimezone(UTC)


def _check_bytes(data: bytes, binding: dict[str, Any], label: str) -> None:
    if (
        type(binding.get("bytes")) is not int
        or binding["bytes"] <= 0
        or not isinstance(binding.get("sha256"), str)
        or not SHA256.fullmatch(binding["sha256"])
    ):
        raise ReleaseAuthorizationError(f"{label} requires positive bytes and a SHA-256 digest")
    if len(data) != binding["bytes"] or hashlib.sha256(data).hexdigest() != binding["sha256"]:
        raise ReleaseAuthorizationError(f"{label} byte/hash mismatch")


def artifact_paths(version: str) -> dict[str, str]:
    """Map the five approved source/build inputs to their publication paths."""
    return {
        f"dist/rareburden-{version}-py3-none-any.whl": f"rareburden-{version}-py3-none-any.whl",
        f"dist/rareburden-{version}.tar.gz": f"rareburden-{version}.tar.gz",
        "rareburden.cdx.json": "rareburden.cdx.json",
        "examples/config/release-attestation-profile.json": "attestation-evidence/profile.json",
        "scripts/verify_release_attestation.py": (
            "attestation-evidence/verify_release_attestation.py"
        ),
    }


def validate_release_authorization(
    root: Path,
    *,
    tag: str,
    authorization_commit: str,
    expected_authorization_sha256: str | None = None,
    check_artifacts: bool = False,
    staging_dir: Path | None = None,
    now: datetime | None = None,
    repository: str = REPOSITORY,
) -> dict[str, str]:
    """Check the immutable decision and its continued applicability on fetched main.

    The caller must freshly fetch main before this check. Evidence is read at
    the immutable approval commit and must remain identical at fetched main.
    Neither a dirty checkout nor a different tag/tree can reuse the decision.
    """
    root = root.resolve()
    if repository != REPOSITORY:
        raise ReleaseAuthorizationError("release authorization is for a different repository")
    try:
        version = validate_release_identity(root, tag=tag)
    except ReleaseIdentityError as exc:
        raise ReleaseAuthorizationError(str(exc)) from exc
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:a|b|rc)\d+", version):
        raise ReleaseAuthorizationError(
            "only bounded prereleases are supported; stable release is blocked"
        )
    if not COMMIT.fullmatch(authorization_commit):
        raise ReleaseAuthorizationError("authorization commit must be an immutable 40-hex commit")
    head = _commit(root, "HEAD")
    if _commit(root, f"refs/tags/{tag}") != head:
        raise ReleaseAuthorizationError("canonical tag does not identify the checked-out candidate")
    tree = _git(root, "rev-parse", "HEAD^{tree}").decode().strip()
    approval = _commit(root, authorization_commit)
    current_main = _commit(root, MAIN_REF)
    if approval != authorization_commit or approval == head:
        raise ReleaseAuthorizationError("authorization must be a separate, later commit")
    _git(root, "merge-base", "--is-ancestor", head, approval)
    _git(root, "merge-base", "--is-ancestor", approval, current_main)
    path = f"docs/releases/authorizations/{tag}.json"
    raw = _git_file(root, approval, path)
    if raw != _git_file(root, current_main, path):
        raise ReleaseAuthorizationError("authorization changed or was revoked on current main")
    digest = hashlib.sha256(raw).hexdigest()
    if expected_authorization_sha256 is not None and (
        not SHA256.fullmatch(expected_authorization_sha256)
        or expected_authorization_sha256 != digest
    ):
        raise ReleaseAuthorizationError("authorization differs from the read-only preflight")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_object_pairs)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseAuthorizationError("authorization must be valid UTF-8 JSON") from exc
    _mapping(
        document,
        {
            "schema_version",
            "record_type",
            "repository",
            "candidate",
            "owner_decision",
            "scope",
            "evidence",
            "artifacts",
        },
        "authorization",
    )
    if (
        document["schema_version"] != "1.0.0"
        or document["record_type"] != "bounded_prerelease_authorization"
        or document["repository"] != REPOSITORY
    ):
        raise ReleaseAuthorizationError("unexpected release authorization identity")
    candidate = {
        "tag": tag,
        "commit": head,
        "tree": tree,
        "version": version,
        "lockfile_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
    }
    if document["candidate"] != candidate:
        raise ReleaseAuthorizationError("authorization does not bind this exact candidate and lock")
    if document["scope"] != SCOPE or any(type(v) is not bool for v in document["scope"].values()):
        raise ReleaseAuthorizationError("authorization exceeds the bounded prerelease scope")
    owner = _mapping(
        document["owner_decision"],
        {
            "status",
            "decided_by",
            "action",
            "decided_at_utc",
            "expires_at_utc",
            "source_locator",
            "source_statement",
            "rationale",
        },
        "owner decision",
    )
    if (
        owner["status"] != "authorized"
        or owner["decided_by"] != "edithatogo"
        or owner["action"] != "publish_bounded_prerelease"
    ):
        raise ReleaseAuthorizationError(
            "explicit owner publication authorization is missing or pending"
        )
    for field in ("source_locator", "source_statement", "rationale"):
        _text(owner[field], f"owner {field}")
    decision_time = _timestamp(owner["decided_at_utc"], "decision time")
    expiry = _timestamp(owner["expires_at_utc"], "decision expiry")
    observed = now or datetime.now(UTC)
    if observed.tzinfo is None or observed.utcoffset() is None:
        raise ReleaseAuthorizationError("validation time must include a timezone")
    if not decision_time <= observed < expiry:
        raise ReleaseAuthorizationError(
            "owner publication authorization is future-dated or expired"
        )
    evidence = document["evidence"]
    if not isinstance(evidence, list) or len(evidence) != len(EVIDENCE_ROLES):
        raise ReleaseAuthorizationError(
            "authorization requires every bounded release evidence role"
        )
    roles: set[str] = set()
    for binding in evidence:
        _mapping(
            binding,
            {"role", "path", "sha256", "bytes", "candidate_commit", "candidate_tree"},
            "evidence binding",
        )
        role = _text(binding["role"], "evidence role")
        if role in roles or role not in EVIDENCE_ROLES:
            raise ReleaseAuthorizationError("duplicate or unsupported evidence role")
        roles.add(role)
        if binding["candidate_commit"] != head or binding["candidate_tree"] != tree:
            raise ReleaseAuthorizationError(f"{role} evidence is not bound to the exact candidate")
        evidence_path = _relative(binding["path"])
        if evidence_path == path:
            raise ReleaseAuthorizationError("authorization cannot cite itself as evidence")
        data = _git_file(root, approval, evidence_path)
        _check_bytes(data, binding, f"{role} evidence")
        if data != _git_file(root, current_main, evidence_path):
            raise ReleaseAuthorizationError(f"{role} evidence changed on current main")
    artifacts = document["artifacts"]
    expected_paths = artifact_paths(version)
    if not isinstance(artifacts, list) or len(artifacts) != len(expected_paths):
        raise ReleaseAuthorizationError("authorization must bind exactly the five release inputs")
    seen: set[str] = set()
    for binding in artifacts:
        _mapping(binding, {"path", "sha256", "bytes"}, "artifact binding")
        artifact_path = _relative(binding["path"])
        if artifact_path not in expected_paths or artifact_path in seen:
            raise ReleaseAuthorizationError("duplicate or unsupported release artifact")
        seen.add(artifact_path)
        # Source inputs always exist; rebuilt distributions are checked after preparation.
        if not artifact_path.startswith("dist/") or check_artifacts or staging_dir is not None:
            local = (
                staging_dir / expected_paths[artifact_path]
                if staging_dir is not None
                else root / artifact_path
            )
            base = staging_dir.resolve() if staging_dir is not None else root
            if local.is_symlink() or not local.resolve().is_relative_to(base):
                raise ReleaseAuthorizationError("release artifact escapes its approved directory")
            try:
                _check_bytes(local.read_bytes(), binding, artifact_path)
            except OSError as exc:
                raise ReleaseAuthorizationError(
                    f"approved release artifact is missing: {artifact_path}"
                ) from exc
        elif (
            type(binding["bytes"]) is not int
            or binding["bytes"] <= 0
            or not isinstance(binding["sha256"], str)
            or not SHA256.fullmatch(binding["sha256"])
        ):
            raise ReleaseAuthorizationError("distribution requires positive bytes and SHA-256")
    return {
        "candidate_commit": head,
        "candidate_tree": tree,
        "version": version,
        "tag": tag,
        "authorization_commit": approval,
        "authorization_sha256": digest,
        "observed_main_commit": current_main,
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        raise ReleaseAuthorizationError("release existence request must not redirect")


def require_release_absent(tag: str, *, token: str | None = None) -> None:
    """Read GitHub only; an existing release or uncertain API result blocks publication."""
    quoted_tag = urllib.parse.quote(tag, safe="")
    url = f"https://api.github.com/repos/{REPOSITORY}/releases/tags/{quoted_tag}"
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=20):
            raise ReleaseAuthorizationError(
                "release already exists; immutable assets cannot be replaced"
            )
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise ReleaseAuthorizationError(
                f"cannot establish release absence: HTTP {exc.code}"
            ) from exc
    except (OSError, urllib.error.URLError) as exc:
        raise ReleaseAuthorizationError("cannot establish release absence") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--tag", required=True)
    parser.add_argument("--authorization-commit", required=True)
    parser.add_argument("--expected-authorization-sha256")
    parser.add_argument("--repository", default=REPOSITORY)
    parser.add_argument("--check-artifacts", action="store_true")
    parser.add_argument("--staging-dir", type=Path)
    parser.add_argument("--check-release-absent", action="store_true")
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    try:
        result = validate_release_authorization(
            args.root,
            tag=args.tag,
            authorization_commit=args.authorization_commit,
            expected_authorization_sha256=args.expected_authorization_sha256,
            check_artifacts=args.check_artifacts,
            staging_dir=args.staging_dir,
            repository=args.repository,
        )
        if args.check_release_absent:
            require_release_absent(args.tag, token=os.environ.get("GH_TOKEN"))
        if args.github_output:
            with args.github_output.open("a", encoding="utf-8", newline="\n") as output:
                output.write("".join(f"{key}={value}\n" for key, value in result.items()))
    except (ReleaseAuthorizationError, OSError) as exc:
        print(f"Release authorization failed: {exc}")
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
