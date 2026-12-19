# Track 016 dependency review — Security, reliability and operations

**Review date:** 2026-08-01  
**Decision:** Planned; hardening not activated

## Findings

- Tracks 004 and 014 are incomplete, so node/API production pathways are not
  available for operational assurance.
- Local repository safety, dependency lock, SBOM, checksum and provenance checks
  exist, but they do not constitute independent security review or an operational
  exercise.
- Security, data-governance, engineering and release gates remain required.

## Local preparation

`docs/security-operations-016-reference.md` records boundary threats, fail-closed
controls, logging/data invariants and release-readiness gates without making
service-level promises.

## Activation gates

- Supported-runtime and performance budget decision.
- Independent threat/security review and vulnerability-disclosure exercise.
- Backup/restore/rollback evidence with named primary and backup owners.
- Track 004/014 completion and release authority approval.

## Repository evidence refresh — 2026-08-01

The repository now declares a bounded supported-environment matrix: Linux runs
the full Python 3.12–3.14 compatibility checks, while Python 3.13 carries the
complete release assurance and Linux/macOS/Windows offline-install evidence.
The 20 August 2026 owner decision raises the support floor to Python 3.12;
earlier Python 3.11 receipts remain historical and do not establish current
support. Track 016 remains Planned and this bounded engineering decision is not
external security review, production approval or controlled-node acceptance.
PRs #23–#29 passed their applicable exact-head protected matrices; PR #28
integrated the release-candidate foundations into protected default branch
`main`, and PR #29 corrected the Scorecard permission boundary.

Release dependencies and exported requirements are locked; wheel/sdist and
reference outputs reproduce deterministically; CodeQL, dependency/licence
review, `pip-audit`, repository safety, GitHub secret scanning/push protection
and Scorecard workflows are configured. SBOM, checksums and GitHub OIDC keyless
attestation are implemented with offline bundles and a fail-closed verifier.
The fresh hash-pinned production/development dependency audit passed on merged
commit `c71756b` in hosted run
`https://github.com/edithatogo/rareburden-commons/actions/runs/30669395458`.
A second default-branch audit passed on integrated commit `e017cdc` in hosted
run `https://github.com/edithatogo/rareburden-commons/actions/runs/30670769183`.
The corrected OpenSSF Scorecard workflow then passed on default-branch commit
`a6f91b7` in hosted run
`https://github.com/edithatogo/rareburden-commons/actions/runs/30670930650`.
The run produced retained SARIF and published-results evidence with an initial
score of 6.4. Its low or unavailable checks accurately reflect repository age,
the solo-maintainer/no-review policy, absence of a canonical release, and
external badge/ownership evidence; they are not silently treated as complete.

## Preparation refresh — 2026-08-01

`docs/track-016-operations-review-packet.md` records the exact receipts and
accountable dispositions still required. Repository-owned attestations and
scans remain evidence of preparation, not independent security review,
operational acceptance or production authorization.
The canonical prerelease tag `v0.3.0-rc.2` executed the release workflow
successfully in hosted run
`https://github.com/edithatogo/rareburden-commons/actions/runs/30686643886`.
The published prerelease retains the wheel, sdist, CycloneDX SBOM, checksums,
OIDC provenance/SBOM attestations, trusted root, profile and offline verifier:
`https://github.com/edithatogo/rareburden-commons/releases/tag/v0.3.0-rc.2`.
This closes the repository-owned SBOM/checksum/provenance receipt gate for the
release candidate. It does not constitute independent security review or an
operational exercise: backup/restore, incident, rollback and vulnerability
tabletop evidence, ownership, and Track 004/014 activation remain open.

## Bounded reconciliation — 2026-08-16

**Disposition:** repository-owned exercises pass; Track remains Planned.

