"""Exercise recovery with real local Git objects and fixture-only programme code."""

from __future__ import annotations

import io
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

import pytest

from scripts.check_release_recovery import (
    CLAIMS,
    KNOWN_GITLINKS,
    RecoveryError,
    _Commands,
    _environment,
    _extract_archive,
    _inspect_source,
    _sha256,
    _tree_inventory,
    _verify_files,
    main,
    qualify,
    validate_receipt,
)


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        capture_output=True,
        text=True,
        env=_environment(),
    ).stdout.strip()


def commit_all(root: Path) -> None:
    git(root, "add", ".")
    git(
        root,
        "-c",
        "user.name=Recovery fixture",
        "-c",
        "user.email=recovery@example.invalid",
        "commit",
        "-qm",
        "Recovery fixture",
    )


@pytest.fixture
def candidate(tmp_path: Path) -> Path:
    root = tmp_path / "candidate"
    root.mkdir()
    git(root, "init", "-q")
    (root / ".gitignore").write_bytes(b"outputs/**\n__pycache__/\n")
    (root / ".gitattributes").write_bytes(b"* text=auto eol=lf\n")
    (root / "payload.txt").write_bytes(b"committed fixture bytes\n")
    package = root / "src" / "rareburden"
    package.mkdir(parents=True)
    (package / "__init__.py").write_bytes(b"")
    # This small fixture verifies invocation/restoration; it is not production evidence.
    (package / "__main__.py").write_bytes(
        b"import argparse, json\n"
        b"from pathlib import Path\n"
        b"p = argparse.ArgumentParser()\n"
        b"p.add_argument('command', choices=['validate-programme'])\n"
        b"p.add_argument('--root', type=Path, required=True)\n"
        b"p.add_argument('--json', action='store_true', required=True)\n"
        b"a = p.parse_args()\n"
        b"assert a.root.resolve() == Path.cwd().resolve()\n"
        b"assert (a.root / 'payload.txt').read_bytes() == b'committed fixture bytes\\n'\n"
        b"names = ('catalog', 'roadmap', 'landscape')\n"
        b"print(json.dumps({k: {'fixture_valid': True} for k in names}))\n"
    )
    commit_all(root)
    return root


def test_real_bundle_and_archive_recovery(candidate: Path, tmp_path: Path) -> None:
    commit = git(candidate, "rev-parse", "HEAD")
    tree = git(candidate, "rev-parse", "HEAD^{tree}")
    output = tmp_path / "evidence"
    receipt_path = qualify(candidate, output, commit=commit, tree=tree)
    receipt = validate_receipt(receipt_path, expected_commit=commit, expected_tree=tree)
    assert receipt["claims"] == CLAIMS
    assert receipt["executed_by"] == {"kind": "agent", "independent": False}
    assert receipt["inventory"]["file_count"] == 5
    assert receipt["temporary_restorations_removed"] is True
    assert {item["kind"] for item in receipt["restorations"]} == {"git_bundle", "source_archive"}
    assert _sha256(output / "inventory.json") == receipt["inventory"]["sha256"]
    for artifact in receipt["artifacts"]:
        path = output / artifact["path"]
        assert _sha256(path) == artifact["sha256"]
        assert path.stat().st_size == artifact["bytes"]
    for command in receipt["commands"]:
        assert command["returncode"] == 0
        for stream in ("stdout", "stderr"):
            path = output / command[stream]["path"]
            assert _sha256(path) == command[stream]["sha256"]
            assert path.stat().st_size == command[stream]["bytes"]
        if command["label"].endswith("_programme"):
            assert not Path(command["cwd"]).exists()
    assert git(candidate, "status", "--porcelain") == ""
    with pytest.raises(RecoveryError, match="candidate commit differs"):
        validate_receipt(receipt_path, expected_commit="0" * 40)


def test_ignored_output_does_not_dirty_source(candidate: Path) -> None:
    assert (
        main(["--root", str(candidate), "--output", str(candidate / "outputs" / "recovery")]) == 0
    )
    assert git(candidate, "status", "--porcelain") == ""
    assert (candidate / "outputs" / "recovery" / "receipt.json").is_file()


