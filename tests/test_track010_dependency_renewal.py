from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

import scripts.check_track010_post_dependency_candidate as checker
from scripts.check_dependency_maintenance_qualification import APPROVAL, required_paths
from scripts.check_track_010_alpha_freeze_readiness import Track010ReadinessError
from scripts.check_track_010_alpha_freeze_readiness import validate as validate_readiness

ROOT = Path(__file__).parents[1]
READINESS = ROOT / "docs/track-010-alpha-freeze-readiness-2026-08-21.yml"


def _qualification_root(tmp_path: Path) -> Path:
    # These tests fail before the downstream Track009 replay. Copy the exact
    # bytes, including the approval, instead of manufacturing a new decision.
    renewal = json.loads((ROOT / checker.RENEWAL).read_bytes())
    historical = [Path(row["path"]) for row in renewal["historical_records"]]
    for relative in (
        *required_paths(),
        checker.RENEWAL,
        checker.MANIFEST,
        checker.COMPATIBILITY,
        checker.TRACK009_CURRENT_RECEIPT,
        *historical,
    ):
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    return tmp_path


def test_versioned_renewal_preserves_the_approved_proposal_and_august_history() -> None:
    document = json.loads((ROOT / checker.RENEWAL).read_bytes())
    assert document["candidate_version"] == "2026-12-19"
    assert document["source"]["commit"] == "0230dc944be8cf86d6ebe9f39466a79d8ba86030"
    assert document["source"]["tree"] == "7ba203a65d891bc7256ffd6e828773a46362ae9b"
    assert document["artifact_relocations"] == [
        {
            "proposal_path": "manifests/burden/track-010-bounded-synthetic-receipt-2026-08-27.json",
            "path": "manifests/burden/track-010-bounded-synthetic-receipt-2026-12-19.json",
            "sha256": "b8ce55c59fecfc973015d9830fd536dfa0a447701992e162b11e6d9e32053d35",
        }
    ]
    for artifact in [*document["artifacts"].values(), *document["historical_records"]]:
        assert (
            hashlib.sha256((ROOT / artifact["path"]).read_bytes()).hexdigest() == artifact["sha256"]
        )
    assert (ROOT / checker.ENGINE_RECEIPT).read_bytes() != (
        ROOT / checker.RENEWED_ENGINE_RECEIPT
    ).read_bytes()
    assert {name for name, value in document["authority"].items() if value} == {
        "bounded_alpha_interface_renewal",
        "bounded_synthetic_technical_acceptance",
        "track009_dependency_satisfied_for_new_candidate",
    }


@pytest.mark.parametrize(
    "path",
    [
        "uv.lock",
        "src/rareburden/burden_assurance.py",
        "src/rareburden/model.py",
        "src/rareburden/ledger.py",
        "schemas/analysis-result.schema.json",
        "examples/analyses/expected-population-synthetic.yml",
    ],
)
def test_renewal_rejects_current_input_drift(tmp_path: Path, path: str) -> None:
    root = _qualification_root(tmp_path)
    target = root / path
    target.write_bytes(target.read_bytes() + b"\n")
    with pytest.raises(
        checker.Track010PostDependencyError, match="approved current input hash drift"
    ):
        checker.validate(root)


@pytest.mark.parametrize("mutation", ["missing", "altered"])
def test_current_owner_approval_is_required(tmp_path: Path, mutation: str) -> None:
    root = _qualification_root(tmp_path)
    if mutation == "missing":
        (root / APPROVAL).unlink()
    else:
        approval = json.loads((root / APPROVAL).read_bytes())
        approval["owner_decision"]["status"] = "pending"
        (root / APPROVAL).write_text(json.dumps(approval), encoding="utf-8")
    with pytest.raises(checker.Track010PostDependencyError, match="owner decision"):
        checker.validate(root)


@pytest.mark.parametrize("replacement", ["historical", "changed"])
def test_renewal_rejects_stale_or_changed_engine_bytes(tmp_path: Path, replacement: str) -> None:
    root = _qualification_root(tmp_path)
    engine = root / checker.RENEWED_ENGINE_RECEIPT
    if replacement == "historical":
        engine.write_bytes((root / checker.ENGINE_RECEIPT).read_bytes())
    else:
        engine.write_bytes(engine.read_bytes() + b"\n")
    with pytest.raises(
        checker.Track010PostDependencyError, match="approved proposal artifact hash drift"
    ):
        checker.validate(root)


