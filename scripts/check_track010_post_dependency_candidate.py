#!/usr/bin/env python3
"""Validate the versioned Track 010 bounded dependency renewal.

The August records remain immutable historical evidence. Current applicability
requires the owner's exact December decision, current inputs, fresh synthetic
reproduction and the approved proposal bytes; historical locks never substitute
for the current checkout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

from rareburden.burden_assurance import run_bounded_synthetic_analysis
from rareburden.ledger import load_ledger
from rareburden.schema import load_mapping

try:
    from scripts.build_track010_post_dependency_candidate import (
        ANALYSIS_SPEC,
        CLI,
        ENGINE_RECEIPT,
        LOCKFILE,
        MODEL,
        QUALITY_DISPOSITION,
        REFERENCE,
        RESULT_SCHEMA,
        TRACK003_PROFILE,
        TRACK009_COMPLETION,
        TRACK009_FREEZE,
        build,
    )
    from scripts.check_dependency_maintenance_qualification import (
        APPROVAL,
        APPROVAL_SHA256,
        CURRENT_COMMIT,
        CURRENT_TREE,
        ApprovalError,
    )
    from scripts.check_dependency_maintenance_qualification import validate as validate_approval
    from scripts.check_track009_bounded_synthetic_receipt import Track009SyntheticReceiptError
    from scripts.check_track009_bounded_synthetic_receipt import validate as validate_track009
except ModuleNotFoundError:  # Direct execution places scripts/ on sys.path.
    from build_track010_post_dependency_candidate import (  # type: ignore[no-redef]
        ANALYSIS_SPEC,
        CLI,
        ENGINE_RECEIPT,
        LOCKFILE,
        MODEL,
        QUALITY_DISPOSITION,
        REFERENCE,
        RESULT_SCHEMA,
        TRACK003_PROFILE,
        TRACK009_COMPLETION,
        TRACK009_FREEZE,
        build,
    )
    from check_dependency_maintenance_qualification import (  # type: ignore[no-redef]
        APPROVAL,
        APPROVAL_SHA256,
        CURRENT_COMMIT,
        CURRENT_TREE,
        ApprovalError,
    )
    from check_dependency_maintenance_qualification import (
        validate as validate_approval,  # type: ignore[no-redef]
    )
    from check_track009_bounded_synthetic_receipt import (  # type: ignore[no-redef]
        Track009SyntheticReceiptError,
    )
    from check_track009_bounded_synthetic_receipt import (
        validate as validate_track009,  # type: ignore[no-redef]
    )

ROOT = Path(__file__).parents[1]
<<<<<<< HEAD
CURRENT_VERSION = "2026-12-27"
SOURCE_COMMIT = "a2db567afc1e1d6b645d92b2fbd981099b4342b0"
SOURCE_TREE = "c378495747999dbfabe913b3b009786d60e55665"
MANIFEST = Path("manifests/burden/track-010-maintenance-proposed-2026-12-27.json")
MANIFEST_SHA256 = "2bf569f282d5cfecc62860ebd9826b873717b924004bb71221bf6fb9ded7b98a"
COMPATIBILITY = Path(
=======
PARENT_VERSION = "2026-12-27"
SOURCE_COMMIT = CURRENT_COMMIT
SOURCE_TREE = CURRENT_TREE
MANIFEST = Path("manifests/burden/track-010-maintenance-candidate-2026-12-27.json")
MANIFEST_SHA256 = "3dafd3f8d38029c663679aeecd4d6a0540dd05a14ed802a1706c7e1c532c640b"
COMPATIBILITY = Path("manifests/burden/track-010-maintenance-compatibility-2026-12-27.json")
COMPATIBILITY_SHA256 = "5552cab4334b9533ea1369ea10e8046a99a818888819ee6579c03ef3cb01c78e"
PARENT_MANIFEST = Path("manifests/burden/track-010-maintenance-proposed-2026-12-27.json")
PARENT_MANIFEST_SHA256 = "2bf569f282d5cfecc62860ebd9826b873717b924004bb71221bf6fb9ded7b98a"
PARENT_COMPATIBILITY = Path(
>>>>>>> origin/main
    "manifests/burden/track-010-maintenance-proposed-compatibility-2026-12-27.json"
)
PARENT_COMPATIBILITY_SHA256 = "e6585401c0bb717e189282a6e0b5941039f7096aae6018f293a3f73e8c742a1e"
RENEWED_ENGINE_RECEIPT = Path(
    "manifests/burden/track-010-bounded-synthetic-receipt-2026-12-27.json"
)
ENGINE_RECEIPT_SHA256 = "b8ce55c59fecfc973015d9830fd536dfa0a447701992e162b11e6d9e32053d35"
RENEWAL = Path("docs/track-010-bounded-dependency-renewal-2026-12-27.json")
RENEWAL_SHA256 = "43e0e506d0d69b04074c3230a0e6e192df436a0aa10a39f7f2bebfa51b42c1c9"
TRACK009_CURRENT_RECEIPT = Path("docs/track-009-bounded-synthetic-technical-receipt-2026-12-27.yml")
TRACK009_CURRENT_RECEIPT_SHA256 = "ecd96cfa3ab75f51cc6c07a8c77ef261179f2674ec1471729efebda8af744ee1"
SYNTHETIC_LEDGER = Path("examples/ledger/public-foundation-synthetic.yml")
LEDGER_SCHEMA = Path("schemas/parameter-ledger.schema.json")
SOURCE_BINDINGS = Path("manifests/ledger/track-009-source-release-bindings-2026-08-16.json")
CREATED_AT = "2026-12-27T00:00:00Z"
RELOCATIONS = {ENGINE_RECEIPT: RENEWED_ENGINE_RECEIPT}
BUILD_INPUTS = [
    ENGINE_RECEIPT,
    ANALYSIS_SPEC,
    TRACK009_FREEZE,
    TRACK009_COMPLETION,
    TRACK003_PROFILE,
    REFERENCE,
    RESULT_SCHEMA,
    MODEL,
    CLI,
    QUALITY_DISPOSITION,
    LOCKFILE,
]
EXPECTED_FALSE_CLAIMS = {
    "scientific_approval",
    "engineering_approval",
    "patient_community_approval",
    "independent_review",
    "public_aggregate_execution",
    "empirical_or_production_activation",
    "track_003_eligible",
    "alpha_interface_frozen",
    "public_readiness",
    "publication_authority",
    "release_authority",
    "track_complete",
}


class Track010PostDependencyError(ValueError):
    """The corrected candidate escaped its bounded authority."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_tree(root: Path, commit: str) -> str:
    git_root = root if (root / ".git").exists() else ROOT
    return subprocess.run(
        ["git", "rev-parse", f"{commit}^{{tree}}"],
        cwd=git_root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise Track010PostDependencyError(f"expected object in {path}")
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise Track010PostDependencyError(f"expected mapping in {path}")
    return value


def _validate_renewal(root: Path, approval: dict[str, Any]) -> None:
    if _sha256(root / RENEWAL) != RENEWAL_SHA256:
        raise Track010PostDependencyError("versioned Track 010 renewal hash drift")
    renewal = _load_json(root / RENEWAL)
    if (
        renewal.get("schema_version") != "1.0.0"
        or renewal.get("record_type") != "bounded_dependency_technical_renewal"
        or renewal.get("track") != "010-public-burden-engine"
        or renewal.get("candidate_version") != PARENT_VERSION
        or renewal.get("source") != approval["source"]
    ):
        raise Track010PostDependencyError("unsupported Track 010 renewal version or source")
    if (
        renewal.get("owner_decision")
        != {
            "path": APPROVAL.as_posix(),
            "sha256": APPROVAL_SHA256,
        }
        or renewal.get("authority") != approval["authority"]
    ):
        raise Track010PostDependencyError("Track 010 renewal owner authority drift")
    expected_relocations = [
        {
            "proposal_path": ENGINE_RECEIPT.as_posix(),
            "path": RENEWED_ENGINE_RECEIPT.as_posix(),
            "sha256": ENGINE_RECEIPT_SHA256,
        }
    ]
    if renewal.get("artifact_relocations") != expected_relocations:
        raise Track010PostDependencyError("Track 010 logical artifact relocation drift")
    if renewal.get("artifacts") != {
        "candidate_manifest": {
            "path": PARENT_MANIFEST.as_posix(),
            "sha256": PARENT_MANIFEST_SHA256,
        },
        "compatibility_receipt": {
            "path": PARENT_COMPATIBILITY.as_posix(),
            "sha256": PARENT_COMPATIBILITY_SHA256,
        },
        "engine_receipt": {
            "path": RENEWED_ENGINE_RECEIPT.as_posix(),
            "sha256": ENGINE_RECEIPT_SHA256,
        },
    } or renewal.get("track_009_current_qualification") != {
        "path": TRACK009_CURRENT_RECEIPT.as_posix(),
        "sha256": TRACK009_CURRENT_RECEIPT_SHA256,
    }:
        raise Track010PostDependencyError("Track 010 current artifact binding drift")
    if _sha256(root / TRACK009_CURRENT_RECEIPT) != TRACK009_CURRENT_RECEIPT_SHA256:
        raise Track010PostDependencyError("current Track 009 qualification receipt drift")
    try:
        _verify_bound_artifacts(
            root,
            {row["path"]: row for row in renewal["historical_records"]},
            relocate_engine=False,
        )
    except Track010PostDependencyError as exc:
        raise Track010PostDependencyError(f"historical Track 010 record drift: {exc}") from exc


def _verify_bound_artifacts(
    root: Path, document: dict[str, Any], *, relocate_engine: bool = True
) -> None:
    for field, artifact in document.items():
        if not isinstance(artifact, dict) or not {"path", "sha256"} <= artifact.keys():
            continue
        logical = Path(artifact["path"])
        physical = RELOCATIONS.get(logical, logical) if relocate_engine else logical
        resolved = (root / physical).resolve()
        if logical.is_absolute() or not resolved.is_relative_to(root.resolve()):
            raise Track010PostDependencyError(f"candidate artifact path escapes root: {field}")
        if _sha256(resolved) != artifact["sha256"]:
            raise Track010PostDependencyError(f"candidate artifact hash drift: {field}")


def _verify_regeneration(root: Path) -> None:
    runs: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="track010-post-dependency-") as temporary:
        temporary_root = Path(temporary)
        for index in range(2):
            run_root = temporary_root / f"run-{index + 1}"
            runs.append(run_root)
            for relative in BUILD_INPUTS:
                target = run_root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                # The proposal generator used this logical engine filename in
                # its isolated root. Only disposable replay roots reproduce it;
                # the historical repository receipt is never overwritten.
                shutil.copy2(root / RELOCATIONS.get(relative, relative), target)
            build(
                root=run_root,
                source_commit=SOURCE_COMMIT,
                source_tree=SOURCE_TREE,
                manifest=MANIFEST,
                compatibility=COMPATIBILITY,
            )
        for relative in (MANIFEST, COMPATIBILITY):
            first = (runs[0] / relative).read_bytes()
            if first != (runs[1] / relative).read_bytes():
                raise Track010PostDependencyError(f"nondeterministic drift: {relative}")
            if first != (root / relative).read_bytes():
                raise Track010PostDependencyError(f"checked-in regeneration drift: {relative}")


