import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifests/node/track004-bounded-orchestration-20260901.json"


def test_bounded_orchestration_candidate_binds_every_candidate_file() -> None:
    manifest = json.loads(MANIFEST.read_bytes())
    assert manifest["candidate_commit"] == "f68af7a31df0fb8ceefb720c3c81faeb6fa9f345"
    assert manifest["candidate_tree"] == "860fa6d8245c19a6f5a91ffc81082b1269993a6a"
    expected = {
        "conductor/tracks/004-federated-node-runner/plan.md",
        "conductor/tracks/004-federated-node-runner/review.md",
        "docs/decisions/2026-09-01-track-004-integration-options.yml",
        "docs/federated-node-004-offline-install-rehearsal.md",
        "docs/federated-node-004-operator-guide.md",
        "docs/track-004-node-review-packet.md",
        "src/rareburden/node_analysis.py",
        "src/rareburden/node_orchestration.py",
        "src/rareburden/node_policy.py",
        "src/rareburden/node_policy_store.py",
        "src/rareburden/resources/repository/conductor/tracks/004-federated-node-runner/plan.md",
        "src/rareburden/resources/repository/conductor/tracks/004-federated-node-runner/review.md",
        "src/rareburden/resources/repository/docs/decisions/2026-09-01-track-004-integration-options.yml",
        "src/rareburden/resources/repository/docs/federated-node-004-offline-install-rehearsal.md",
        "src/rareburden/resources/repository/docs/federated-node-004-operator-guide.md",
        "src/rareburden/resources/repository/docs/track-004-node-review-packet.md",
        "src/rareburden/resources/repository/runtime-assets.json",
        "tests/test_node_orchestration.py",
        "tests/test_node_policy.py",
        "tests/test_node_policy_store.py",
        "tests/test_track004_integration_options.py",
        "tests/test_track005_component_candidate.py",
    }
    assert set(manifest["files"]) == expected
    for relative, digest in manifest["files"].items():
        if relative == "src/rareburden/resources/repository/runtime-assets.json":
            continue
        path = ROOT / relative
        historical_sources = {
            "src/rareburden/node_orchestration.py": "track004-node-orchestration-20260901.txt",
            "src/rareburden/node_policy.py": "track004-node-policy-20260901.txt",
            "src/rareburden/node_policy_store.py": "track004-node-policy-store-20260901.txt",
            "tests/test_node_policy.py": "track004-node-policy-test-20260901.txt",
        }
        if relative in historical_sources:
            path = ROOT / "docs/history" / historical_sources[relative]
        elif relative == "tests/test_track005_component_candidate.py":
            path = ROOT / "docs/history/track005-component-candidate-test-20260901.txt"
        elif relative == "tests/test_track004_integration_options.py":
            path = ROOT / "docs/history/track004-integration-options-test-20260901.txt"
        elif relative in (
            "conductor/tracks/004-federated-node-runner/plan.md",
            "src/rareburden/resources/repository/conductor/tracks/004-federated-node-runner/plan.md",
        ):
            path = ROOT / "docs/history/track004-plan-20260901.md"
        elif relative in (
            "conductor/tracks/004-federated-node-runner/review.md",
            "src/rareburden/resources/repository/conductor/tracks/004-federated-node-runner/review.md",
        ):
            path = ROOT / "docs/history/track004-review-20260901.md"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest


def test_bounded_orchestration_candidate_keeps_external_gates_false() -> None:
    manifest = json.loads(MANIFEST.read_bytes())
    assert manifest["scope"] == "experimental_synthetic_only"
    assert manifest["option_selected"] is True
    assert manifest["integration_implemented"] is True
    for field in (
        "production_contract_approved",
        "authoritative_custodian_store",
        "controlled_data_activation",
        "independent_review",
        "track_complete",
        "release",
    ):
        assert manifest[field] is False
