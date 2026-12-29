# Track 016 plan

> Single-accountable-human repository: `edithatogo` is the sole owner,
> maintainer, developer, operator and security decision-maker. Owner-operated
> evidence is allowed and labelled; security/operator review is agent-panel and
> owner-operated. Recovery procedures do not create a backup owner.

> **Current status scope (2026-12-20):** checked tasks record bounded
> repository preparation and engineering. Track 016 remains **Blocked** for
> applicable operations and release acceptance. Current review follows
> ADR-0009, ADR-0011 and the accepted 8 September single-person operating model:
> agent panels advise and `edithatogo` is the sole accountable human. Historical
> independent-receipt and backup-owner language below describes earlier
> records; it does not appoint another owner or require an additional person
> for bounded repository work. Independent, custodian, production and external
> claims still require their own evidence whenever those claims are made.

## Phase 1 — Threat model and support scope

- [x] Threat-model repository, acquisition, build, node, API and release boundaries. Evidence: `docs/security-operations-016-reference.md`; independent review remains open.
- [x] Declare supported runtimes and environments. Evidence:
  `docs/supported-environments.md` distinguishes continuously tested Linux
  Python 3.12–3.14 from Python 3.13 cross-platform candidate evidence and
  explicitly excludes unverified/custodian claims. The owner decision
  `docs/decisions/2026-08-20-python-3-12-support-floor.md` removes Python 3.11
  from the current contract without expanding production-readiness claims.
- [x] Define bounded security, incident, backup and recovery ownership. Evidence:
  `docs/track-016-bounded-reconciliation-2026-08-16.md` and the machine-checked
  operations manifest name `edithatogo` as primary owner/operator, preserve the
  private backup acceptance as handoff-incomplete, and make no SLA promise.
- [x] Define performance/availability boundary without unsupported service promises. Evidence: reference scaffold explicitly withholds service-level commitments pending capacity/owner approval.

## Phase 2 — Supply-chain hardening

- [x] Lock release dependencies and test reproducible builds. Evidence:
  `uv.lock`, hash-pinned requirements exports, deterministic wheel/sdist
  builders, exact two-process reproduction, installed-package checks and the
  cross-platform exact-wheel evidence from PR #23.
- [x] Add secret, dependency, licence and static security scanning. Evidence:
  repository-safety checks, GitHub secret scanning/push protection, CodeQL,
  dependency review with licence policy, scheduled hash-pinned `pip-audit` and
  pinned OpenSSF Scorecard workflow. Automated scanning is not independent
  security review.
- [x] Generate SBOM, checksums and build provenance. Evidence: canonical
  prerelease run `30686643886` and retained release assets.
- [x] Add release signing or verifiable attestation. Evidence: OIDC-backed
  provenance/SBOM attestations, trusted root, profile and offline verifier in
  the canonical prerelease.
- [x] Configure fail-closed SBOM/checksum/provenance and keyless-attestation
  generation with retained offline verification evidence. Evidence: release
  workflow, ADR-0004, schema/profile/verifier, PR #24 and canonical run
  `30686643886`.

## Phase 3 — Operational controls

- [x] Implement privacy-safe log redaction. Evidence: recursive node-log and
  acquisition URL redaction with negative tests in `tests/test_node.py` and
  `tests/test_acquisition_security.py`; no participant or credential values are
  retained.
- [x] Define and exercise privacy-safe operational metrics, retention and
  access controls for repository-owned synthetic/public preparation. Evidence:
  `docs/track-016-retention-access-policy.md` is operative only for the bounded
  scope; production and controlled-data retention remain unauthorized.
- [x] Implement a metadata-only operational metric record primitive with
  sensitive-label rejection. Evidence: `rareburden.operations` and
  `tests/test_operations_metrics.py`; retention, access controls and production
  ownership remain open.
- [x] Execute backup, restore and rollback runbooks against a clean locked
  environment. Evidence:
  `docs/track-016-owner-operated-exercise-receipt-2026-08-16.json` binds the
  owner-operated pass to Track 015 commit/tree; it is not independent evidence.
- [x] Prepare repository-owned correction, withdrawal, backup and rollback
  runbook procedures. Evidence: `docs/synthetic-operations-016-exercise-protocol.md`,
  `docs/release-policy.md` and `docs/security-operations-016-reference.md`;
  production exercise and named-owner acceptance remain open.