def test_recomputed_candidate_does_not_renew_owner_acceptance(tmp_path: Path) -> None:
    root = _qualification_root(tmp_path)
    engine = root / checker.RENEWED_ENGINE_RECEIPT
    result = json.loads(engine.read_bytes())
    result["summary"]["mean"] += 1
    engine.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for path in (checker.MANIFEST, checker.COMPATIBILITY):
        document = json.loads((root / path).read_bytes())
        document["engine_receipt"]["sha256"] = hashlib.sha256(engine.read_bytes()).hexdigest()
        (root / path).write_text(
            json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    manifest = json.loads((root / checker.MANIFEST).read_bytes())
    manifest["compatibility_receipt"]["sha256"] = hashlib.sha256(
        (root / checker.COMPATIBILITY).read_bytes()
    ).hexdigest()
    (root / checker.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(
        checker.Track010PostDependencyError, match="approved proposal artifact hash drift"
    ):
        checker.validate(root)


@pytest.mark.parametrize("mutation", ["extra", "old_target", "unknown_version", "authority"])
def test_version_dispatch_and_logical_alias_fail_closed(
    monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    original = checker._load_json

    def altered(path: Path) -> dict:
        value = copy.deepcopy(original(path))
        if path == ROOT / checker.RENEWAL:
            if mutation == "extra":
                value["artifact_relocations"].append(
                    {"proposal_path": "uv.lock", "path": "old.lock"}
                )
            elif mutation == "old_target":
                value["artifact_relocations"][0]["path"] = checker.ENGINE_RECEIPT.as_posix()
            elif mutation == "unknown_version":
                value["candidate_version"] = "2026-08-27"
            else:
                value["authority"]["release_authority"] = True
        return value

    monkeypatch.setattr(checker, "_load_json", altered)
    with pytest.raises(
        checker.Track010PostDependencyError, match=r"(relocation|version|authority)"
    ):
        checker.validate(ROOT)


def test_missing_versioned_renewal_never_falls_back_to_august(tmp_path: Path) -> None:
    root = _qualification_root(tmp_path)
    (root / checker.RENEWAL).unlink()
    with pytest.raises(OSError):
        checker.validate(root)


def test_renewal_rejects_a_changed_current_track009_receipt(tmp_path: Path) -> None:
    root = _qualification_root(tmp_path)
    receipt = root / checker.TRACK009_CURRENT_RECEIPT
    receipt.write_bytes(receipt.read_bytes() + b"\n")
    with pytest.raises(
        checker.Track010PostDependencyError, match="current Track 009 qualification receipt drift"
    ):
        checker.validate(root)


def test_renewal_authenticates_historical_readiness_outside_the_central_binding(
    tmp_path: Path,
) -> None:
    root = _qualification_root(tmp_path)
    receipt = root / "docs/track-010-alpha-assurance-receipt-2026-08-29.yml"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_bytes((ROOT / receipt.relative_to(root)).read_bytes() + b"\n")
    readiness = root / READINESS.relative_to(ROOT)
    readiness.write_bytes(READINESS.read_bytes())
    with pytest.raises(
        checker.Track010PostDependencyError, match="historical Track 010 record drift"
    ):
        checker.validate(root)


def test_historical_alpha_readiness_also_requires_current_qualification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def rejected(_: Path) -> None:
        raise checker.Track010PostDependencyError("approved current input hash drift: uv.lock")

    monkeypatch.setattr(checker, "validate", rejected)
    with pytest.raises(Track010ReadinessError, match="current bounded dependency renewal failed"):
        validate_readiness(READINESS, ROOT)


def test_runtime_comparison_accepts_only_python_version_metadata_difference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    before = (ROOT / checker.RENEWED_ENGINE_RECEIPT).read_bytes()
    # Unit-test the comparison policy without claiming an execution on 3.14.
    # model.py and the checker both observe this simulated runtime metadata.
    monkeypatch.setattr(checker.platform, "python_version", lambda: "3.14.0")
    checker._verify_engine_reproduction(ROOT)
    assert (ROOT / checker.RENEWED_ENGINE_RECEIPT).read_bytes() == before


@pytest.mark.parametrize("drift", ["number", "runtime_engine", "authority", "nondeterminism"])
def test_synthetic_reproduction_rejects_more_than_runtime_metadata(
    monkeypatch: pytest.MonkeyPatch, drift: str
) -> None:
    original = checker.run_bounded_synthetic_analysis
    calls = 0

    def altered(*args: object, **kwargs: object) -> dict:
        nonlocal calls
        calls += 1
        result = original(*args, **kwargs)
        if drift == "number":
            result["summary"]["mean"] += 1
        elif drift == "runtime_engine":
            result["runtime"]["random_engine"] = "unapproved-generator"
        elif drift == "authority":
            result["activation_state"] = "activated"
        elif calls == 2:
            result["summary"]["mean"] += 1
        return result

    monkeypatch.setattr(checker, "run_bounded_synthetic_analysis", altered)
    with pytest.raises(checker.Track010PostDependencyError, match=r"(computation|provenance)"):
        checker._verify_engine_reproduction(ROOT)
