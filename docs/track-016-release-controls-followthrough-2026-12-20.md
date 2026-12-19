# Track 016 operations and release followthrough

**Date:** 20 December 2026  
**Scope:** repository-owned release controls and bounded recovery preparation  
**Issues:** rareburden-commons #15 and #260; repository-standards #60 remains complete

## Findings and decisions

The accepted single-person operating model, ADR-0009 and ADR-0011 govern current
repository review and continuity. `edithatogo` is the sole accountable human;
agents provide technical advice. The dated August readiness document still
required a proposed backup role that the accepted policy superseded. Its
original bytes and expired disposition remain historical evidence. A new dated
version describes current preparation without appointing another owner or
renewing acceptance.

The release workflow previously checked tag identity and the preparation
harness, but did not consume an exact-candidate owner authorization before its
privileged job. Its existing-release path also deleted assets and uploaded with
replacement enabled. Those behaviours conflicted with the existing release
policy and immutable-release promise. This repair enforces the accepted policy;
it supplies no new release decision.

The operations and release metadata audit scripts emitted a fixed September
commit/tree, and the release audit reported two builds and a passed reproduction
without executing them. Updated audits identify the actual inspected checkout
separately from dated evidence, report whether that checkout is clean, and make
no current build, recovery or owner-acceptance assertion. Source archives cannot
inherit an enclosing checkout's Git identity.

Updating the current continuity criterion exposed an August evidence index that
pins the original acceptance contract. The original index and contract remain
historical: its narrowly authenticated Git-blob proof supplies the exact original
bytes, while the current readiness envelope separately binds the revised live
contract. Current policy cannot be satisfied by the historical backup-role text,
and the historical index cannot be relabelled as current release acceptance.

## Options, trade-offs and recommendation

For current governance, a forward version preserves historical hashes and
makes current requirements explicit. Editing the dated envelope in place would
break the evidence that refers to its old bytes. The selected implementation
keeps explicit historical validation and requires the current version for
current readiness checks.

For release authorization, a later decision record on protected `main` can
identify the earlier frozen candidate without a circular commit hash. A
separately signed detached approval could provide another trust mechanism but
would require a new signing and verification arrangement. The selected approach
uses the existing protected repository and owner-decision process, checks the
candidate and evidence identities, and rechecks current authorization before
publication. A repository decision is not represented as a cryptographic owner
signature or independent human review.

For recovery, an executing local drill provides current technical evidence.
Existing synthetic examples and historical receipts continue to describe their
own scope. The new drill restores a Git bundle and source archive, compares
tracked bytes with the candidate inventory, and runs offline programme
validation in the restored trees. The uninitialized Conductor plugin gitlink is
recorded by exact identity; its external payload is not fetched or claimed as
recovered. Agent execution remains labelled repository technical evidence.

## Current enforcement

- The current readiness envelope is
  `docs/track-016-production-release-readiness-2026-12-20.yml`.
- `make release-prepare` runs the applicable preparation, package and recovery
  checks without granting authority to publish. Generated coverage and JUnit
  outputs go under ignored `outputs/` so preparation preserves the clean source
  required by subsequent identity checks.
- `make release-check` requires explicit candidate authorization before
  preparation and checks rebuilt artifacts against the decision afterwards.
- The release workflow has a read-only authorization preflight. Its privileged
  job depends on that result and rechecks authorization before publication.
- Existing releases are never deleted or replaced by this workflow. A repeat
  attempt against an existing release fails without changing its assets.
- Recovery output records the observed receipt, inventory, bundle, archive and
  command logs. A successful drill does not establish production environment,
  independent reviewer or owner acceptance.

Detailed instructions are in [release-authorization.md](release-authorization.md)
and [release-recovery.md](release-recovery.md).

## Applicability and remaining decision

For a bounded synthetic prerelease, the accepted process uses advisory review,
separately executed technical reproduction, recovery evidence, applicable source
facts and the sole owner's exact-candidate decision. Independent-review,
custodian, clinical, community and production claims remain evidence-bound when
those capabilities are proposed.

The existing [v0.3.0-rc.2 release](https://github.com/edithatogo/rareburden-commons/releases/tag/v0.3.0-rc.2)
was published on 1 August 2026 from commit
`9c52e147e9567e8481cf438c08f3babf0e74faaa`. Current source still declares
`0.3.0rc2`; later code and distributions cannot be published by reusing that tag
or replacing its assets. A future release needs a new version/tag and a new
qualified candidate. The prior specific do-not-release disposition is retained;
the earlier general owner intent is not approval of a different candidate.

Track 016 and issue #260 remain blocked for applicable acceptance and the release
decision. The historical September audit files, August receipts, published
release, application lock, scientific inputs and approved dependency
qualification remain unchanged. No new credentials, paid runner, release tag,
publication or production execution is part of this repair.

## Verification and receiving evidence

Focused negative tests cover authorization identity and expiry, preservation of
published assets, recovery failures, governance/history drift and accurate
metadata-audit identity. The full harness and required hosted checks must pass
on the receiving change before ordinary protected integration. Actual command
receipts and final commit/tree identities are retained with the receiving PR
and linked issues; this document does not claim a future run.


## Executed engineering-candidate recovery

The clean committed implementation at `19ecd28d34a6b91a0f6dfa7337e6854b1473835a`, tree
`4d609dd5a0e7810d1982d38c35bb96f87f101eb0`, passed the actual recovery drill. Both
bundle and source-archive restorations matched 2,313 regular tracked files
(45,201,460 bytes) and separately passed offline programme validation.
All 22 recorded commands succeeded; temporary restorations were removed.
The recognized Conductor gitlink was verified as metadata only.

The exact [recovery receipt](track-016-release-recovery-receipt-2026-12-20.json)
is retained with SHA-256 `b96e7bc398fd91207eaa1bcc9d6d93a120694dfdd6b15f19e9755218b57c36b5`. Its
supporting bundle, archive, inventory and command logs are retained in the
receiving evidence packet. The receipt describes the earlier committed
engineering candidate; this later evidence record is not part of that candidate.
Technical evidence is now recorded in readiness, while owner acceptance,
production and release authorization remain pending.

The implementation passed the complete local `make check` with 2,456 tests.
An actual invocation of `make release-check` without the required release inputs
stopped at its authorization prerequisite, before preparation. Hosted checks and
receiving-main identity are recorded with the PR and issues after execution.


## Hosted portability correction

The first hosted candidate exposed a macOS recovery-path defect: the checker
inspected filesystem ancestors above the trusted restored repository and
rejected the system /var symlink. The repair limits that check to paths inside
the repository. A real fixture round trip through an external linked temporary
ancestor now succeeds, while an internal source-directory symlink still fails.
The original failure and final receiving results are retained with PR #394.