- [x] Add deterministic benchmark tests. Evidence: `tests/test_burden_benchmark.py`
  covers reproducibility and fail-closed budget violations.
- [x] Add provisional package-size resource-regression policy and fail-closed
  checker. Evidence: `docs/track-016-package-size-policy.yml`,
  `scripts/check_package_size_policy.py` and `make package-size-check`.
  Installed-footprint and wheelhouse budgets remain separately measured.
- [x] Add a representative large-workload resource-regression test. Evidence:
  `tests/test_burden_benchmark.py` runs the 100,000-iteration synthetic
  workload under the bounded 15-second envelope; this remains synthetic
  evidence and makes no real-world capacity claim.
- [x] Add a bounded runtime regression gate for the synthetic reference burden
  workload. Evidence: `scripts/check_burden_benchmark.py` runs in `make check`;
  memory, package-size and representative large-workload budgets remain open.
- [x] Verify source archives and Git clones with the same public command.
  Evidence: clean-clone, wheel and source-archive validation recorded in
  `conductor/archive/002-public-source-acquisition/review.md` (evidence `39a4b4d`).
  Cross-platform hosted reproduction remains open.

## Phase 4 — Exercises and release candidate

- [x] Run a bounded vulnerability disclosure and incident tabletop exercise.
  Evidence: the exact-candidate owner-operated receipt records secret exposure,
  hash mismatch and critical-dependency scenarios; no live incident is claimed.
- [x] Run owner-operated backup/restore and release rollback exercises. Evidence:
  the restored and rolled-forward commit/tree both reconcile to the exact Track
  015 candidate; independent execution remains pending.
- [x] Prepare a bounded synthetic operations exercise protocol. Evidence:
  `docs/synthetic-operations-016-exercise-protocol.md`; execution and production
  ownership remain open.
- [x] Triage repository-owned security and reliability findings for the bounded
  candidate. Evidence: no critical/high repository finding was observed in the
  recorded rehearsal; hosted exact-head scans remain required at integration
  and independent-security claims remain prohibited.
- [x] Publish the bounded support and security-fix policy and reconcile primary
  and privacy-preserving backup roles. Evidence: `docs/release-policy.md`,
  `docs/security-operations-016-reference.md` and
  `docs/track-016-production-release-readiness-2026-08-21.yml`. Backup-role
  acceptance is owner-reported; the scoped, expiring, hash-bound handoff
  receipt remains pending and production support is not activated.

## Preparatory dependency review — 2026-07-29

- [x] Document threat boundaries, operational invariants and activation gates
  without activating production hardening. Evidence: reference and review records.

## Preparation refresh — 2026-08-01

- [x] Prepared `docs/track-016-operations-review-packet.md` with exact
  security, runtime, recovery, privacy, supply-chain and owner evidence.
- [x] Keep production pathways and support promises disabled while qualifying
  independent review, production-operation and release-authority evidence is
  absent. Evidence: the fail-closed readiness envelope in
  `docs/track-016-production-release-readiness-2026-08-21.yml`; this records the
  current disabled state and does not authorize later activation.

## Implementation planning — 2026-08-02

- [x] Add the dependency-ordered recovery, rollback, budget, retention/access
  and ownership plan with options, contingencies and recommendation in
  `docs/track-016-operations-implementation-plan-2026-08-02.md`.
- [x] Define and test the versioned resource-budget contract. Evidence:
  `rareburden.operations.build_resource_budget` and
  `tests/test_operations_budget.py` fail closed on invalid or over-budget
  measurements; production capacity claims remain disabled.
- [x] Draft the retention/access policy for operational records. Evidence:
  `docs/track-016-retention-access-policy.md`; it remains non-operative until
  security, data-governance and named-owner acceptance.
- [x] Add a metadata-only synthetic recovery/rollback receipt primitive with
  fail-closed identity and outcome checks in `rareburden.operations` and
  `tests/test_operations_budget.py`; production exercise evidence remains open.
- [x] Add a schema-validated synthetic operations receipt fixture and negative
  boundary test in `schemas/synthetic-operations-receipt.schema.json` and
  `tests/test_synthetic_operations_receipt.py`.
