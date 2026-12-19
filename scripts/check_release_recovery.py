#!/usr/bin/env python3
"""Execute a bounded, offline Git-bundle and source-archive recovery drill."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO

RECEIPT_TYPE = "repository_release_recovery_qualification"
SCOPE = "offline_repository_recovery"
CLAIMS = {
    "owner_acceptance": False,
    "independent_review": False,
    "production_authorized": False,
    "release_authorized": False,
}
KNOWN_GITLINKS = {
    ".agents/plugins/conductor": "6e8f9a860bcdd6a2c423473c12e745200688c633",
}
MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 20_000
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
OFFLINE_ENVIRONMENT = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_ALLOW_PROTOCOL": "file",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PIP_NO_INDEX": "1",
    "UV_OFFLINE": "1",
}


class RecoveryError(ValueError):
    """The requested recovery cannot be qualified."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RecoveryError(message)


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _descriptor(path: str, payload: bytes) -> dict[str, Any]:
    return {"path": path, "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}


def _environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    result = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result.update(OFFLINE_ENVIRONMENT)
    result.update(extra or {})
    return result


class _Commands:
    """Retain actual command output and timings without recording ambient secrets."""

    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []
        self.output: Path | None = None
        self.pending: dict[str, bytes] = {}

    def attach(self, output: Path) -> None:
        self.output = output
        (output / "commands").mkdir()
        for name, payload in self.pending.items():
            (output / name).write_bytes(payload)
        self.pending.clear()

    def run(
        self,
        label: str,
        argv: list[str],
        cwd: Path,
        *,
        extra_environment: dict[str, str] | None = None,
    ) -> bytes:
        command_id = f"{len(self.records) + 1:03d}-{label}"
        started = _now()
        clock = time.monotonic()
        failure: str | None = None
        try:
            result = subprocess.run(
                argv,
                cwd=cwd,
                env=_environment(extra_environment),
                capture_output=True,
                check=False,
                timeout=120,
            )
            stdout, stderr, returncode = result.stdout, result.stderr, result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            stdout = (exc.stdout or b"") if isinstance(exc, subprocess.TimeoutExpired) else b""
            stderr = (exc.stderr or b"") if isinstance(exc, subprocess.TimeoutExpired) else b""
            returncode = None
            failure = f"{type(exc).__name__}: {exc}"
        record = {
            "id": command_id,
            "label": label,
            "argv": argv,
            "cwd": str(cwd),
            "environment_overrides": dict(OFFLINE_ENVIRONMENT, **(extra_environment or {})),
            "started_at_utc": started,
            "finished_at_utc": _now(),
            "elapsed_seconds": time.monotonic() - clock,
            "returncode": returncode,
        }
        for stream_name, payload in (("stdout", stdout), ("stderr", stderr)):
            name = f"commands/{command_id}.{stream_name}.log"
            record[stream_name] = _descriptor(name, payload)
            if self.output is None:
                self.pending[name] = payload
            else:
                (self.output / name).write_bytes(payload)
        if failure:
            record["execution_error"] = failure
        self.records.append(record)
        _require(
            returncode == 0,
            f"{label} failed; exit={returncode}; {failure or stderr.decode(errors='replace')}",
        )
        return stdout


def _git(commands: _Commands, root: Path, label: str, *arguments: str) -> bytes:
    return commands.run(
        label,
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "-c",
            f"core.hooksPath={os.devnull}",
            "-c",
            "core.autocrlf=false",
            "-C",
            str(root),
            *arguments,
        ],
        root,
    )


def _safe_path(value: str) -> PurePosixPath:
    parts = value.split("/")
    reserved = {"con", "prn", "aux", "nul"} | {
        f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
    }
    _require(
        bool(value)
        and len(value) <= 4096
        and "\\" not in value
        and ":" not in value
        and all(
            part not in {"", ".", ".."}
            and part.casefold() != ".git"
            and part == part.rstrip(" .")
            and part.split(".")[0].casefold() not in reserved
            and all(ord(char) >= 32 and ord(char) != 127 for char in part)
            for part in parts
        ),
        f"unsafe or unsupported repository path: {value!r}",
    )
    return PurePosixPath(value)


