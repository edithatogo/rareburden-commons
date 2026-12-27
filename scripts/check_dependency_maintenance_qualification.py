#!/usr/bin/env python3
"""Validate the owner's exact, bounded PR383 dependency requalification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parents[1]
APPROVAL = Path("docs/decisions/2026-12-27-pr-383-bounded-dependency-requalification.json")
APPROVAL_SHA256 = "60079099d3d57fc8258adbdf47383261f0206e2aef949d4efb7d6dbe3fd7375d"
SOURCE_COMMIT = "e91b3ef6855f370238fccc0ac0cb29408c57e87b"
SOURCE_TREE = "15633e56b4850826080ae2e904c2a8ef67beb7b7"
SOURCE_PROOF = Path("docs/decisions/2026-12-27-pr-383-approved-source.git-commit")
SOURCE_PROOF_SHA256 = "d1fb619807562a9a199bff25038a2968a7345bfb2e15f880ff8a0e4256296f9e"
LOCK_SHA256 = "9a7be212df1e0d5a3d8f677b59bfc19b5fe01d96d19babf89e012742e70252f4"
PROPOSAL_URL = "https://github.com/edithatogo/rareburden-commons/pull/383#issuecomment-7863990592"
ALLOWED_AUTHORITY = {
    "bounded_synthetic_technical_acceptance",
    "bounded_alpha_interface_renewal",
    "track009_dependency_satisfied_for_new_candidate",
}


class ApprovalError(ValueError):
    """The current evidence no longer matches the owner's bounded decision."""


def approved_source_tree(root: Path) -> str:
    """Authenticate the exact Git commit object retained before squash merge.

    Squash-only repositories can delete the source branch, so a fresh clone
    need not contain this commit in its object database. The retained bytes
    reproduce the approved Git object ID and bind its tree without a network
    lookup, an imported Git object or a replacement historical lock.
    """
    try:
        data = (root / SOURCE_PROOF).read_bytes()
    except OSError as exc:
        raise ApprovalError("approved source commit proof is missing") from exc
    if hashlib.sha256(data).hexdigest() != SOURCE_PROOF_SHA256:
        raise ApprovalError("approved source commit proof hash drift")
    header = b"commit " + str(len(data)).encode("ascii") + b"\0"
    # SHA-1 is Git's object identifier here; the SHA-256 pin is also mandatory.
    if hashlib.sha1(header + data).hexdigest() != SOURCE_COMMIT:
        raise ApprovalError("approved source Git object identity drift")
    if data.split(b"\n", 1)[0] != b"tree " + SOURCE_TREE.encode("ascii"):
        raise ApprovalError("approved source commit/tree binding drift")
    return SOURCE_TREE


def _read_approval(root: Path) -> dict[str, Any]:
    try:
        data = (root / APPROVAL).read_bytes()
    except OSError as exc:
        raise ApprovalError("bounded dependency owner decision is missing") from exc
    if hashlib.sha256(data).hexdigest() != APPROVAL_SHA256:
        raise ApprovalError("bounded dependency owner decision hash drift")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ApprovalError("bounded dependency owner decision must be an object")
    return value


def required_paths() -> tuple[Path, ...]:
    """List exact evidence paths for isolated validator fixtures."""
    decision = _read_approval(ROOT)
    return tuple(
        dict.fromkeys(
            [APPROVAL, SOURCE_PROOF, Path(decision["proposal"]["path"])]
            + [
                Path(row["path"])
                for group in ("current_inputs", "historical_records", "artifacts")
                for row in decision[group]
            ]
        )
    )


def _verify_file(root: Path, binding: dict[str, Any], category: str) -> None:
    relative = Path(binding["path"])
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root.resolve()):
        raise ApprovalError(f"{category} path escapes repository: {relative}")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ApprovalError(f"{category} is missing: {relative}") from exc
    if len(data) != binding["bytes"] or hashlib.sha256(data).hexdigest() != binding["sha256"]:
        raise ApprovalError(f"{category} hash drift: {relative}")


def validate(root: Path) -> dict[str, Any]:
    """Require the recorded decision, current implementation and approved bytes.

    The approved source precedes the evidence integration commit. Its identity
    is immutable; current Python implementation, schemas, selected inputs and
    dependency exports must still match it. Historical records are separately
    preserved and never substitute for checking the current dependency lock.
    """
    decision = _read_approval(root)
    owner = decision["owner_decision"]
    if (
        owner["status"] != "recorded"
        or owner["decided_by"] != "edithatogo"
        or owner["selected_option_id"] != "accept_bounded_requalification"
        or owner["user_response"] != "Dylan approved recommendations: rareburden record bounded requalification decision + bindings/SBOM"
        or owner["proposal_url"] != PROPOSAL_URL
    ):
        raise ApprovalError("exact bounded owner acceptance is not recorded")
    source = decision["source"]
    if source != {
        "commit": SOURCE_COMMIT,
        "tree": SOURCE_TREE,
        "lockfile_sha256": LOCK_SHA256,
    }:
        raise ApprovalError("approved dependency source identity drift")
    approved_source_tree(root)
    authority = decision["authority"]
    if {key for key, value in authority.items() if value is True} != ALLOWED_AUTHORITY:
        raise ApprovalError("dependency renewal exceeds its bounded authority")
    if any(type(value) is not bool for value in authority.values()):
        raise ApprovalError("dependency authority values must be explicit booleans")
    approved_paths = {row["path"] for row in decision["current_inputs"]}
    for directory, suffix, excluded_prefix in (
        ("src/rareburden", ".py", "src/rareburden/resources/"),
        ("schemas", ".json", ""),
    ):
        expected = {
            path
            for path in approved_paths
            if path.startswith(directory + "/")
            and path.endswith(suffix)
            and (not excluded_prefix or not path.startswith(excluded_prefix))
        }
        actual = {
            path.relative_to(root).as_posix()
            for path in (root / directory).rglob("*" + suffix)
            if path.is_file()
            and (
                not excluded_prefix
                or not path.relative_to(root).as_posix().startswith(excluded_prefix)
            )
        }
        if actual != expected:
            raise ApprovalError(f"approved current file inventory drift: {directory}")
    _verify_file(root, decision["proposal"], "immutable proposal")
    for group, category in (
        ("current_inputs", "approved current input"),
        ("historical_records", "preserved historical record"),
        ("artifacts", "approved proposal artifact"),
    ):
        for binding in decision[group]:
            _verify_file(root, binding, category)
    return decision