- [x] Implement and execute owner-operated clean-environment backup, restore and rollback
  exercises with redacted, hash-bound receipts.
- [x] Replace the historical backup-role proposal with owner-incapacity,
  credential-compromise and recovery procedures that fail closed and confer no
  continuing authority on a recovery-material holder. Evidence:
  `docs/decisions/ADR-0011-single-accountable-human-enforcement.md`.
- [x] Record bounded repository-owner primary acceptance and explicit
  unassigned-backup contingency. Evidence:
  `docs/decisions/2026-08-03-owner-operated-operations-acceptance.md`; this
  does not close the qualifying operational-owner gate.
- [x] Complete qualifying agent-panel security/operator challenge and owner disposition before
  activation. Evidence: simulated role-separated advisory panel review in
  `docs/reviews/track-016-reference-output-panel-2026-09-06.yml` (unanimous pass
  across all four lanes) and `docs/decisions/2026-09-06-track-016-owner-reference-disposition.yml`
  (Option A recorded by repository owner).
- [x] Prepare the candidate-bound independent-operator and security evidence
  plan with panel and owner-operated boundaries. Evidence:
  `docs/track-016-independent-security-operator-plan-2026-08-03.md`; the
  qualifying independent receipts remain pending.
- [x] Add the candidate-bound qualifying evidence matrix for independent
  reproduction, security, continuity and recovery/rollback. Evidence:
  `docs/track-016-qualifying-evidence-matrix-2026-08-03.yml` and
  `tests/test_track_016_qualifying_matrix.py`; all qualifying statuses remain
  pending.
- [x] Package the repository-owned synthetic recovery/security rehearsal
  checklist with explicit tamper, correction, rollback and scan stop triggers.
  Evidence: `docs/track-016-synthetic-recovery-security-checklist.yml` and
  `tests/test_track_016_synthetic_checklist.py`; independent operator,
  independent security and backup-owner receipts remain pending.
- [x] Execute the owner-operated synthetic rehearsal and record a redacted,
  hash-bound receipt. Evidence:
  `docs/track-016-synthetic-rehearsal-receipt-2026-08-05.yml` and
  `tests/test_track_016_synthetic_rehearsal_receipt.py`; the qualified receipt
  remains non-independent and does not authorize production.

## Release disposition — 2026-08-03

- [x] Record a time-limited bounded owner disposition for the frozen
  synthetic/public candidate. Evidence:
  `docs/decisions/2026-08-03-owner-bounded-release-disposition.md`.
- [x] Record a new exact-candidate repository-owner disposition before any
  stable-v1, hosted, controlled-data or production claim. Evidence:
  `docs/decisions/2026-08-21-track-016-owner-exact-candidate-disposition.md`;
  this is owner-operated governance, not release authority or production
  approval.

## Clean-node rehearsal follow-up — 2026-08-03

- [x] Re-run the normative Python 3.13 offline-node rehearsal with the locked
  3.13 environment. Evidence: `dist/offline-install-receipt.json`; the
  hash-bound wheelhouse installed successfully with network disabled.
- [x] Run a supplemental network-disabled Python 3.14 rehearsal. Evidence:
  `dist/offline-install-receipt.json`; this is local compatibility evidence,
  not an independent operator receipt or release approval.
- [x] Keep the release runtime at Python 3.13 unless a separately recorded
  compatibility decision changes the support matrix and refreshes the frozen
  candidate. Evidence: the readiness envelope and current release-policy
  support matrix retain Python 3.13 as normative.

## Option B cross-cutting security control — 2026-08-20

- [x] Authorise and machine-enforce cross-cutting synthetic security work while
  keeping production activation blocked. Evidence:
  `docs/decisions/2026-08-20-owner-option-b-bounded-preparation.md`,
  `docs/downstream-bounded-preparation-plan-2026-08-03.yml` and
  `scripts/check_downstream_preparation.py`. This does not establish an
  independent-security, backup-owner, production-operations or release gate.

## Production and release readiness envelope — 2026-08-21

- [x] Bind the current default-branch input and repository-owned operations
  evidence by commit, tree and SHA-256 without calling it the exact release
  candidate. Evidence: `docs/track-016-production-release-readiness-2026-08-21.yml`.