def _directories(inventory: dict[str, Any]) -> set[str]:
    directories: set[str] = set()
    for item in inventory["files"] + inventory["gitlinks"]:
        path = _safe_path(item["path"])
        directories.update(str(parent) for parent in path.parents if str(parent) != ".")
    directories.update(item["path"] for item in inventory["gitlinks"])
    return directories


def _check_mode(path: Path, mode: str) -> None:
    observed = path.lstat().st_mode
    _require(stat.S_ISREG(observed), f"not a regular restored file: {path}")
    if os.name != "nt":
        _require(
            bool(observed & 0o111) == (mode == "100755"),
            f"executable mode differs: {path}",
        )


def _tree_inventory(
    root: Path, commit: str, tree: str, commands: _Commands, label: str
) -> dict[str, Any]:
    raw = _git(commands, root, label, "ls-tree", "-rlz", "--full-tree", commit)
    files: list[dict[str, Any]] = []
    gitlinks: list[dict[str, str]] = []
    total = 0
    for line in raw.split(b"\0"):
        if not line:
            continue
        metadata, encoded_path = line.split(b"\t", 1)
        mode, kind, object_id, length = metadata.decode("ascii").split()
        name = encoded_path.decode("utf-8")
        path = _safe_path(name)
        _require(bool(SHA1.fullmatch(object_id)), f"unsupported Git object: {name}")
        if mode == "160000":
            _require(
                kind == "commit" and KNOWN_GITLINKS.get(name) == object_id,
                f"unrecognized gitlink identity: {name}",
            )
            gitlinks.append({"path": name, "mode": mode, "object": object_id})
            continue
        _require(mode in {"100644", "100755"} and kind == "blob", f"unsupported Git mode: {name}")
        size = int(length)
        total += size
        _require(0 <= size <= MAX_BYTES and total <= MAX_BYTES, "tracked files exceed byte limit")
        _require(len(files) < MAX_FILES, "tracked file count exceeds limit")
        disk_path = root.joinpath(*path.parts)
        _require(
            not any(
                parent.is_symlink()
                for parent in disk_path.parents
                if parent != root and parent.is_relative_to(root)
            ),
            f"symlink parent in source: {name}",
        )
        _check_mode(disk_path, mode)
        payload = disk_path.read_bytes()
        identity = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
        _require(len(payload) == size and identity == object_id, f"Git blob bytes differ: {name}")
        files.append(
            {
                "path": name,
                "mode": mode,
                "git_blob": object_id,
                "bytes": size,
                "sha256": hashlib.sha256(payload).hexdigest(),
            }
        )
    _require(bool(files), "candidate contains no regular tracked files")
    inventory = {
        "schema_version": "1.0",
        "candidate": {"commit": commit, "tree": tree},
        "files": sorted(files, key=lambda item: item["path"]),
        "gitlinks": sorted(gitlinks, key=lambda item: item["path"]),
    }
    names = [item["path"] for item in files + gitlinks]
    names.extend(_directories(inventory))
    _require(
        len({name.casefold() for name in names}) == len(set(names)),
        "case-colliding inventory paths are unsupported",
    )
    return inventory