def _verify_engine_reproduction(root: Path) -> None:
    expected = _load_json(root / RENEWED_ENGINE_RECEIPT)
    if expected.get("created_at") != CREATED_AT:
        raise Track010PostDependencyError("renewed engine logical analysis date drift")
    if sys.version_info[:2] not in {(3, 12), (3, 13), (3, 14)}:
        raise Track010PostDependencyError("synthetic reproduction requires a supported Python")
    runs = [
        run_bounded_synthetic_analysis(
            load_mapping(root / ANALYSIS_SPEC),
            load_ledger(root / SYNTHETIC_LEDGER, root / LEDGER_SCHEMA),
            load_mapping(root / SOURCE_BINDINGS),
            load_mapping(root / QUALITY_DISPOSITION),
            created_at=CREATED_AT,
        )
        for _ in range(2)
    ]
    serialized = [(json.dumps(result, indent=2, sort_keys=True) + "\n").encode() for result in runs]
    if serialized[0] != serialized[1]:
        raise Track010PostDependencyError("nondeterministic current synthetic computation")
    if runs[0]["runtime"]["python_version"] != platform.python_version():
        raise Track010PostDependencyError("synthetic reproduction runtime is not observed")
    if serialized[0] == (root / RENEWED_ENGINE_RECEIPT).read_bytes():
        return
    # The approved receipt truthfully records CPython 3.13.5. On other supported
    # interpreters only the observed Python-version field may differ. Neither
    # the approved receipt nor the freshly observed result is rewritten.
    comparison = json.loads(serialized[0])
    expected_comparison = json.loads(json.dumps(expected))
    comparison["runtime"].pop("python_version")
    expected_comparison["runtime"].pop("python_version")
    if comparison != expected_comparison:
        raise Track010PostDependencyError("current synthetic computation or provenance drift")