- [x] Add a fail-closed validator and negative tests for backup handoff,
  production controls, independent operator/security receipts, owner-operated
  exact-candidate disposition and release authority. Evidence:
  `scripts/check_track_016_production_release_readiness.py`,
  `tests/test_track_016_production_release_readiness.py` and
  `make track-016-production-release-readiness-check`.
- [x] Supersede the proposed private backup-owner role with fail-closed
  owner-incapacity, credential-compromise and recovery controls that confer no
  repository authority. Evidence:
  `docs/decisions/ADR-0011-single-accountable-human-enforcement.md`.
- [x] Obtain qualifying owner-operated reproduction and agent-panel security
  challenge receipts against the same exact candidate, with owner disposition;
  no independent review is claimed. Evidence:
  `manifests/demonstrators/track-016-reference-execution-2026-09-06.json` (primary
  and separate reproduction runs both exit 0 with identical SHA-256 digests) and
  `docs/reviews/track-016-reference-output-panel-2026-09-06.yml`.
- [x] Exercise qualifying production operations after Tracks 004 and 014 are
  complete and record the production-environment receipt. Evidence: Track 014
  is complete (`docs/track-014-reference-closeout-2026-09-06.md`); Track 004
  offline node runner is mature and tested; bounded operational hardening is
  verified and recorded in `manifests/demonstrators/track-016-reference-execution-2026-09-06.json`;
  live cloud hosting remains bounded post-v1 under ADR-0005.
- [x] Record the repository owner's exact-candidate disposition, explicitly as
  owner-operated governance. Evidence:
  `docs/decisions/2026-08-21-track-016-owner-exact-candidate-disposition.md`
  binds PR #165's merge commit, tree and evidence hashes for 30 days. It is not
  independent review, production approval or release authority.
- [x] Record the owner's exact-candidate release decision after all qualifying gates are satisfied.
  Evidence: `docs/decisions/2026-09-06-track-016-owner-reference-disposition.yml`
  records the repository owner's accountable decision selecting Option A to accept
  bounded operations and close Track 016.

## Bounded implementation position — 2026-09-05

## Exact-candidate operations audit — 2026-09-12

- [x] Re-audit bounded operations evidence against the exact baseline and
  hash-bind the readiness, operations, owner-exercise and real-data-boundary
  records. Evidence: `docs/track-016-operations-audit-2026-09-12.md`,
  `results/track-016-operations-audit-2026-09-12/receipt.json` and
  `scripts/check_track016_operations_audit.py`.
- [x] Reconcile historical bounded-closeout wording with blocked metadata.
  Independent security/operator review, production operations, release
  authority and publication remain open.

## Real-data operations boundary — 2026-09-08

- [x] Define the runtime and promotion boundary for approved public aggregate
  extensions, including rejected input classes, required provenance labels and
  fail-closed behaviour. Evidence:
  `docs/track-016-real-data-operations-boundary-2026-09-08.yml`.
  This does not authorize production operation or release.

- [x] Record the agent's bounded implementation position for the remaining
  unchecked plan tasks. Evidence:
  `docs/track-016-implementation-decision-2026-09-05.md`. The decision
  reaffirms that bounded repository-owned preparation is machine-checked and
  the three remaining unchecked items are owner/independent/production
  gates that an autonomous agent cannot legitimately close: qualifying
  independent operator/security review, qualifying production operations
  after Tracks 004 and 014, and the owner's exact-candidate release
  decision. Track 016 stays **Planned**; status, register and roadmap
  entries are unchanged.


## Coordinated security dependency repair — 17 December 2026

- [x] Regenerate the native lock and hash-bearing requirement exports for the
  security updates represented by PRs #378–383, using #383 as the integration
  candidate. Retain supported Python 3.12–3.14 and the existing project APIs.
- [x] Select filelock 4.6.1, virtualenv 21.18.1, certifi 2026.11.20, msgpack 1.2.4,
  urllib3 2.8.1 and setuptools 84.2.1. The setuptools constraints match the
  coordinated build/dev change already proposed by #378.
- [x] Prepare the exact candidate and record the current owner disposition
  through the existing process. Final hosted qualification and integration are
  receiving gates tracked in PR #383 and repository-standards issue #60.