def _inspect_source(
    root: Path, commands: _Commands, expected_commit: str | None, expected_tree: str | None
) -> tuple[dict[str, str], dict[str, Any], str]:
    _require((root / ".git").exists(), "a Git checkout with complete history is required")
    git_version = _git(commands, root, "git_version", "--version").decode().strip()
    top = _git(commands, root, "source_root", "rev-parse", "--show-toplevel").decode().strip()
    _require(Path(top).resolve() == root, "--root must be the repository top level")
    shallow = _git(commands, root, "source_history", "rev-parse", "--is-shallow-repository")
    _require(shallow.strip() == b"false", "shallow history cannot qualify recovery")
    object_format = _git(
        commands, root, "source_object_format", "rev-parse", "--show-object-format"
    )
    _require(
        object_format.strip() == b"sha1", "only the repository SHA-1 Git identity is supported"
    )
    alternate_path = (
        _git(
            commands,
            root,
            "source_alternates",
            "rev-parse",
            "--git-path",
            "objects/info/alternates",
        )
        .decode()
        .strip()
    )
    alternates = root / alternate_path
    _require(
        not alternates.exists() or not alternates.read_bytes().strip(),
        "alternate Git object stores cannot qualify a self-contained backup",
    )
    status = _git(
        commands,
        root,
        "source_status",
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
        "--ignore-submodules=none",
    )
    _require(not status.strip(), "source must be clean and committed, including untracked files")
    commit = _git(commands, root, "source_commit", "rev-parse", "HEAD^{commit}").decode().strip()
    tree = _git(commands, root, "source_tree", "rev-parse", "HEAD^{tree}").decode().strip()
    _require(bool(SHA1.fullmatch(commit)) and bool(SHA1.fullmatch(tree)), "invalid Git identity")
    _require(expected_commit in {None, commit}, "source commit differs from expected candidate")
    _require(expected_tree in {None, tree}, "source tree differs from expected candidate")
    counts = _git(commands, root, "source_object_size", "count-objects", "-v").decode()
    sizes = dict(line.split(": ", 1) for line in counts.splitlines())
    _require(
        (int(sizes["size"]) + int(sizes["size-pack"])) * 1024 <= MAX_BYTES,
        "Git object store exceeds the bounded recovery size",
    )
    candidate = {"commit": commit, "tree": tree}
    inventory = _tree_inventory(root, commit, tree, commands, "source_inventory")
    return candidate, inventory, git_version


def _prepare_output(
    root: Path, output: Path, inventory: dict[str, Any], commands: _Commands
) -> Path:
    _require(not output.is_symlink(), "output cannot be a symlink")
    output = output.resolve()
    _require(output != root and output not in root.parents, "output cannot contain the source")
    _require(
        not output.exists() or (output.is_dir() and not any(output.iterdir())),
        "output must be new or empty",
    )
    if output.is_relative_to(root):
        relative = output.relative_to(root)
        _require(
            relative.parts[0] == "outputs" and len(relative.parts) > 1,
            "in-repository output must be below ignored outputs/",
        )
        for item in inventory["files"] + inventory["gitlinks"]:
            tracked = root / item["path"]
            _require(
                tracked != output
                and not tracked.is_relative_to(output)
                and not output.is_relative_to(tracked),
                "output collides with tracked content",
            )
        _git(
            commands,
            root,
            "output_ignored",
            "check-ignore",
            "--no-index",
            "--quiet",
            relative.as_posix(),
        )
    output.mkdir(parents=True, exist_ok=True)
    commands.attach(output)
    return output


def _verify_files(root: Path, inventory: dict[str, Any], *, allow_git: bool = False) -> None:
    expected = {item["path"]: item for item in inventory["files"]}
    directories = _directories(inventory)
    observed: set[str] = set()
    for current, subdirs, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        if current_path == root and allow_git and ".git" in subdirs:
            subdirs.remove(".git")
        for name in subdirs:
            path = current_path / name
            relative = path.relative_to(root).as_posix()
            _require(
                not path.is_symlink() and relative in directories,
                f"unexpected directory: {relative}",
            )
        for name in files:
            path = current_path / name
            relative = path.relative_to(root).as_posix()
            _require(relative in expected, f"unexpected restored file: {relative}")
            item = expected[relative]
            _check_mode(path, item["mode"])
            _require(
                path.stat().st_size == item["bytes"] and _sha256(path) == item["sha256"],
                f"restored bytes differ: {relative}",
            )
            observed.add(relative)
    _require(observed == set(expected), "restored tracked inventory is incomplete")
    for item in inventory["gitlinks"]:
        path = root / item["path"]
        _require(
            path.is_dir() and not path.is_symlink() and not any(path.iterdir()),
            f"gitlink must be present only as an empty directory: {item['path']}",
        )