def validate(root: Path) -> None:
    try:
        approval = validate_approval(root)
    except ApprovalError as exc:
        raise Track010PostDependencyError(
            f"current dependency qualification failed: {exc}"
        ) from exc
    _validate_renewal(root, approval)
    try:
        validate_track009(root, receipt_path=TRACK009_CURRENT_RECEIPT)
    except Track009SyntheticReceiptError as exc:
        raise Track010PostDependencyError(
            f"current dependency qualification failed: {exc}"
        ) from exc
    # validate_approval authenticates both Git proofs before replay.
    if _sha256(root / MANIFEST) != MANIFEST_SHA256:
        raise Track010PostDependencyError("candidate manifest hash drift")
    if _sha256(root / COMPATIBILITY) != COMPATIBILITY_SHA256:
        raise Track010PostDependencyError("compatibility receipt hash drift")

    manifest = _load_json(root / MANIFEST)
    compatibility = _load_json(root / COMPATIBILITY)
    claims = manifest.get("claims", {})
    if (
        manifest.get("candidate_status") != "prepared_bounded_post_dependency_not_alpha_not_frozen"
        or manifest.get("candidate_interface") != "corrected-provisional-pre-alpha"
        or manifest.get("source_commit") != SOURCE_COMMIT
        or manifest.get("source_tree") != SOURCE_TREE
        or set(claims) != EXPECTED_FALSE_CLAIMS | {"track_009_dependency_satisfied"}
        or claims.get("track_009_dependency_satisfied") is not True
        or any(claims.get(name) is not False for name in EXPECTED_FALSE_CLAIMS)
    ):
        raise Track010PostDependencyError("candidate claims escaped bounded scope")
    if (
        compatibility.get("status") != "bounded_post_dependency_preparation_only_not_alpha"
        or compatibility.get("adapter", {}).get("state") != "versioned_provisional"
        or compatibility.get("adapter", {}).get("stable_surface") is not False
        or compatibility.get("adapter", {}).get("direct_empirical_input") is not False
    ):
        raise Track010PostDependencyError("compatibility boundary escaped")

    _verify_bound_artifacts(root, manifest)
    _verify_bound_artifacts(root, compatibility)

    completion = _load_yaml(root / TRACK009_COMPLETION)
    if (
        completion.get("authorization", {}).get("track_complete") is not True
        or completion.get("claims", {}).get("empirical_parameter_activation") is not False
        or completion.get("claims", {}).get("controlled_data_activation") is not False
        or completion.get("claims", {}).get("release_authority") is not False
    ):
        raise Track010PostDependencyError("Track 009 bounded completion scope drift")
    result_schema = _load_json(root / RESULT_SCHEMA)
    required = set(result_schema.get("required", []))
    if not {"intended_use", "activation_state", "interpretation", "limitations"} <= required:
        raise Track010PostDependencyError("portable result labels are not mandatory")
    _verify_regeneration(root)
    _verify_engine_reproduction(root)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        validate(args.root.resolve())
    except (Track010PostDependencyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Track 010 post-dependency candidate failed: {exc}")
        return 1
    print(
        "Track 010 current bounded dependency renewal passed: approved proposal bytes "
        "reproduce, synthetic results agree, and August evidence remains preserved. "
        "No empirical, production, publication or release authority is granted."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