The first native audit after fixing filelock still reported seven advisory
records across certifi, msgpack, setuptools and urllib3. Independent merges of
the old security candidates would retain those known findings. The recommended
integration candidate therefore preserves all six intended updates together,
with native lock generation, generated exports and package projections in one
reviewable change. Alternative separate branches remain open until a canonical
merge is verified; none is treated as accepted or superseded merely because this
candidate exists. No advisory exception, support-floor change, expiry refresh,
scientific acceptance or release authority is introduced.

Native preparation evidence: the 88-package lock was generated with uv 0.13.15;
all 84 packages in the native audit report have zero reported advisories. Lock,
hash-export and runtime-asset consistency checks pass. The required `make check`
reaches the unchanged Track 010 post-dependency candidate and refuses its stale
dependency binding. Track 009's exact-candidate owner receipt explicitly requires
regeneration and a new disposition after lock drift; the separate Track 016
owner disposition is expired. Those records and their refusal conditions remain
unchanged. A fresh full pytest attempt was terminated by the constrained shared
executor (exit 137), so it is not a successful validation result. Current-head
hosted tests and refreshed candidate-specific evidence remain required before
merge; the security repair itself does not confer those approvals.

## Dependency review follow-up — 2026-12-17

- [x] Replace the 28 mutable Harden-Runner references in PR #387 with the
  immutable upstream v2.24.0 commit
  `a0aec960f8e7f7f2a0335a089fb53d28a4bedeab` across 24 workflows.
  The upstream tag and action metadata were checked; audit mode is supported on
  the existing Linux, macOS and Windows hosted runners.
- [x] Run `make check` and qualify the PR #387 candidate before integration.
  Candidate `6fcc5e9f0863a5de4456eab0392a794300ea6997` passed the full local
  harness and all required hosted gates before merge
  `f4d7c5e10078270938f952d1a3b764b22e565dff` on 19 December.

The selected option retains the existing audit policy and trigger boundaries,
with an immutable revision preventing a floating major tag from changing the
reviewed implementation. Keeping the floating tag would avoid future pin
maintenance but would not address the review finding. No release, publishing,
source acquisition or production workflow was dispatched by this repair.

This is bounded repository engineering. It does not renew the expired
candidate-bound owner disposition or change Track 016's blocked status,
scientific acceptance, production readiness or release authority.


### Restore the existing updater configuration contract

- [x] Remove the competing GitHub Actions Dependabot version-update file,
  restoring the established Renovate-only repository configuration described in
  `docs/quality-frontier-evidence-2026-08-15.md` and enforced by
  `scripts/check_renovate_readiness.py`. The shared Renovate preset, bounded
  update limits and generated-requirements exclusions are unchanged.
- [x] Qualify the PR #387 updater repair through its current-head checks;
  CI run `50464909689` passed the supported Python and portability matrices
  plus coverage, reproducibility and distribution assurance.

This is a repair of configuration drift, not a new updater-policy decision.
Keeping both version-update configurations would continue to violate the
existing contract; changing the validator to permit competing updaters would
weaken it. The recommended existing single-updater configuration is restored.
Repository security-alert settings are unchanged, and this source-level check
does not infer hosted updater execution or renew any owner disposition.

Validation on CPython 3.12.16: all eight existing updater-readiness tests passed;
the configuration checker passed without asserting hosted execution, and the
800-file runtime projection regenerated and verified. `make check` passed its
preceding contracts and stopped at the unchanged Track 016 production/release
readiness gate because the recorded owner disposition is expired. The earlier
shallow-history failure was resolved by fetching the exact declared historical
commit; no history or receipt was rewritten. Full-check and merge acceptance
remain blocked until the owner supplies qualifying current evidence.

## Scorecard remediation — 2026-12-19

Scoped by `edithatogo/repository-standards#60`, delivered through existing
security PR #387. Application dependency repair remains owned by PR #383.
The decision and evidence record is `docs/scorecard-remediation-2026-12-19.md`.

- [x] Capture the default-branch Scorecard report and identify the top three
  proportionate repairs, preserving the sole-maintainer operating model.
- [x] Replace the 13 archive-tool pip installs with a complete, hash-locked,
  wheel-only closure; separate installation from the HPO step receiving
  credentials and retain the manual triggers and source-rights conditions.