Track 015 merged at exact commit
`abcf10813d9ad1dd88d8fac402622f65077558d4` and tree
`ccc08ef01f5eb0fc973fac3541a0a5f4976f4944`. The owner-operated clean-clone,
offline locked-environment, repository-safety, synthetic-node, SBOM,
backup/restore, rollback, resource-budget and synthetic incident-tabletop
exercises passed against that candidate. The redacted receipt is
`docs/track-016-owner-operated-exercise-receipt-2026-08-16.json`; the
machine-checked boundary is
`manifests/operations/track-016-bounded-operations-2026-08-16.json`.

Negative tests reject commit/tree or evidence-hash drift, unsafe paths,
authority/independence upgrades, a completed-backup claim, missing gates and an
overstated operator model. The bounded retention/access policy is operative for
repository-owned synthetic/public records only.

The evidence is owner-operated and therefore does not satisfy independent
operator or independent-security gates. The historical private-backup proposal
is superseded by ADR-0011: recovery-material holders receive no repository
authority, and owner-incapacity or credential-compromise procedures fail
closed. Production operations, controlled data, SLA, stable release and
release authority remain pending and fail closed.

## Readiness reconciliation — 2026-08-21

The repository now has a machine-checked readiness envelope at
`docs/track-016-production-release-readiness-2026-08-21.yml`. It binds the
inspected default-branch input (`bcff91f3a1c00dad60d86cd2f2f703442d6be0a4`,
tree `299d4a638bd42918779ca4fc88b00ff9e1e76c7a`) and four repository evidence
files by SHA-256. This is preparation input, not an exact release candidate.

The validator rejects production activation, release authorization,
independence or completed-handoff claims without the corresponding receipts.
The historical private-backup proposal is superseded by the single-accountable-
human decision; recovery procedures do not create a backup owner. Python 3.13
remains the release runtime. Production operations remain disabled; Tracks 004
and 014, independent operator/security evidence and separate release authority
remain open. The exact-candidate owner disposition is recorded below but does
not close any of those gates.

## Plan-state reconciliation — 2026-08-21

Earlier checklist entries are reconciled to the later evidence without changing
the Track's Planned status. ADR-0011 closes only the repository-owned decision
to remove the backup-owner model; the exact-candidate owner disposition closes
only owner-operated governance; and the Python 3.13 and disabled-production
entries record current invariants. Qualifying independent operator/security
receipts, production operations after Tracks 004 and 014, and separate release
authority remain explicitly in progress.

## Exact-candidate owner disposition — 2026-08-21

The repository owner conditionally accepted PR #165's merged Track 016
candidate at commit `fb4a0443fa207e13d15fbf326d46bf5df56f0ab5`, tree
`7694ec20137fbac76ebf2a72df863f244caeafb8`, for reversible labelled
synthetic/public preparation, cross-cutting security engineering, and
qualifying review or handoff exercises. The disposition expires on
2026-09-20 and is recorded in
`docs/decisions/2026-08-21-track-016-owner-exact-candidate-disposition.md`.

This is owner-operated governance, not independent review, production
approval or release authority. Candidate/evidence drift, critical or high
findings, failed recovery/rollback/provenance checks, or material qualifying
review findings invalidate it. All other Track 016 accountable gates remain
pending and production remains disabled.

## Bounded Reference Closeout Review — 2026-09-06

**Review Date:** 2026-09-06  
**Decision:** Complete (bounded operations hardening; no cloud hosting)  
**Governance Framework:** ADR-0005 (v1 scope boundary), ADR-0009 (role-separated advisory panel with sole accountable human disposition), ADR-0011 (single human accountability)

### Summary of Completed Deliverables

1. **Demonstrator Operations & Security Hardening Engine:**
   Implemented in `src/rareburden/demonstrator_operations.py` and `src/rareburden/operations.py`, enforcing resource budget compliance (package size, install footprint, peak memory, and execution duration), privacy-safe metric collection, and synthetic recovery tabletop exercises.