class _BoundedArchiveReader:
    """Bound decompression, including tar headers that precede member checks."""

    def __init__(self, source: BinaryIO, maximum: int) -> None:
        self.source = source
        self.remaining = maximum

    def read(self, size: int = -1) -> bytes:
        count = self.remaining + 1 if size < 0 else min(size, self.remaining + 1)
        payload = self.source.read(count)
        self.remaining -= len(payload)
        _require(self.remaining >= 0, "source archive expansion exceeds the inventory budget")
        return payload


def _extract_archive(archive: Path, destination: Path, inventory: dict[str, Any]) -> Path:
    """Extract only exact expected regular files; never call extract/extractall."""
    _require(archive.stat().st_size <= MAX_BYTES, "source archive exceeds byte limit")
    expected = {item["path"]: item for item in inventory["files"]}
    directories = _directories(inventory)
    seen: set[str] = set()
    restored = destination / "source"
    destination.mkdir()
    # Allow ordinary tar/PAX headers and padding, but cap expansion before the
    # parser allocates space for an oversized extended header.
    budget = sum(item["bytes"] for item in expected.values())
    budget += (len(expected) + len(directories) + 2) * 8192 + 10240
    with (
        gzip.open(archive, "rb") as compressed,
        tarfile.open(fileobj=_BoundedArchiveReader(compressed, budget), mode="r|") as stream,
    ):
        _require(
            stream.pax_headers.get("comment") == inventory["candidate"]["commit"],
            "source archive commit marker differs",
        )
        for member in stream:
            _require(
                len(seen) <= len(expected) + len(directories),
                "archive member count exceeds inventory",
            )
            name = member.name.rstrip("/") if member.isdir() else member.name
            path = _safe_path(name)
            _require(path.parts[0] == "source", "source archive has an unexpected prefix")
            _require(name not in seen, "duplicate archive member")
            seen.add(name)
            relative = "/".join(path.parts[1:])
            target = destination.joinpath(*path.parts)
            _require(not member.mode & ~0o777, "archive has unsupported permission bits")
            if member.isdir():
                _require(
                    not relative or relative in directories,
                    f"unexpected archive directory: {relative}",
                )
                target.mkdir(parents=True, exist_ok=True)
                continue
            _require(
                member.type in {tarfile.REGTYPE, tarfile.AREGTYPE}
                and member.sparse is None
                and relative in expected,
                f"unexpected archive entry: {name}",
            )
            item = expected[relative]
            _require(
                member.size == item["bytes"]
                and bool(member.mode & 0o111) == (item["mode"] == "100755"),
                f"archive size or mode differs: {relative}",
            )
            target.parent.mkdir(parents=True, exist_ok=True)
            source = stream.extractfile(member)
            _require(source is not None, f"archive lacks file payload: {relative}")
            with source, target.open("xb") as output:
                remaining = item["bytes"]
                while remaining:
                    data = source.read(min(remaining, 1024 * 1024))
                    _require(bool(data), f"truncated archive file: {relative}")
                    output.write(data)
                    remaining -= len(data)
                _require(not source.read(1), f"oversized archive file: {relative}")
            target.chmod(0o755 if item["mode"] == "100755" else 0o644)
        required = {"source"} | {f"source/{name}" for name in expected}
        required.update(f"source/{item['path']}" for item in inventory["gitlinks"])
        _require(required <= seen, "source archive inventory is incomplete")
    _verify_files(restored, inventory)
    return restored


