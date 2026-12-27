from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts import check_track_016_production_release_readiness as readiness

ROOT = Path(__file__).parents[1]


def _document(*, pending_recovery: bool = True) -> dict[str, Any]:
    document = yaml.safe_load((ROOT / readiness.CURRENT_READINESS).read_text(encoding="utf-8"))
    if pending_recovery:
        # Unrelated negative cases do not depend on a later recorded exercise.
        document["technical_recovery_evidence"] = {
            "state": "pending",
            "scope": "offline_repository_recovery",
            "receipt_locator": None,
            "receipt_sha256": None,
            "candidate_commit": None,
            "candidate_tree": None,
        }
    return document


def _candidate(tmp_path: Path, document: dict[str, Any]) -> Path:
    path = tmp_path / "current-readiness.yml"
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    return path


def _fixture_root(tmp_path: Path) -> Path:
    root = tmp_path / "repository"
    for relative in readiness.required_paths():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    (root / readiness.CURRENT_READINESS).write_text(
        yaml.safe_dump(_document(), sort_keys=False), encoding="utf-8"
    )
    return root


def test_current_sole_owner_preparation_retains_pending_authority() -> None:
    readiness.validate(ROOT / readiness.CURRENT_READINESS, ROOT)
    document = _document(pending_recovery=False)
    assert document["prepared_at"] == "2026-12-27"
    assert document["continuity"]["backup_owner_or_co_maintainer"] == "none"
    assert document["technical_recovery_evidence"]["state"] in {"pending", "recorded"}
    assert document["exact_candidate_owner_disposition"]["state"] == "pending"
    assert document["release_authority"]["state"] == "pending"
    assert all(value is False for value in document["claims"].values())


def test_legacy_requires_explicit_historical_mode() -> None:
    path = ROOT / readiness.LEGACY_READINESS
    with pytest.raises(readiness.Track016ReadinessError, match="explicit historical mode"):
        readiness.validate(path, ROOT)
    readiness.validate(path, ROOT, historical=True)


def test_renaming_legacy_record_cannot_restore_current_authority(tmp_path: Path) -> None:
    path = tmp_path / readiness.CURRENT_READINESS.name
    shutil.copyfile(ROOT / readiness.LEGACY_READINESS, path)
    with pytest.raises(
        readiness.Track016ReadinessError, match="current readiness requires version 2"
    ):
        readiness.validate(path, ROOT)


def test_historical_mode_authenticates_received_legacy_bytes(tmp_path: Path) -> None:
    document = yaml.safe_load((ROOT / readiness.LEGACY_READINESS).read_text(encoding="utf-8"))
    document["backup_owner_handoff"]["backup_identity"] = "new_private_role"
    with pytest.raises(readiness.Track016ReadinessError, match="received SHA-256"):
        readiness.validate(_candidate(tmp_path, document), ROOT, historical=True)


@pytest.mark.parametrize(
    ("section", "field", "value"),
    [
        ("governance", "sole_accountable_human", "agent"),
        ("governance", "second_human_repository_approval_required", True),
        ("governance", "agent_recommendation_is_approval", True),
        ("governance", "release_runtime", "python3.14"),
        ("continuity", "backup_owner_or_co_maintainer", "private_backup"),
        ("continuity", "recovery_material_confers_authority", True),
        ("continuity", "owner_unavailable_action", "continue_with_agent"),
        ("continuity", "credential_compromise_action", "continue_with_existing_credentials"),
        ("continuity", "future_human_role_requires_dated_governance_transition", False),
        ("continuity", "owner_acceptance", "accepted"),
        ("continuity", "recovery_scope", "production_environment"),
        ("candidate_input", "exact_release_candidate", True),
        ("candidate_input", "commit", "a" * 40),
        ("candidate_input", "tree", "b" * 40),
        ("production_operations_gate", "state", "satisfied"),
        ("exact_candidate_owner_disposition", "state", "satisfied"),
        ("exact_candidate_owner_disposition", "receipt_locator", "agent-approval.json"),
        ("previous_owner_disposition", "expires_at", "2099-09-20T00:00:00+10:00"),
        ("previous_owner_disposition", "current_acceptance", True),
        ("release_authority", "state", "satisfied"),
        ("external_fact_boundaries", "owner_or_agent_may_substitute_for_external_facts", True),
        ("external_fact_boundaries", "third_party_rights", "owner_discretion"),
        ("external_fact_boundaries", "custodian_environment", "synthetic_receipt_suffices"),
    ],
)
def test_current_contract_rejects_authority_or_scope_drift(
    tmp_path: Path, section: str, field: str, value: Any
) -> None:
    document = _document()
    document[section][field] = value
    message = "candidate input" if section == "candidate_input" else section
    with pytest.raises(readiness.Track016ReadinessError, match=message):
        readiness.validate(_candidate(tmp_path, document), ROOT)


