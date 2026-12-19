# Scorecard remediation — 19 December 2026

## Scope and decision

This is bounded repository security maintenance for
[repository-standards issue #60](https://github.com/edithatogo/repository-standards/issues/60),
received through [PR #387](https://github.com/edithatogo/rareburden-commons/pull/387).
Application security updates remain in the existing
[PR #383](https://github.com/edithatogo/rareburden-commons/pull/383).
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

No post-integration Scorecard improvement is claimed here. Issue #60 closes
only after receipt of the selected source work and a new measured report or
an evidenced measurement deferral. Track 016 operations/release issues remain
open for their separate acceptance boundaries.