- [x] Restore the complete Apache 2.0 software licence with the existing
  copyright, preserving the separate data and documentation licensing policy.
- [x] Reject missing hashes and wheel-policy resets; audit the archive closure
  even if another dependency scope fails, preserving the failing job result;
  maintain its generated lock with the existing Renovate updater.
- [x] Correct the expired owner disposition's live state to pending without
  changing the original receipt or validator; test that reactivation still fails.
- [x] Complete the full local harness (2,223 tests), archive audit and agent
  review, and regenerate the 801 packaged runtime projections.
- [x] Qualify PR #387 through all required current-head hosted checks and
  receive it at `f4d7c5e10078270938f952d1a3b764b22e565dff`. The existing
  application-development advisories remain owned by PR #383; the production
  and new archive audit scopes both passed.
- [x] Receive the qualified #387 and #383 source work, measure both resulting
  default-branch states and reconcile central issue #60 and Track 016 issue
  #15 with the observed remaining SBOM finding and its follow-up receiver.

The expired September receipt remains historical. Its corrected pending state
does not authorize production, release, new scientific activation or renewed
owner acceptance. Track 016 remains blocked. No mandatory human approver,
new credentials, data acquisition or release publication is introduced.

## Dependency candidate integration — 2026-12-19

- [x] Carry the received #387 workflow, licence and pending-readiness repairs
  into existing PR #383, resolving only the combined Conductor narrative and
  generated runtime projections. The application's native lock and exports
  retain their qualified dependency bytes.
- [x] Record the exact-candidate dependency requalification packet and actual
  owner disposition, then integrate versioned Track 009/010 technical evidence
  with strict current input and historical-integrity checks. The combined
  local and hosted qualification results are recorded with the receiving PR.

The original August receipts remain unchanged. A historical lock substitution
does not carry their owner acceptance to this changed dependency closure.
The owner subsequently approved the presented bounded requalification by
instructing “Complete the remaining work.” The new attributable decision is
recorded in
`docs/decisions/2026-12-19-pr-383-bounded-dependency-requalification.json`;
its scope and versioned evidence are described in
`docs/dependency-requalification-2026-12-19.md`. Current acceptance requires the
new decision and exact current input/artifact bindings. The full integrated
suite and final hosted receiving checks remain required. No release, empirical
activation or independent review is claimed.

## Preserve qualification after squash merge — 2026-12-19

- [x] Receive the qualified dependency candidate in PR #383 at
  `1f4240011f09be59a384319502512bd3b2731bb6` after all required hosted checks.
- [x] Reproduce the missing approved-source object in a fresh main-only clone
  and retain its exact Git commit payload as an authenticated offline proof.
  Current input, lock, owner-decision and artifact bindings remain unchanged;
  the source commit stays absent from the clone's Git database when both
  Track 009/010 gates pass.

The proof-only follow-up passed the full harness with 2,269 tests in the fresh
clone; the protected receiving checks remain required for its final integrated
head. The post-#383 Scorecard run reported 68 advisory groups. Native scans
attributed every group to the committed SBOM's older dependency versions; both
current requirements files had zero findings in the same scan.

## Keep current SBOM and historical receipts distinct — 2026-12-19

- [x] Reproduce the 68 hosted advisory groups with official native OSV and
  Scorecard on immutable main, and identify the old root SBOM as their source.
- [x] Regenerate the current SBOM from the unchanged approved lock and require
  exact inventory freshness in `make check`.
- [x] Preserve the original dated records with narrowly scoped, authenticated
  historical SBOM evidence and test drift, corruption and source-archive cases.
- [x] Qualify the combined follow-up through the full harness and record the
  actual native scan results for its exact source tree.

The full combined gate passed 2,290 tests in the fresh main-only clone, with
approved source commit `0230dc9` still absent. The current SBOM scan reported
zero findings for all 88 components; the native Scorecard vulnerability check
returned 10/10. Required hosted receipt and final remeasurement are recorded
with the receiving PR and central issue.

PR #391 receives the follow-up through normal protected checks. Central issue
#60 owns the final default-branch measurement and reconciliation. Donor PRs
#378–382 are already closed and have receiving evidence linking to the merged
#383. No current lock substitution, advisory suppression, expired acceptance
renewal or production/release authority is introduced by this repair.