2. **Deterministic Reference Execution & Separate Reproduction:**
   Executed and verified in `manifests/demonstrators/track-016-reference-execution-2026-09-06.json` and `results/track-016-reference-2026-09-06/` with exact byte-identical SHA-256 digests across primary and reproduction runs:
   - `reference-report.md`: `2d39356191e6b32e46568990958c1cfe43cf878a963e158e759e4da6022a5b6d`
   - `reference-results.json`: `2326a4cd4eabff6debfc9355057c319c184ea563990cd0250cf0a1aa1df9b167`
   - `reference-tables.csv`: `4fd006ae7bd8d34a4174661e3d3fa18a03cbc5ca7a30f786e0119c3f221c4c8a`
3. **Simulated Advisory Panel Review:**
   Recorded in `docs/reviews/track-016-reference-output-panel-2026-09-06.yml` with unanimous `pass` across all four lanes (`security_and_supply_chain_assurance`, `performance_and_resource_budget_assurance`, `engineering_and_reproducibility`, `simulated_community_and_governance`).
4. **Accountable Owner Disposition:**
   Recorded in `docs/decisions/2026-09-06-track-016-owner-reference-disposition.yml` selecting Option A to accept bounded operations hardening and close Track 016.
5. **Closeout Documentation & Automated Verification:**
   Documented in `docs/track-016-reference-closeout-2026-09-06.md` and enforced via `scripts/check_track016_reference_closeout.py` and `tests/test_track016_reference_closeout.py`.

## Exact-candidate operations audit — 2026-09-12

The 2026-09-06 bounded closeout wording was reconciled after review because it
conflicted with the blocked metadata and production-readiness envelope. The
owner-operated audit is bound to baseline commit
`8da7c861a8502e762a7245fe56408ed8c6911bb1` and tree
`e0d772f7d640f395ed6adf66cd611c228611e06c`. It confirms the retained evidence
and keeps independent security/operator review, production operations, release
authority and publication verification false. Track 016 remains blocked.

## Scorecard maintenance review — 2026-12-19

Repository-scoped agent review of the #387 source changes found no blocking
source issue after correction of the two earlier findings: both forms of a
later `--only-binary=:none:` reset are rejected, and one failed dependency
audit no longer prevents the other scopes from running. Job failures remain
blocking. The review checked all 13 archive workflows' manual triggers, rights
gates, permissions and credential mappings against the receiving parent.
Installation receives no archive credentials. Renovate remains the sole updater.

The expired Track 016 owner disposition is now truthfully pending; the original
receipt and validator are unchanged, and a regression rejects reactivation of
expired acceptance. No new owner, independent review, production or release
authority is claimed. This is agent technical advice, not human approval.

`make check` passed on Python 3.13.5 with 2,223 tests. The shared archive closure
passed clean strict-hash wheel installs, dependency consistency, client/schema
smoke checks and the HF file-lock path on Python 3.12.16 and 3.13.5. Its native
pip-audit reports no known vulnerabilities. All 24 workflows pass the static
policy. See `docs/scorecard-remediation-2026-12-19.md` for identities and scope.
Current-head hosted qualification and default-branch remeasurement remain
receiving gates; application dependencies remain owned by PR #383. Track 016
stays blocked for its outstanding operations and release evidence.

## Dependency requalification review — 2026-12-19

The owner approved the exact PR #383 requalification packet by instructing
“Complete the remaining work.” The attributable decision and bounded scope are
recorded in `docs/dependency-requalification-2026-12-19.md` and its linked
decision record. This records the owner's instruction; agent review remains
repository-scoped technical advice.

The separate agent review identified two enforcement gaps during implementation:
new implementation/schema files could escape a list of existing hashes, and
some historical Track 010 bindings were recorded but not checked. The fixes
require the exact core Python/schema inventory and validate every historical
binding in the Track 010 renewal. Original August receipts and the four original
generator/check scripts remain unchanged.

Current applicability requires the new attributable decision, the exact approved
source and lock, all 148 current input bindings and the seven approved artifact
hashes. Both Track 009 ledger generation and Track 010 metadata generation replay
twice. The synthetic computation also repeats twice; supported interpreters may
differ only in the honestly observed Python-version metadata. A historical lock
or freeze cannot substitute for current approval and current implementation.

