from __future__ import annotations

import json
from pathlib import Path

from scripts.build_track010_post_dependency_candidate import build
from scripts.check_track010_post_dependency_candidate import (
    BUILD_INPUTS,
    COMPATIBILITY,
    MANIFEST,
    RELOCATIONS,
    SOURCE_COMMIT,
    SOURCE_TREE,
)

ROOT = Path(__file__).parents[1]


def test_checked_in_post_dependency_candidate_regenerates_byte_for_byte(tmp_path: Path) -> None:
    for relative in BUILD_INPUTS:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / RELOCATIONS.get(relative, relative)).read_bytes())
    build(
        root=tmp_path,
        source_commit=SOURCE_COMMIT,
        source_tree=SOURCE_TREE,
        manifest=MANIFEST,
        compatibility=COMPATIBILITY,
    )
    assert (tmp_path / MANIFEST).read_bytes() == (ROOT / MANIFEST).read_bytes()
    assert (tmp_path / COMPATIBILITY).read_bytes() == (ROOT / COMPATIBILITY).read_bytes()


def test_post_dependency_candidate_preserves_every_authority_gate() -> None:
    document = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    claims = document["claims"]
    assert claims.pop("track_009_dependency_satisfied") is True
    assert set(claims.values()) == {False}
    assert document["candidate_status"] == ("prepared_bounded_post_dependency_not_alpha_not_frozen")
    assert document["candidate_interface"] == "corrected-provisional-pre-alpha"
