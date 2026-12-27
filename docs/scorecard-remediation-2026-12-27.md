# Scorecard remediation — 19 December 2026

## Scope and decision

This is bounded repository security maintenance for
[repository-standards issue #60](https://github.com/edithatogo/repository-standards/issues/60),
received through [PR #387](https://github.com/edithatogo/rareburden-commons/pull/387).
Application security updates were received through
[PR #383](https://github.com/edithatogo/rareburden-commons/pull/383).
The source-proof and current-SBOM follow-up is
[PR #391](https://github.com/edithatogo/rareburden-commons/pull/391).
The accountable owner remains `edithatogo`; agent review is technical advice,
not independent human review, release authority or an owner decision.

The chosen repairs address observed dependency-install and licence findings.
Adding a second maintainer, artificial review activity or a release solely to
raise a score would not address those risks. Existing least-privilege tokens,
protected checks, manual archive controls and source-rights conditions remain
authoritative. No new credential or paid service is needed.

## Observed baseline

Official Scorecard v5.3.0 measured main commit
`dc8ad0f1db8d1cf9f5e701cb9a6228929f5a8428` at 6.2/10 on 16 December and
6.1/10 on 18 December. The only changed check was Maintained, from 3 to 1,
as activity aged outside the 90-day window. The source had not changed.
The complete reports, timestamps and artifact identities are retained in the
[persistent evidence record](https://github.com/edithatogo/repository-standards/issues/60#issuecomment-7842253162).

| Finding | Decision | Receiving candidate |
|---|---|---|
| Vulnerabilities: 0/10, 68 advisory records | Qualify and receive the existing consolidated application dependency update. Do not infer its default-branch status from its candidate audit. | #383 |
| Pinned-Dependencies: 6/10, 13 pip commands without hashes | Share one complete archive-tool closure with mandatory hashes and wheels, then maintain and audit it. | #387 |
| License: 9/10, incomplete Apache text | Restore the complete declared software licence and retain the copyright and separate data terms. | #387 |

## Archive-tool closure

`.github/requirements/archive.in` declares `huggingface-hub==0.36.0` and
`jsonschema==4.26.0`. Native uv 0.13.15 generated `archive.txt` with 19 package
records and 422 distribution hashes. Its SHA-256 is
`5479e5a05fd6fa65984376a8c3d9d36518c139156122941f3d930e52baa50053`.
Regenerate with:

```sh
uv pip compile .github/requirements/archive.in --universal --python-version 3.12 --generate-hashes --default-index https://pypi.org/simple --output-file .github/requirements/archive.txt
```

All 13 archive and metadata workflow installations use
`--require-hashes --only-binary=:all:` and the same closure. The HPO metadata
workflow installs before the step receiving `HF_TOKEN`. Licensed portal work
still requires `terms_confirmed`; other manual triggers, rights decisions and
secret mappings are unchanged. Validation did not dispatch archive, metadata
publication or promotion workflows.

The existing audit workflow includes the archive closure. Each audit runs after
successful environment setup even if another audit scope fails; no failure is
suppressed. Renovate's `pip-compile` manager matches only this generated lock,
using its native uv header and `.in` source. The application's existing lock
exports and PR #388's dashboard migration remain separate.

The literal pip-command policy rejects missing hash enforcement, missing
wheel-only enforcement and either form of a later `:none:` reset. This is a
static guard for literal install commands, not a general shell interpreter.

## Licence and readiness correction

The full [Apache 2.0 text](https://www.apache.org/licenses/LICENSE-2.0.txt)
has source SHA-256
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
Inserting the existing copyright into its appendix gives repository LICENSE
SHA-256 `87ad591e42248f9608400e987ba5347da51b239268751cdc76cdd79e584bc137`.
This restores the already-declared software licence; `LICENSE-DATA.md` is
unchanged.

The Track 016 live readiness record incorrectly claimed that a disposition
expiring on 20 September was satisfied. It now reports `pending` and
`exact_candidate_owner_disposed: false`, preserving the old receipt and exact
candidate as expired history. The validator already supports this state and
was not weakened. A regression test proves expired acceptance is still rejected.
Production, independent operator/security review and release remain gated;
Track 016 remains blocked.

## Validation and remaining acceptance

Fresh strict-hash wheel-only installs, dependency consistency checks, required
Hugging Face imports and JSON Schema validation passed on Python 3.12.16 and
3.13.5. The selected filelock 4.7.0 also passed Hugging Face's offline
`WeakFileLock` acquisition/release path on both. Python 3.14 wheel resolution
passed as a dry run; this is not an execution claim.

Twenty focused harness tests and eleven Track 016 readiness tests passed.
The workflow policy passed all 24 workflows. Agent review found that the
earlier wheel-policy reset and skipped-audit findings were resolved and that
manual execution, rights gates and credential boundaries were preserved.
`make check` passed on Python 3.13.5, including all 2,223 tests, programme and
candidate contracts, deterministic packaging, synthetic reproducibility,
performance/memory budgets, typing, lint, formatting, links and repository
safety. The runtime generator and checker covered 801 assets. Native
`pip-audit --require-hashes -r .github/requirements/archive.txt` passed on
Python 3.12.16 with no known vulnerabilities. The system Python 3.13 audit
attempt lacked `ensurepip`; the successful 3.12 retry used the same lock bytes.
Current-head hosted checks remain required before integration.

## Received work and measured remaining finding

PR #387 merged at `f4d7c5e10078270938f952d1a3b764b22e565dff` after its
protected checks passed. The official Scorecard run on that exact default
commit measured 6.4/10, with Pinned-Dependencies and License both 10/10.
The prior 68 vulnerability warning groups remained.

PR #383 then merged at `1f4240011f09be59a384319502512bd3b2731bb6` after
all 15 applicable hosted checks passed. Its exact input, artifact and owner
decision bindings are documented in
`docs/dependency-requalification-2026-12-19.md`. Production, development and
archive dependency audits passed. The five superseded donor PRs #378–382 are
closed, with receiving evidence added to each. The incidental donor
python-discovery 1.9.15 update was not part of the approved closure; 1.9.14
remains.

The official Scorecard run `50470516126`, job `155730304857`, measured exactly
`1f4240011f09be59a384319502512bd3b2731bb6` at 09:26:17 UTC on 19 December:
6.5/10 overall, both repaired source checks at 10/10, and Vulnerabilities at
0/10 with the same 68 warning groups. A native official OSV v1.9.2 scan of the
immutable source attributed all of them to the root SBOM's older versions.
The current requirements files had zero findings in that same scan. The native
Scorecard v5.3.0 vulnerability check independently reproduced the hosted result.

| Input in the native scan | Package records | Affected packages | Advisory groups |
|---|---:|---:|---:|
| Old `rareburden.cdx.json` | 82 | 9 | 68 |
| Current `requirements-dev.txt` | 87 | 0 | 0 |
| Current `requirements.txt` | 8 | 0 | 0 |

The 90 raw SBOM advisory records include aliases grouped into 68 displayed
warnings. Nine exact current-version OSV queries also returned zero findings.
These are observed database results, not proof that every security defect has
been eliminated. GitHub dependency-graph lag does not explain the reproduced
local finding.

## SBOM consistency and preserved history

The current root SBOM is a deterministic projection of the approved current
`uv.lock`. `make check` now requires `sbom-check` so a future dependency update
cannot leave the committed inventory stale. Current inventory drift remains a
failure even when the historical evidence is intact.

The August validation/release and bounded operations receipts retain their
original bytes. Their historical SBOM identity is resolved only within those
dated records, using authenticated historical bytes with the original Git blob
identity and SHA-256. This resolution does not supply current dependencies,
alter old approval or artifact hashes, suppress an advisory, or exclude current
scanner inputs. Portable proof permits checking that historical artifact in a
source archive without importing Git objects or fetching evidence online.

The separate squash-merge source proof preserves the exact approved source
commit when GitHub deletes the merged branch. All 148 current input bindings,
the seven proposed artifacts and the owner decision remain enforced. The
proof-only follow-up passed 2,269 tests in a fresh clone with that source commit
absent; the integrated inventory follow-up requires its own full qualification.

PR #391's protected receiving checks and a fresh default-branch Scorecard run
remain required. The final report and issue disposition belong to central
issue #60. Track 016 operations/release issues remain open for their separate
acceptance boundaries.

### Native verification of the inventory repair

The exact staged tree `bcc541c46a029bbb7b641759ff4a15b4bc40e9f3` was archived
with both portable proofs included and without Git metadata. Official OSV
v1.9.2 reported zero findings across 88 SBOM components, 87 development
requirements and eight production requirements. Official Scorecard v5.3.0's
Vulnerabilities check returned 10/10 and zero existing vulnerabilities.
These native file-based results do not replace the final hosted full report.

In the same source archive, the current SBOM, historical artifact, Track 016
bounded operations and central approval checks all passed. The central check
authenticated 148 current inputs, seven proposed artifacts and eight historical
records; Track 016's five pending operations/release gates remained pending.
Sixty focused tests and a separate 45-test agent verification passed. The
historical proof must pass even in a warm Git checkout, and current inventory
drift fails even when that historical evidence is valid.

Current SBOM SHA-256:
`2084fa41d907fc715dc62a27a679f029d159a1c3ecc823702f52e90c4b39156e`.
Historical Git-blob proof SHA-256:
`c9e49efd9563ae2a07f6b8caf3f3fa602ec64d917cc2716ed62a21d5fa5eb033`.

The full integrated `make check` passed **2,290 tests** on exact tree
`ca0a87ce922180a60da679007206efaf52fffb4c` in a fresh main-only clone with
the approved source commit still absent. The run took 67.954 seconds, including
33.29 seconds for pytest. Two earlier local attempts were terminated with exit
137 and are preserved in the evidence. Recovery used pytest's normal per-test
cleanup of passing temporary fixtures; it did not remove tests or alter gates.
The final hosted receiving checks qualify the published follow-up head.
