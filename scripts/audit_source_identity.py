"""Describe the source inspected by a repository audit without inventing execution."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


def inspect_source(root: Path) -> dict[str, object]:
    """Keep observed Git identity distinct from mutable worktree evidence bytes."""
    root = root.resolve()
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return {"kind": "git_unavailable", "commit": None, "tree": None, "clean": None}
    if top.returncode or Path(top.stdout.strip()).resolve() != root:
        if (root / ".git").exists():
            raise ValueError("cannot inspect the checkout's Git identity")
        return {"kind": "source_archive", "commit": None, "tree": None, "clean": None}

    def git(*arguments: str) -> str:
        try:
            return subprocess.run(
                ["git", *arguments],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        except subprocess.CalledProcessError as exc:
            raise ValueError("cannot inspect the checkout's Git identity") from exc

    commit, tree = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")
    if not all(re.fullmatch(r"[0-9a-f]{40}", value) for value in (commit, tree)):
        raise ValueError("checkout must have exact Git commit and tree identities")
    return {
        "kind": "git_checkout",
        "commit": commit,
        "tree": tree,
        "clean": not bool(git("status", "--porcelain=v1", "--untracked-files=all")),
    }