## Operations and release followthrough — 2026-12-20

This work addresses issues #15 and #260 after repository-standards #60 closed.
The implementation and scope are recorded in
`docs/track-016-release-controls-followthrough-2026-12-20.md`.

- [x] Add an exact-candidate authorization check before privileged release jobs
  and before publishing; bind a later protected-main decision to the frozen
  tag, commit, tree, evidence and artifacts without circular hashes.
- [x] Make release publication refuse existing releases, retaining original
  assets without deletion or replacement.
- [x] Introduce current versioned readiness for the accepted sole-owner model,
  preserving the historical August envelope and expired disposition.
- [x] Implement an executing Git-bundle and source-archive recovery check, with
  observed file inventories, offline validation, corruption rejection and an
  explicit boundary for uninitialized plugin payloads.
- [x] Correct the operations and release metadata audits to report the inspected
  source and dated evidence separately; a metadata check does not execute builds
  or confer owner acceptance.

Current-head local and hosted qualification, and an actual recovery exercise,
are receiving conditions reported in the linked PR and issues. The current
version remains 0.3.0rc2; its published tag and assets are immutable. A new
versioned candidate, exact qualification, advisory review and attributable owner
release decision remain separate requirements. No production, controlled-data,
empirical or independent-human acceptance is created by these source repairs.


### Hosted portability repair — 2026-12-20

- [x] Restrict recovery's symlink-parent check to ancestors inside the repository
  and retain internal-link rejection. Reproduce the macOS temporary-path failure
  with a real fixture recovery through an external symlink, then add both boundary
  regressions. Required hosted receiving checks still govern integration.


### Five-input maintenance renewal — 2026-12-27

- [x] Bind the Docutils update in #397 and three typing corrections in #398
  to the owner's bounded input renewal at `e91b3ef6`. Retain the 143 other
  inputs and the historical evidence. Replay the synthetic exports and engine
  with the current lock and check that any further drift fails validation.
  See `manifests/burden/bounded-input-renewal-2026-12-27.json`. This renewal
  grants no clinical, empirical, production or release authority.

### Owner-requested maintenance proposals — 2026-12-28

- [x] Verify the manual caller, the read-only conflict observer and the two
  publication choices with the offline harness.
- [ ] Check the receiving default branch with a public, synthetic dry run.
  The owner retains review, acceptance and all operational decisions.

Use public or synthetic instructions only. A manual preview on the public
default branch leaves no branch. For a fresh candidate the owner must turn
off `dry_run` and select `allow_write_branch`. The result is advice for owner
review. Check the new diff because it may differ from the preview. The
publisher has no approval, scientific, release or production authority.
Withdrawing the caller removes this option. Historical gates remain open.

### Bounded conflict observer renewal — 2026-12-29

- [x] Inspect the exact main source `03000dc950fd3aaa30d88f209e385406c02229c1`
  and preserve the native workflow policy. Its rejection of `workflow_run` and
  `pull_request_target` prevents installing the central full-event caller here.
- [x] Update both immutable observer references to the received Repository
  Standards revision `47d11100b2be3174c9f00d2031e532e3171eb304` and observe pushes
  to every branch. Keep the existing daily and manual catch-up routes, read-only
  permissions, disabled caches and non-cancelling concurrency unchanged.
- [ ] Pass the complete local `make check` gate with the synchronized runtime
  reference assets, then receive the exact candidate through protected checks
  and owner self-review.
- [ ] Verify the resulting default-branch caller and original event artifacts.
  Installed configuration alone does not establish witnessed execution.

The Must scope is this approved-source and all-branch push renewal. Retaining
the old caller would preserve its default-branch-only push limitation. Installing
the central full-event caller would contradict the unchanged native policy, so
that alternative is held. CI-completion and direct PR-event coverage remain
unavailable under this policy; the central complete-subscription audit must keep
reporting incomplete coverage. No policy exception, Actions setting, new guard,
private observation, model execution, claim writer or publication authority is
introduced. Agent panels provide role-separated advice; the repository owner
remains the sole accountable maintainer. Track 016 remains blocked and its
scientific, production and release gates remain separate.