@pytest.mark.parametrize("claim", sorted(readiness.CURRENT_FALSE_CLAIMS))
def test_all_current_acceptance_and_activation_claims_stay_false(
    tmp_path: Path, claim: str
) -> None:
    document = _document()
    document["claims"][claim] = True
    with pytest.raises(readiness.Track016ReadinessError, match="claims"):
        readiness.validate(_candidate(tmp_path, document), ROOT)


def test_current_claims_reject_numeric_false_and_unrecognized_authority(tmp_path: Path) -> None:
    document = _document()
    document["claims"]["release_authorized"] = 0
    with pytest.raises(readiness.Track016ReadinessError, match="claims"):
        readiness.validate(_candidate(tmp_path, document), ROOT)
    document["claims"]["release_authorized"] = False
    document["production_approved"] = True
    with pytest.raises(readiness.Track016ReadinessError, match="unexpected or missing fields"):
        readiness.validate(_candidate(tmp_path, document), ROOT)


@pytest.mark.parametrize("mutation", ["rename", "agent_independent", "owner_independent"])
def test_independent_evidence_cannot_be_renamed_or_invented(tmp_path: Path, mutation: str) -> None:
    document = _document()
    reviews = document["qualifying_reviews"]
    if mutation == "rename":
        reviews["agent_security"] = reviews.pop("independent_security")
    elif mutation == "agent_independent":
        reviews["agent_panel"]["independent_human_review"] = True
    else:
        reviews["independent_security"] = {
            "state": "satisfied",
            "receipt_locator": "owner-security-check.json",
        }
    with pytest.raises(readiness.Track016ReadinessError, match="qualifying_reviews"):
        readiness.validate(_candidate(tmp_path, document), ROOT)


@pytest.mark.parametrize(
    ("section", "relative"),
    [
        ("governance_bindings", "docs/decisions/ADR-0011-single-accountable-human-enforcement.md"),
        ("governance_bindings", "docs/v1-acceptance-criteria.md"),
        ("historical_bindings", readiness.LEGACY_READINESS.as_posix()),
        ("historical_bindings", "docs/track-016-production-release-readiness-2026-12-20.yml"),
        ("historical_bindings", "docs/track-016-owner-operated-exercise-receipt-2026-08-16.json"),
        ("preparation_bindings", "uv.lock"),
        ("preparation_bindings", "rareburden.cdx.json"),
    ],
)
@pytest.mark.parametrize("recompute", [False, True])
def test_bound_input_changes_cannot_carry_forward_acceptance(
    tmp_path: Path, section: str, relative: str, recompute: bool
) -> None:
    root = _fixture_root(tmp_path)
    path = root / relative
    path.write_bytes(path.read_bytes() + b"\nchanged\n")
    document = _document()
    if recompute:
        rows = (
            document["candidate_input"]["evidence"]
            if section == "preparation_bindings"
            else document[section]
        )
        for row in rows:
            if row["path"] == relative:
                row["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    with pytest.raises(readiness.Track016ReadinessError, match=section.replace("_", " ")):
        readiness.validate(_candidate(tmp_path, document), root)


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "extra"])
def test_current_file_bindings_are_exact(tmp_path: Path, mutation: str) -> None:
    document = _document()
    rows = document["governance_bindings"]
    if mutation == "duplicate":
        rows.append(rows[0].copy())
    elif mutation == "missing":
        rows.pop()
    else:
        rows.append({"path": "docs/new-policy.md", "sha256": "0" * 64})
    with pytest.raises(readiness.Track016ReadinessError, match="governance bindings"):
        readiness.validate(_candidate(tmp_path, document), ROOT)