@pytest.mark.skipif(os.name == "nt", reason="POSIX temporary-directory symlink regression")
def test_recovery_allows_symlinked_temporary_ancestor_outside_root(
    candidate: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    physical = tmp_path / "physical-temp"
    physical.mkdir()
    linked = tmp_path / "linked-temp"
    linked.symlink_to(physical, target_is_directory=True)
    monkeypatch.setattr(tempfile, "tempdir", str(linked))

    receipt = validate_receipt(qualify(candidate, tmp_path / "linked-temp-recovery"))
    restored_inventory = next(
        command for command in receipt["commands"] if command["label"] == "bundle_inventory"
    )
    assert Path(restored_inventory["cwd"]).is_relative_to(linked)
    assert receipt["outcome"] == "passed"
    assert receipt["claims"] == CLAIMS
    assert receipt["temporary_restorations_removed"] is True


@pytest.mark.skipif(os.name == "nt", reason="POSIX repository-directory symlink rejection")
def test_inventory_rejects_symlinked_parent_inside_root(candidate: Path, tmp_path: Path) -> None:
    commit = git(candidate, "rev-parse", "HEAD")
    tree = git(candidate, "rev-parse", "HEAD^{tree}")
    original = candidate / "src"
    outside = tmp_path / "outside-source"
    original.rename(outside)
    original.symlink_to(outside, target_is_directory=True)

    with pytest.raises(RecoveryError, match="symlink parent in source: src/rareburden/"):
        _tree_inventory(candidate, commit, tree, _Commands(), "fixture_inventory")


@pytest.mark.parametrize("change", ["tracked", "staged", "untracked"])
def test_dirty_source_rejected_before_writing(candidate: Path, tmp_path: Path, change: str) -> None:
    if change == "untracked":
        (candidate / "untracked.txt").write_bytes(b"new")
    else:
        (candidate / "payload.txt").write_bytes(b"changed")
        if change == "staged":
            git(candidate, "add", "payload.txt")
    output = tmp_path / "rejected"
    with pytest.raises(RecoveryError, match="clean and committed"):
        qualify(candidate, output)
    assert not output.exists()


def test_identity_and_output_preconditions(candidate: Path, tmp_path: Path) -> None:
    with pytest.raises(RecoveryError, match="expected candidate"):
        qualify(candidate, tmp_path / "wrong", tree="0" * 40)
    with pytest.raises(RecoveryError, match="below ignored outputs"):
        qualify(candidate, candidate / "unexpected-output")
    with pytest.raises(RecoveryError, match="contain the source"):
        qualify(candidate, candidate)
    existing = tmp_path / "nonempty"
    existing.mkdir()
    (existing / "keep.txt").write_bytes(b"do not overwrite")
    with pytest.raises(RecoveryError, match="new or empty"):
        qualify(candidate, existing)
    assert (existing / "keep.txt").read_bytes() == b"do not overwrite"


def test_shallow_clone_and_non_git_source_rejected(candidate: Path, tmp_path: Path) -> None:
    shallow = tmp_path / "shallow"
    git(tmp_path, "clone", "--depth=1", candidate.as_uri(), str(shallow))
    with pytest.raises(RecoveryError, match="shallow"):
        qualify(shallow, tmp_path / "shallow-output")
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(RecoveryError, match="complete history"):
        qualify(plain, tmp_path / "plain-output")


def test_unavailable_git_is_reported(
    candidate: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing_git(*args, **kwargs):
        raise FileNotFoundError("fixture Git executable is unavailable")

    monkeypatch.setattr(subprocess, "run", missing_git)
    with pytest.raises(RecoveryError, match="git_version failed"):
        qualify(candidate, tmp_path / "no-git")
    assert not (tmp_path / "no-git").exists()


def test_unknown_gitlink_rejected(candidate: Path, tmp_path: Path) -> None:
    (candidate / "plugin").mkdir()
    git(candidate, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},plugin")
    commit_all(candidate)
    with pytest.raises(RecoveryError, match="unrecognized gitlink"):
        qualify(candidate, tmp_path / "unknown-gitlink")


def test_known_gitlink_records_metadata_without_payload(candidate: Path, tmp_path: Path) -> None:
    name, object_id = next(iter(KNOWN_GITLINKS.items()))
    (candidate / name).mkdir(parents=True)
    git(candidate, "update-index", "--add", "--cacheinfo", f"160000,{object_id},{name}")
    commit_all(candidate)
    receipt_path = qualify(candidate, tmp_path / "known-gitlink")
    receipt = validate_receipt(receipt_path)
    assert receipt["inventory"]["gitlinks"] == [
        {"path": name, "mode": "160000", "object": object_id}
    ]
    assert receipt["exclusions"]["gitlink_payloads"] == [name]
    assert all(item["gitlink_payload_recovered"] is False for item in receipt["restorations"])
    assert not any((candidate / name).iterdir())


def test_failed_programme_preserves_actual_failure(candidate: Path, tmp_path: Path) -> None:
    (candidate / "src" / "rareburden" / "__main__.py").write_bytes(b"raise SystemExit(7)\n")
    commit_all(candidate)
    output = tmp_path / "failed"
    with pytest.raises(RecoveryError, match="recovery failed"):
        qualify(candidate, output)
    receipt = json.loads((output / "receipt.json").read_bytes())
    assert receipt["outcome"] == "failed"
    assert receipt["claims"] == CLAIMS
    assert receipt["temporary_restorations_removed"] is True
    assert receipt["commands"][-1]["returncode"] == 7
    assert len(receipt["artifacts"]) == 2
    with pytest.raises(RecoveryError, match="not a passed"):
        validate_receipt(output / "receipt.json")


@pytest.mark.parametrize(
    "corruption",
    [
        "traversal",
        "symlink",
        "hardlink",
        "contiguous",
        "sparse",
        "changed",
        "missing",
        "extra",
        "foreign_commit",
        "huge_header",
    ],
)
def test_archive_rejects_unsafe_or_incomplete_inventory(
    candidate: Path, tmp_path: Path, corruption: str
) -> None:
    _, inventory, _ = _inspect_source(candidate, _Commands(), None, None)
    archive = tmp_path / "changed.tar.gz"
    headers = {"comment": inventory["candidate"]["commit"]}
    if corruption == "foreign_commit":
        headers["comment"] = "0" * 40
    if corruption == "huge_header":
        headers["oversized"] = "X" * 131072
    with tarfile.open(
        archive,
        mode="w:gz",
        format=tarfile.PAX_FORMAT,
        pax_headers=headers,
    ) as output:
        root = tarfile.TarInfo("source")
        root.type = tarfile.DIRTYPE
        root.mode = 0o755
        output.addfile(root)
        for item in inventory["files"]:
            if corruption == "missing" and item["path"] == "payload.txt":
                continue
            payload = (candidate / item["path"]).read_bytes()
            entry = tarfile.TarInfo(f"source/{item['path']}")
            entry.mode = 0o644
            entry.size = len(payload)
            if item["path"] == "payload.txt":
                if corruption == "traversal":
                    entry.name = "source/../../escape.txt"
                elif corruption == "symlink":
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = "../../escape.txt"
                elif corruption == "hardlink":
                    entry.type = tarfile.LNKTYPE
                    entry.linkname = "../../escape.txt"
                elif corruption == "contiguous":
                    entry.type = tarfile.CONTTYPE
                elif corruption == "sparse":
                    entry.type = tarfile.GNUTYPE_SPARSE
                elif corruption == "changed":
                    payload = b"X" * len(payload)
            output.addfile(entry, io.BytesIO(payload))
        if corruption == "extra":
            extra = tarfile.TarInfo("source/extra.txt")
            extra.size = 1
            extra.mode = 0o644
            output.addfile(extra, io.BytesIO(b"x"))
    with pytest.raises(RecoveryError):
        _extract_archive(archive, tmp_path / "restoration", inventory)
    assert not (tmp_path / "escape.txt").exists()


def test_executable_mode_is_preserved(candidate: Path, tmp_path: Path) -> None:
    executable = candidate / "run.sh"
    executable.write_bytes(b"#!/bin/sh\nexit 0\n")
    executable.chmod(0o755)
    git(candidate, "add", "run.sh")
    git(candidate, "update-index", "--chmod=+x", "run.sh")
    commit_all(candidate)
    receipt = validate_receipt(qualify(candidate, tmp_path / "executable"))
    assert receipt["environment"]["filesystem_executable_modes_checked"] is (os.name != "nt")
    if os.name != "nt":
        _, inventory, _ = _inspect_source(candidate, _Commands(), None, None)
        executable.chmod(0o644)
        with pytest.raises(RecoveryError, match="executable mode"):
            _verify_files(candidate, inventory, allow_git=True)


@pytest.mark.parametrize(
    "mutation",
    [
        "authority",
        "numeric_false",
        "independent",
        "missing_restore",
        "wrong_inventory",
        "missing_command",
        "unknown_gitlink",
    ],
)
def test_receipt_rejects_broken_bindings_or_authority(
    candidate: Path, tmp_path: Path, mutation: str
) -> None:
    receipt_path = qualify(candidate, tmp_path / "receipt-check")
    receipt = json.loads(receipt_path.read_bytes())
    if mutation == "authority":
        receipt["claims"]["release_authorized"] = True
    elif mutation == "numeric_false":
        receipt["claims"]["owner_acceptance"] = 0
    elif mutation == "independent":
        receipt["executed_by"]["independent"] = True
    elif mutation == "missing_restore":
        receipt["restorations"].pop()
    elif mutation == "wrong_inventory":
        receipt["restorations"][0]["inventory_sha256"] = "0" * 64
    elif mutation == "missing_command":
        receipt["commands"].pop()
    else:
        receipt["inventory"]["gitlinks"] = [{"path": "unknown", "mode": "160000", "object": None}]
    receipt_path.write_bytes((json.dumps(receipt) + "\n").encode())
    with pytest.raises(RecoveryError):
        validate_receipt(receipt_path)


def test_malformed_receipt_is_a_recovery_error(tmp_path: Path) -> None:
    path = tmp_path / "receipt.json"
    path.write_bytes(b"[]")
    with pytest.raises(RecoveryError):
        validate_receipt(path)
    path.write_bytes(b"not JSON")
    with pytest.raises(RecoveryError):
        validate_receipt(path)
