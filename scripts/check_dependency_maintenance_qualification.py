#!/usr/bin/env python3
"""Validate the bounded PR383 qualification and its five-input renewal."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parents[1]
<<<<<<< HEAD
APPROVAL = Path("docs/decisions/2026-12-27-pr-383-bounded-dependency-requalification.json")
APPROVAL_SHA256 = "daedd618ff14b8bcf62e1ba94c5300cc088046cb98cfec98d15253c5a95c98f0"
SOURCE_COMMIT = "a2db567afc1e1d6b645d92b2fbd981099b4342b0"
SOURCE_TREE = "c378495747999dbfabe913b3b009786d60e55665"
SOURCE_PROOF = Path("docs/decisions/2026-12-27-pr-383-approved-source.git-commit")
SOURCE_PROOF_SHA256 = "0709d19a341c4f4bb434581eaed1bd51cc560bb6921e8b7ad9690842c8a07ff8"
LOCK_SHA256 = "9a7be212df1e0d5a3d8f677b59bfc19b5fe01d96d19babf89e012742e70252f4"
=======
APPROVAL = Path("docs/decisions/2026-12-19-pr-383-bounded-dependency-requalification.json")
APPROVAL_SHA256 = "daedd618ff14b8bcf62e1ba94c5300cc088046cb98cfec98d15253c5a95c98f0"
SOURCE_COMMIT = "a2db567afc1e1d6b645d92b2fbd981099b4342b0"
SOURCE_TREE = "c378495747999dbfabe913b3b009786d60e55665"
SOURCE_PROOF = Path("docs/decisions/2026-12-19-pr-383-approved-source.git-commit")
SOURCE_PROOF_SHA256 = "0709d19a341c4f4bb434581eaed1bd51cc560bb6921e8b7ad9690842c8a07ff8"
LOCK_SHA256 = "9a7be212df1e0d5a3d8f677b59bfc19b5fe01d96d19babf89e012742e70252f4"
INPUT_RENEWAL = Path("manifests/burden/bounded-input-renewal-2026-12-27.json")
INPUT_RENEWAL_SHA256 = "7329bf6be741411cf226a2c7a8447be850046534c00c9e3fcf4d8f8f5e025b89"
CURRENT_COMMIT = "e91b3ef6855f370238fccc0ac0cb29408c57e87b"
CURRENT_TREE = "15633e56b4850826080ae2e904c2a8ef67beb7b7"
CURRENT_PROOF = Path("manifests/burden/track-010-inputs-2026-12-27.git-commit")
CURRENT_LOCK_SHA256 = "9a7be212df1e0d5a3d8f677b59bfc19b5fe01d96d19babf89e012742e70252f4"
>>>>>>> origin/main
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
    return _source_tree(root, SOURCE_PROOF, SOURCE_PROOF_SHA256, SOURCE_COMMIT, SOURCE_TREE)


def _source_tree(root: Path, proof: Path, digest: str, commit: str, tree: str) -> str:
    try:
        data = (root / proof).read_bytes()
    except OSError as exc:
        raise ApprovalError("approved source commit proof is missing") from exc
    if hashlib.sha256(data).hexdigest() != digest:
        raise ApprovalError("approved source commit proof hash drift")
    header = b"commit " + str(len(data)).encode("ascii") + b"\0"
    # SHA-1 is Git's object identifier here; the SHA-256 pin is also mandatory.
    if hashlib.sha1(header + data).hexdigest() != commit:
        raise ApprovalError("approved source Git object identity drift")
    if data.split(b"\n", 1)[0] != b"tree " + tree.encode("ascii"):
        raise ApprovalError("approved source commit/tree binding drift")
    return tree


def _read_approval(
    root: Path, path: Path = APPROVAL, digest: str = APPROVAL_SHA256
) -> dict[str, Any]:
    try:
        data = (root / path).read_bytes()
    except OSError as exc:
        raise ApprovalError("bounded dependency owner decision is missing") from exc
    if hashlib.sha256(data).hexdigest() != digest:
        raise ApprovalError("bounded dependency owner decision hash drift")
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ApprovalError("bounded dependency owner decision must be an object")
    return value


def _current_inputs(root: Path, parent: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Overlay only the reviewed replacements. Never mutate the PR383 evidence."""
    renewal = _read_approval(root, INPUT_RENEWAL, INPUT_RENEWAL_SHA256)
    source = renewal["source"]
    if (
        renewal["parent"] != {"path": APPROVAL.as_posix(), "sha256": APPROVAL_SHA256}
        or source["commit"] != CURRENT_COMMIT
        or source["tree"] != CURRENT_TREE
        or source["proof"] != CURRENT_PROOF.as_posix()
        or renewal["owner_decision"]
        != {
            "decided_by": "edithatogo",
            "status": "recorded",
            "user_response": "Approved",
            "scope": ["bounded_synthetic_technical_acceptance", "bounded_alpha_interface_renewal"],
        }
    ):
        raise ApprovalError("bounded input renewal identity or scope drift")
    _source_tree(root, CURRENT_PROOF, source["proof_sha256"], CURRENT_COMMIT, CURRENT_TREE)
    inputs = {row["path"]: row for row in parent["current_inputs"]}
    replacements = renewal["inputs"]
    if len(replacements) != 5 or len({row["path"] for row in replacements}) != 5:
        raise ApprovalError("bounded input renewal inventory drift")
    for row in replacements:
        path = row["path"]
        if path not in inputs or row["previous_sha256"] != inputs[path]["sha256"]:
            raise ApprovalError(f"bounded input renewal parent drift: {path}")
        inputs[path] = row
    if inputs["uv.lock"]["sha256"] != CURRENT_LOCK_SHA256:
        raise ApprovalError("bounded input renewal lock drift")
    return inputs


def required_paths() -> tuple[Path, ...]:
    """List exact evidence paths for isolated validator fixtures."""
    decision = _read_approval(ROOT)
    return tuple(
        dict.fromkeys(
            [
                APPROVAL,
                SOURCE_PROOF,
                INPUT_RENEWAL,
                CURRENT_PROOF,
                Path(decision["proposal"]["path"]),
            ]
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

    Return the unchanged parent decision for validating historical receipts.
    The live checkout must match its 143 retained and five renewed bindings.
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
    inputs = _current_inputs(root, decision)
    approved_paths = set(inputs)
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
    for binding in inputs.values():
        _verify_file(root, binding, "approved current input")
    for group, category in (
        ("historical_records", "preserved historical record"),
        ("artifacts", "approved proposal artifact"),
    ):
        for binding in decision[group]:
            _verify_file(root, binding, category)
    return decision