def _programme(root: Path, commands: _Commands, label: str) -> str:
    raw = commands.run(
        label,
        [sys.executable, "-m", "rareburden", "validate-programme", "--root", str(root), "--json"],
        root,
        extra_environment={"PYTHONPATH": str(root / "src")},
    )
    report = json.loads(raw)
    _require(
        isinstance(report, dict) and set(report) == {"catalog", "roadmap", "landscape"},
        "offline programme validation did not return all three programme reports",
    )
    _require(
        all(isinstance(value, dict) and value for value in report.values()),
        "empty programme report",
    )
    return commands.records[-1]["id"]


def _retain_artifact(source: Path, output: Path, role: str) -> dict[str, Any]:
    destination = output / source.name
    with source.open("rb") as reader, destination.open("xb") as writer:
        shutil.copyfileobj(reader, writer)
    _require(_sha256(source) == _sha256(destination), f"retained {role} bytes differ")
    return {
        "role": role,
        "path": source.name,
        "sha256": _sha256(destination),
        "bytes": destination.stat().st_size,
    }


def qualify(
    root: Path, output: Path, *, commit: str | None = None, tree: str | None = None
) -> Path:
    """Execute the drill; preserve a failed receipt for failures after preflight."""
    started = time.monotonic()
    root = root.resolve()
    commands = _Commands()
    try:
        candidate, inventory, git_version = _inspect_source(root, commands, commit, tree)
        output = _prepare_output(root, output, inventory, commands)
    except (OSError, subprocess.SubprocessError, UnicodeError, KeyError) as exc:
        raise RecoveryError(f"recovery preflight failed: {exc}") from exc
    inventory_bytes = _json_bytes(inventory)
    (output / "inventory.json").write_bytes(inventory_bytes)
    receipt: dict[str, Any] = {
        "schema_version": "1.0",
        "record_type": RECEIPT_TYPE,
        "scope": SCOPE,
        "executed_by": {"kind": "agent", "independent": False},
        "candidate": candidate,
        "outcome": "failed",
        "claims": dict(CLAIMS),
        "started_at_utc": commands.records[0]["started_at_utc"],
        "source": {"clean": True, "shallow": False, "alternate_object_store": False},
        "environment": {
            "python_executable": sys.executable,
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "git_version": git_version,
            "network_acquisition": False,
            "filesystem_executable_modes_checked": os.name != "nt",
        },
        "inventory": {
            **_descriptor("inventory.json", inventory_bytes),
            "file_count": len(inventory["files"]),
            "tracked_bytes": sum(item["bytes"] for item in inventory["files"]),
            "gitlinks": inventory["gitlinks"],
        },
        "exclusions": {
            "gitlink_payloads": [item["path"] for item in inventory["gitlinks"]],
            "untracked_and_ignored_files": True,
            "secrets_and_credentials": True,
            "controlled_data": True,
            "deployed_services": True,
        },
        "artifacts": [],
        "restorations": [],
        "commands": commands.records,
        "temporary_restorations_removed": False,
    }
    error: Exception | None = None
    try:
        with tempfile.TemporaryDirectory(prefix="rareburden-recovery-") as temporary:
            work = Path(temporary)
            bundle = work / "candidate.bundle"
            archive = work / "source.tar.gz"
            _git(commands, root, "bundle_create", "bundle", "create", str(bundle), "HEAD")
            _require(bundle.stat().st_size <= MAX_BYTES, "Git bundle exceeds byte limit")
            _git(commands, root, "bundle_verify", "bundle", "verify", str(bundle))
            receipt["artifacts"].append(_retain_artifact(bundle, output, "git_bundle"))
            _git(
                commands,
                root,
                "archive_create",
                "archive",
                "--format=tar.gz",
                "--prefix=source/",
                f"--output={archive}",
                candidate["commit"],
            )
            _require(archive.stat().st_size <= MAX_BYTES, "source archive exceeds byte limit")
            receipt["artifacts"].append(_retain_artifact(archive, output, "source_archive"))
            clone = work / "git-restored"
            _git(
                commands,
                work,
                "bundle_clone",
                "clone",
                "--no-checkout",
                "--no-recurse-submodules",
                "--no-hardlinks",
                "--template=",
                str(bundle),
                str(clone),
            )
            _git(commands, clone, "bundle_checkout", "checkout", "--detach", candidate["commit"])
            restored_tree = (
                _git(commands, clone, "bundle_tree", "rev-parse", "HEAD^{tree}").decode().strip()
            )
            _require(restored_tree == candidate["tree"], "restored Git tree differs")
            restored_inventory = _tree_inventory(
                clone, candidate["commit"], restored_tree, commands, "bundle_inventory"
            )
            _require(restored_inventory == inventory, "restored Git inventory differs")
            _verify_files(clone, inventory, allow_git=True)
            extracted = _extract_archive(archive, work / "archive-restored", inventory)
            for kind, location in (("git_bundle", clone), ("source_archive", extracted)):
                command_id = _programme(location, commands, f"{kind}_programme")
                _verify_files(location, inventory, allow_git=kind == "git_bundle")
                receipt["restorations"].append(
                    {
                        "kind": kind,
                        "candidate": dict(candidate),
                        "inventory_sha256": receipt["inventory"]["sha256"],
                        "file_count": receipt["inventory"]["file_count"],
                        "tracked_bytes": receipt["inventory"]["tracked_bytes"],
                        "inventory_verified": True,
                        "gitlink_metadata_verified": True,
                        "gitlink_payload_recovered": False,
                        "programme": {"outcome": "passed", "command_id": command_id},
                    }
                )
            final_commit = _git(commands, root, "source_final_commit", "rev-parse", "HEAD^{commit}")
            _require(
                final_commit.decode().strip() == candidate["commit"],
                "source HEAD changed during drill",
            )
            final_status = _git(
                commands,
                root,
                "source_final_status",
                "status",
                "--porcelain=v1",
                "--untracked-files=all",
                "--ignore-submodules=none",
            )
            _require(not final_status.strip(), "source changed during recovery")
            _require(
                _tree_inventory(
                    root, candidate["commit"], candidate["tree"], commands, "source_final_inventory"
                )
                == inventory,
                "source bytes changed during recovery",
            )
        receipt["temporary_restorations_removed"] = True
        receipt["outcome"] = "passed"
    except (
        RecoveryError,
        OSError,
        subprocess.SubprocessError,
        ValueError,
        tarfile.TarError,
    ) as exc:
        error = exc
        receipt["failure"] = f"{type(exc).__name__}: {exc}"
        receipt["temporary_restorations_removed"] = "work" in locals() and not work.exists()
    receipt["finished_at_utc"] = _now()
    receipt["elapsed_seconds"] = time.monotonic() - started
    if error is None:
        try:
            _validate_record(receipt, expected_commit=commit, expected_tree=tree)
        except RecoveryError as exc:
            error = exc
            receipt["outcome"] = "failed"
            receipt["failure"] = f"receipt validation failed: {exc}"
    receipt_path = output / "receipt.json"
    receipt_path.write_bytes(_json_bytes(receipt))
    if error is not None:
        raise RecoveryError(
            f"recovery failed; evidence retained at {receipt_path}: {error}"
        ) from error
    return receipt_path