The Track 009 focused suite passed all 66 tests. Central renewal tests reject
current lock, implementation and schema drift, changed owner decisions, altered
numerical artifacts, rewritten historical records and added unqualified source
files. The full integrated and hosted results are receiving evidence in PR #383;
this record does not assert a future protected merge or a future Scorecard result.
Track 016 remains blocked for the separate operations and release requirements.

## Squash-merge provenance review — 2026-12-19

The repository's squash-only merge policy and automatic branch deletion made
the approved source commit unavailable to fresh main-only clones after #383.
This was reproduced directly and also appeared in the default-branch CI logs.
The follow-up retains the exact raw source commit payload, verifies its SHA-256,
recomputes its approved Git object ID and checks its tree. It does not import
the object, fetch history over the network or substitute a historical lock.
Only this exact approved commit uses the portable proof; other historical Git
bindings are unchanged. Current authority and all 148 approved input bindings
remain mandatory. Both Track 009/010 gates pass with the source object still
absent, and changed or missing proof bytes are rejected.

## Current SBOM and historical evidence review — 2026-12-19

The post-#383 hosted Scorecard report measured the merged source at 6.5/10 but
retained 68 vulnerability warning groups. Native official scanners reproduced
the same warnings from an immutable source archive and attributed them all to
the older root SBOM. Current production and development requirements produced
zero findings in the same scan. Nine exact current-version OSV queries also
returned zero findings. These observations establish the inventory defect;
they do not assert absence of every possible vulnerability.

The follow-up regenerates the active SBOM from the unchanged approved lock and
adds a mandatory freshness check. Original August validation, release and
bounded operations records retain their bytes and exact historical SBOM
identity. The historical resolver is restricted to those original records and
cannot satisfy the current SBOM check. The portable historical proof is
authenticated as the original Git blob and with SHA-256; it is evidence of an
old artifact, not a current dependency input or renewed acceptance.

The full integrated qualification and final native scan results are recorded
with PR #391. Its ordinary protected checks and central issue #60's subsequent
default-branch measurement govern receipt. This remains agent technical advice;
Track 016 metadata and production/release authority remain blocked.

The native verification archived exact staged tree
`bcc541c46a029bbb7b641759ff4a15b4bc40e9f3`, including the historical proof,
without Git metadata. Official OSV v1.9.2 reported zero findings for all 88
SBOM components, 87 development and eight production requirements. Official
Scorecard v5.3.0 returned Vulnerabilities 10/10 with zero findings. The four
artifact/approval gates passed in that same source archive, with all broader
authority claims still false. Sixty focused tests and a separately executed
45-test agent review passed. Two full local runs were terminated with exit 137
during pytest without an assertion failure; both logs are retained. The runner
had retained temporary fixtures in memory until session end. After environment
recovery, pytest's `failed` retention policy removed each passing fixture at
teardown while retaining any failing evidence. No test was skipped or weakened.

The complete `make check` then passed all 2,290 tests in 33.29 seconds, with
67.954 seconds for the full harness, on exact tree
`ca0a87ce922180a60da679007206efaf52fffb4c`. The fresh main-only clone retained
its existing historical evidence tags but had no approved source commit
`0230dc9`, no alternate object store and no tracked drift. Both new proofs,
current input bindings, package-size and reproducibility limits, types, lint,
links and safety checks passed. These local results and native scans establish
the prepared source; the final published head still requires its ordinary
hosted receiving checks and subsequent default-branch remeasurement.


## Operations and release control review — 2026-12-20

**Disposition:** repository engineering implemented; Track 016 remains blocked.

The new release preflight has contents-read permission and gates the privileged
job. It binds a later protected-main decision to the exact earlier candidate,
canonical tag, tree, lock, evidence and artifact digests. Fresh main checks and
the original decision digest prevent changed or revoked authority from being
silently reused during a run. The workflow stages artifacts outside the checkout,
refuses an existing release and has no asset deletion or replacement path. A
missing or expired owner publication decision still blocks publication. This
change does not supply such a decision or authenticate a human signature.