def test_bound_file_cannot_escape_through_a_symlink(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    target = root / "uv.lock"
    outside = tmp_path / "outside.lock"
    outside.write_bytes(target.read_bytes())
    target.unlink()
    try:
        target.symlink_to(outside)
    except OSError:
        pytest.skip("symlinks are unavailable on this host")
    with pytest.raises(readiness.Track016ReadinessError, match="contained file"):
        readiness.validate(root / readiness.CURRENT_READINESS, root)


def test_original_historical_contract_cannot_replace_current_sole_owner_policy(
    tmp_path: Path,
) -> None:
    root = _fixture_root(tmp_path)
    proof = (ROOT / "docs/history/2026-08-16-v1-acceptance-contract.git-blob").read_bytes()
    (root / "docs/v1-acceptance-criteria.md").write_bytes(proof.split(b"\0", 1)[1])
    with pytest.raises(readiness.Track016ReadinessError, match="governance bindings hash drift"):
        readiness.validate(root / readiness.CURRENT_READINESS, root)


def test_current_preparation_cli_works_without_git_history(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    completed = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts/check_track_016_production_release_readiness.py"),
            str(root / readiness.CURRENT_READINESS),
            "--root",
            str(root),
        ],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "current owner, production and release authority remain pending" in completed.stdout
    assert not (root / ".git").exists()


def _recorded_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, dict[str, Any], dict[str, Any], Path]:
    root = _fixture_root(tmp_path)
    receipt = {
        "schema_version": "1.0",
        "record_type": "repository_release_recovery_qualification",
        "scope": "offline_repository_recovery",
        "candidate": {"commit": "a" * 40, "tree": "b" * 40},
        "outcome": "passed",
        "executed_by": {"kind": "agent", "independent": False},
        "claims": {
            "owner_acceptance": False,
            "independent_review": False,
            "production_authorized": False,
            "release_authorized": False,
        },
    }
    path = root / "docs/recovery/receipt.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(receipt), encoding="utf-8")
    document = _document()
    document["technical_recovery_evidence"].update(
        {
            "state": "recorded",
            "receipt_locator": path.relative_to(root).as_posix(),
            "receipt_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "candidate_commit": "a" * 40,
            "candidate_tree": "b" * 40,
        }
    )

    # The runner separately tests archive/inventory integrity. These consumer
    # tests exercise the additional non-authority and exact-candidate boundary.
    def validate_receipt(path: Path, *, expected_commit: str, expected_tree: str) -> dict[str, Any]:
        assert path == root / "docs/recovery/receipt.json"
        assert expected_commit == "a" * 40
        assert expected_tree == "b" * 40
        return receipt

    monkeypatch.setattr(readiness, "_recovery_receipt", validate_receipt)
    return root, document, receipt, path


def test_recorded_technical_recovery_does_not_satisfy_owner_or_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, document, _, _ = _recorded_recovery(tmp_path, monkeypatch)
    readiness.validate(_candidate(tmp_path, document), root)
    assert document["exact_candidate_owner_disposition"]["state"] == "pending"
    assert document["production_operations_gate"]["state"] == "pending"
    assert document["release_authority"]["state"] == "pending"
    assert all(value is False for value in document["claims"].values())


@pytest.mark.parametrize(
    "mutation", ["bytes", "authority", "independence", "candidate", "outcome", "scope"]
)
def test_recorded_recovery_cannot_forge_current_authority_or_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    root, document, receipt, path = _recorded_recovery(tmp_path, monkeypatch)
    if mutation == "bytes":
        path.write_bytes(path.read_bytes() + b"\n")
    elif mutation == "authority":
        receipt["claims"]["owner_acceptance"] = True
    elif mutation == "independence":
        receipt["executed_by"]["independent"] = True
    elif mutation == "candidate":
        receipt["candidate"]["tree"] = "c" * 40
    elif mutation == "outcome":
        receipt["outcome"] = "pending"
    else:
        receipt["scope"] = "production_recovery"
    with pytest.raises(readiness.Track016ReadinessError, match="technical recovery receipt"):
        readiness.validate(_candidate(tmp_path, document), root)


@pytest.mark.parametrize("locator", ["../receipt.json", "/tmp/receipt.json", "docs\\receipt.json"])
def test_recovery_receipt_requires_contained_portable_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, locator: str
) -> None:
    root, document, _, _ = _recorded_recovery(tmp_path, monkeypatch)
    document["technical_recovery_evidence"]["receipt_locator"] = locator
    with pytest.raises(readiness.Track016ReadinessError, match="relative SHA-256-bound file"):
        readiness.validate(_candidate(tmp_path, document), root)


def test_pending_recovery_cannot_claim_unexecuted_receipt(tmp_path: Path) -> None:
    document = _document()
    document["technical_recovery_evidence"]["receipt_locator"] = "promised-recovery.json"
    with pytest.raises(
        readiness.Track016ReadinessError, match="pending technical recovery evidence"
    ):
        readiness.validate(_candidate(tmp_path, document), ROOT)