def _timestamp(value: Any) -> datetime:
    _require(isinstance(value, str), "receipt timestamp is missing")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    _require(result.tzinfo is not None, "receipt timestamps must include a timezone")
    return result


def _hash_descriptor(value: Any, path: str) -> None:
    _require(isinstance(value, dict), f"missing artifact descriptor: {path}")
    _require(
        value.get("path") == path
        and isinstance(value.get("sha256"), str)
        and bool(SHA256.fullmatch(value["sha256"]))
        and type(value.get("bytes")) is int
        and value["bytes"] >= 0,
        f"invalid artifact descriptor: {path}",
    )


def _validate_record(
    receipt: Any, *, expected_commit: str | None = None, expected_tree: str | None = None
) -> dict[str, Any]:
    try:
        _require(isinstance(receipt, dict), "recovery receipt must be an object")
        _require(
            receipt["schema_version"] == "1.0"
            and receipt["record_type"] == RECEIPT_TYPE
            and receipt["scope"] == SCOPE
            and receipt["outcome"] == "passed",
            "receipt is not a passed repository recovery qualification",
        )
        executor = receipt["executed_by"]
        _require(
            set(executor) == {"kind", "independent"}
            and executor["kind"] == "agent"
            and executor["independent"] is False,
            "recovery execution must be labelled as non-independent agent evidence",
        )
        claims = receipt["claims"]
        _require(
            set(claims) == set(CLAIMS) and all(value is False for value in claims.values()),
            "recovery cannot grant authority",
        )
        candidate = receipt["candidate"]
        _require(
            set(candidate) == {"commit", "tree"}
            and all(
                isinstance(candidate[key], str) and SHA1.fullmatch(candidate[key])
                for key in candidate
            ),
            "receipt has no exact Git candidate identity",
        )
        _require(expected_commit in {None, candidate["commit"]}, "receipt candidate commit differs")
        _require(expected_tree in {None, candidate["tree"]}, "receipt candidate tree differs")
        _require(
            receipt["source"].get("clean") is True
            and receipt["source"].get("shallow") is False
            and receipt["source"].get("alternate_object_store") is False,
            "receipt source was not a clean, complete, self-contained checkout",
        )
        _require(
            receipt["environment"].get("network_acquisition") is False
            and receipt["temporary_restorations_removed"] is True,
            "recovery must be offline and temporary restorations must be removed",
        )
        _require(
            _timestamp(receipt["finished_at_utc"]) >= _timestamp(receipt["started_at_utc"]),
            "receipt finish precedes its start",
        )
        _require(
            type(receipt["elapsed_seconds"]) in {int, float} and receipt["elapsed_seconds"] >= 0,
            "receipt has no actual elapsed duration",
        )
        inventory = receipt["inventory"]
        _hash_descriptor(inventory, "inventory.json")
        _require(
            type(inventory["file_count"]) is int
            and 0 < inventory["file_count"] <= MAX_FILES
            and type(inventory["tracked_bytes"]) is int
            and 0 <= inventory["tracked_bytes"] <= MAX_BYTES,
            "invalid inventory counts",
        )
        links = inventory["gitlinks"]
        _require(isinstance(links, list), "missing gitlink inventory")
        _require(
            len({item["path"] for item in links}) == len(links)
            and all(
                set(item) == {"path", "mode", "object"}
                and item["path"] in KNOWN_GITLINKS
                and item["mode"] == "160000"
                and item["object"] == KNOWN_GITLINKS[item["path"]]
                for item in links
            ),
            "receipt has an unrecognized gitlink",
        )
        _require(
            receipt["exclusions"]["gitlink_payloads"] == [item["path"] for item in links]
            and all(
                receipt["exclusions"].get(key) is True
                for key in (
                    "untracked_and_ignored_files",
                    "secrets_and_credentials",
                    "controlled_data",
                    "deployed_services",
                )
            ),
            "recovery scope exclusions are incomplete",
        )
        commands: dict[str, dict[str, Any]] = {}
        for index, command in enumerate(receipt["commands"], start=1):
            identity = command["id"]
            label = command["label"]
            _require(
                isinstance(label, str)
                and re.fullmatch(r"[a-z_]+", label)
                and identity == f"{index:03d}-{label}"
                and identity not in commands,
                "invalid or duplicate command identity",
            )
            _require(
                type(command["returncode"]) is int and command["returncode"] == 0,
                "a recovery command did not pass",
            )
            _require(
                isinstance(command["argv"], list)
                and command["argv"]
                and all(isinstance(item, str) for item in command["argv"])
                and isinstance(command["cwd"], str)
                and command["cwd"],
                "command invocation is missing",
            )
            _require(
                type(command["elapsed_seconds"]) in {int, float}
                and command["elapsed_seconds"] >= 0
                and _timestamp(command["finished_at_utc"]) >= _timestamp(command["started_at_utc"]),
                "invalid command timing",
            )
            for stream in ("stdout", "stderr"):
                _hash_descriptor(command[stream], f"commands/{identity}.{stream}.log")
            commands[identity] = command
        required = {
            "bundle_create",
            "bundle_verify",
            "archive_create",
            "bundle_clone",
            "bundle_checkout",
            "bundle_tree",
            "bundle_inventory",
            "source_final_status",
            "source_final_commit",
            "source_final_inventory",
            "git_bundle_programme",
            "source_archive_programme",
        }
        _require(
            required <= {item["label"] for item in commands.values()},
            "required recovery commands are missing",
        )
        artifacts = {item["role"]: item for item in receipt["artifacts"]}
        _require(
            len(receipt["artifacts"]) == 2 and set(artifacts) == {"git_bundle", "source_archive"},
            "recovery archives are missing",
        )
        for role, name in (("git_bundle", "candidate.bundle"), ("source_archive", "source.tar.gz")):
            _hash_descriptor(artifacts[role], name)
            _require(0 < artifacts[role]["bytes"] <= MAX_BYTES, "invalid recovery archive size")
        restorations = {item["kind"]: item for item in receipt["restorations"]}
        _require(
            len(receipt["restorations"]) == 2 and set(restorations) == set(artifacts),
            "both restoration results are required",
        )
        for kind, restored in restorations.items():
            _require(
                restored["candidate"] == candidate
                and restored["inventory_sha256"] == inventory["sha256"]
                and restored["file_count"] == inventory["file_count"]
                and restored["tracked_bytes"] == inventory["tracked_bytes"]
                and restored["inventory_verified"] is True
                and restored["gitlink_metadata_verified"] is True
                and restored["gitlink_payload_recovered"] is False,
                "restoration does not bind the complete candidate inventory",
            )
            programme = restored["programme"]
            command = commands[programme["command_id"]]
            _require(
                programme["outcome"] == "passed"
                and command["label"] == f"{kind}_programme"
                and command["argv"][1:5] == ["-m", "rareburden", "validate-programme", "--root"]
                and command["argv"][-1] == "--json",
                "restoration lacks an actual offline programme command",
            )
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        if isinstance(exc, RecoveryError):
            raise
        raise RecoveryError(f"malformed recovery receipt: {exc}") from exc
    return receipt


def validate_receipt(
    path: Path, *, expected_commit: str | None = None, expected_tree: str | None = None
) -> dict[str, Any]:
    """Check a receipt's internal bindings, not execution or release authorization.

    A consumer must pin the exact bytes of an actually observed receipt. Archives
    and command logs are retained alongside the original receipt for inspection;
    they need not be copied into the repository with a SHA-pinned receipt.
    """
    try:
        receipt = json.loads(path.read_bytes())
    except (OSError, UnicodeError, ValueError) as exc:
        raise RecoveryError(f"cannot read recovery receipt: {exc}") from exc
    return _validate_record(receipt, expected_commit=expected_commit, expected_tree=expected_tree)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", "--output-dir", dest="output", type=Path, required=True)
    parser.add_argument("--commit")
    parser.add_argument("--tree")
    args = parser.parse_args(argv)
    try:
        receipt = qualify(args.root, args.output, commit=args.commit, tree=args.tree)
    except RecoveryError as exc:
        print(f"release recovery: {exc}", file=sys.stderr)
        return 1
    print(f"Repository recovery evidence: {receipt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