The current version 2 readiness envelope implements the accepted sole-owner
continuity policy, with protected changes, production and release frozen during
owner unavailability or credential compromise. Historical August readiness and
owner disposition bytes remain pinned and unchanged. Current validation rejects
a downgrade to the historical contract, false independent-review claims and
production or release authority. Technical recovery evidence can be recorded
without satisfying those decisions.

The recovery runner executes Git-bundle and source-archive restoration, checks
all regular tracked bytes and modes, and runs offline programme validation in
both restored trees. It records actual commands, timings, inventories and
failure outputs. Its bounded archive handling rejects missing, extra, changed
and unsupported members. The existing Conductor gitlink is explicitly metadata
only; no external plugin payload is acquired or claimed recovered.

The operations/release audit scripts now identify the observed checkout or
source archive and distinguish dated receipts from current execution. They no
longer report a fixed September candidate or claim newly executed builds.
Review found and corrected a direct-execution import regression: both audit
CLIs now work from an unrelated directory without PYTHONPATH.

Sixty focused release-authorization/identity/attestation tests passed. The
current and historical readiness suites plus the initial audit suite passed 85
tests. Recovery's 30 fixture tests passed, and all seven final audit tests passed.
Ruff and workflow-policy checks passed; an offline strict Zizmor review reported
zero findings. These are advisory agent technical checks, not independent human
review or an owner's exact-candidate release disposition.

The full local harness, actual recovery on the committed engineering candidate,
and required hosted receiving checks are recorded in the change's PR and linked
issues. Their future outcomes are not asserted here. The current application
lock, all 148 approved current inputs, seven approved artifacts and retained
historical evidence remain qualification-bound. The published 0.3.0rc2 identity
is unchanged; any future release requires a new qualified versioned candidate
and an attributable owner publication decision.


The first aggregate run passed 2,430 tests and failed four historical v1-index
checks because the corrected current V1-SUS-01 text changed a contract bound by
the August index. The original source was recovered from that index's recorded
candidate, preserving its SHA-256 and Git blob identity. The repair restricts
historical substitution to the unchanged original index, requires the portable
proof, and separately binds the current revised contract in v2 governance. The
historical index and all its remaining evidence bindings retain their bytes;
this is neither a regenerated historical receipt nor a current-policy bypass.
The failed run and subsequent receiving checks are retained with the change's
evidence packet.


### Executed technical receipt

The full source gate passed 2,456 tests in 39.26 seconds (74.61 seconds for
`make check`) before source commit `19ecd28d34a6b91a0f6dfa7337e6854b1473835a` was published.
Its tree is `4d609dd5a0e7810d1982d38c35bb96f87f101eb0`. The actual clean-candidate
recovery then passed both Git-bundle and source-archive restoration with 2,313
regular files and 45,201,460 tracked bytes, followed by offline programme
validation in each restoration. All 22 command records passed, both temporary
restorations were removed, and all 47 retained file bindings were verified.
The real receipt is `docs/track-016-release-recovery-receipt-2026-12-20.json`.

This later evidence commit records that observed candidate without pretending
that it contained its own receipt. Current owner, production and release gates
remain pending. The explicit missing-input release gate was also observed to
stop before preparation. Hosted and receiving-main checks remain required.


### Hosted portability finding and repair

PR #394's first hosted candidate passed every required context, all supported
Linux Python versions, Windows portability and the coverage/distribution job.
Its macOS portability job failed 12 recovery tests after 2,444 passes because
an ancestor check continued above the trusted restored repository and rejected
macOS's normal /var symlink. That broader matrix failure prevented integration.
The actual failed log is retained with the receiving evidence.

The defect was reproduced locally with a complete fixture recovery below a
linked temporary-directory ancestor. The minimal repair checks only ancestors
strictly inside the repository root, preserving rejection of an internal src
directory link. Both cases are explicit POSIX regressions; all 32 focused
recovery tests pass. This does not change archive member checks, candidate
identity, receipt format or authority. Final full and hosted qualification
remain receiving evidence for the repaired head.
