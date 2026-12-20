# Release authorization

Preparation and publication are separate operations. `make release-prepare`
builds and checks a candidate without granting authority to tag or publish it.
`make release-check` additionally requires a current, exact owner publication
decision. The current Track 016 readiness state remains preparation-only;
historical owner dispositions and dependency maintenance approval do not
satisfy this release decision.

## Supported scope

This control supports an explicitly authorized software prerelease with
bounded synthetic repository evidence. It rejects stable release, production
operations, controlled-data activation, empirical-validity claims, independent
human-review claims and external-authority claims. Those uses need their own
applicable evidence and separately reviewed controls. The sole accountable
owner is `edithatogo`; agent reviews remain labelled advisory.

The validator authenticates repository identities and file bytes. It does not
authenticate a human signature or turn an owner statement into publisher,
custodian, community, clinical or institutional authority. An authorization
file is an attributable owner decision admitted through protected repository
governance. Its source locator and statement must record the actual explicit
owner decision.

## Candidate and later decision

1. Prepare a new candidate with a previously unused version and canonical tag
   name. Run the full checks, repeated builds, owner-operated reproduction,
   recovery exercise, advisory review and scope/rights assessment. Retain the
   actual evidence and expected artifact sizes and SHA-256 digests.
2. Freeze candidate commit C and its tree. The candidate includes the release
   validator and workflow. Preparation evidence must identify that exact
   commit and tree; results for an older candidate remain historical.
3. Present the exact candidate, evidence, artifact hashes, permitted claims,
   exclusions and expiry to the owner. Do not infer publication permission
   from maintenance, preparation or an instruction to continue engineering.
4. After explicit approval, commit the authorization and evidence in a later
   protected-main commit A, with C an ancestor of A. Store the decision at
   `docs/releases/authorizations/<canonical-tag>.json`.
5. The authorized release tag identifies C. The workflow reads the decision
   from immutable A using Git, while C stays checked out. The decision never
   includes its own containing commit or its own digest, so no circular
   commit/tree hash is required.
6. Before any release action, freshly fetch main. The decision and all its
   evidence must still have identical bytes there. The workflow checks the
   same authorization digest and its expiry again before attestation and
   publication. Revocation, edits or expiry stop the run.

Existing release names and assets are never reused or overwritten. The
[existing `0.3.0rc2` release](https://github.com/edithatogo/rareburden-commons/releases/tag/v0.3.0-rc.2)
identity is already used; this repair does not authorize a replacement. A
version change also changes qualification-bound inputs and needs the
applicable current qualification. Do not silently reuse the December
dependency decision for changed source or lock inputs.

## Authorization contract

The JSON document has exactly these top-level fields:

| Field | Required value or binding |
|---|---|
| `schema_version` | `1.0.0` |
| `record_type` | `bounded_prerelease_authorization` |
| `repository` | `edithatogo/rareburden-commons` |
| `candidate` | Exact `tag`, `commit`, `tree`, `version`, `lockfile_sha256` |
| `owner_decision` | Attributable explicit owner action and validity window |
| `scope` | The explicit booleans below |
| `evidence` | All five role-labelled, hash-bound evidence bindings |
| `artifacts` | Exactly the five approved source/build inputs below |

The owner decision contains exactly `status`, `decided_by`, `action`,
`decided_at_utc`, `expires_at_utc`, `source_locator`, `source_statement` and
`rationale`. For publication, the first three values must be `authorized`,
`edithatogo` and `publish_bounded_prerelease`. The two timestamps must include
timezones, the decision cannot be in the future, and the expiry must still be
in the future. Pending, expired, missing or differently scoped decisions fail.
Source attribution and rationale must be nonempty and truthful.

Scope contains exactly these booleans:

```json
{
  "software_prerelease": true,
  "synthetic_repository_evidence": true,
  "stable_release": false,
  "production_operations": false,
  "controlled_data": false,
  "empirical_validity": false,
  "independent_human_review": false,
  "external_authority": false
}
```

Evidence roles are `preparation`, `owner_reproduction`, `recovery`,
`agent_review` and `scope_and_rights`, each exactly once. Each binding
contains `role`, repository-relative `path`, positive `bytes`, `sha256`,
`candidate_commit` and `candidate_tree`. A complete packet may serve several
roles without duplicating files. The evidence must be regular tracked files
at A and remain byte-identical on fetched main. The owner must assess its
substance and applicability; byte verification does not create missing
external evidence or make advisory agent work independent human review.

Each artifact binding has exactly `path`, `bytes` and `sha256`. Required
paths are:

- `dist/rareburden-<version>-py3-none-any.whl`
- `dist/rareburden-<version>.tar.gz`
- `rareburden.cdx.json`
- `examples/config/release-attestation-profile.json`
- `scripts/verify_release_attestation.py`

The read-only preflight checks the committed inputs and distribution digest
declarations. After preparation, the exact rebuilt distributions must match
those approved digests. Staged copies are checked again before publication.
Fresh checksums, provenance/SBOM attestations and the trusted-root snapshot are
derived verification evidence; they are not alternative release authority.

No actual authorization document is supplied by this implementation. Synthetic
test records exist only in disposable test repositories.

## Local checks and workflow boundary

On the clean tagged candidate, after fetching main, invoke the same gate used
by the workflow:

```sh
python -B scripts/check_release_authorization.py \
  --root . --tag "$RELEASE_TAG" \
  --authorization-commit "$AUTHORIZATION_REF"
```

`AUTHORIZATION_REF` must be a full 40-character commit, not a branch name.
Add `--expected-authorization-sha256` to require a previously checked decision,
and `--check-artifacts` after building. `--staging-dir` verifies copied
publication inputs. `--check-release-absent` makes a read-only GitHub API
request: only a definite not-found response passes; an existing release,
permission failure or uncertain response stops the action.

The workflow still triggers only on version-tag pushes. Its first job has
only contents-read permission. The build/attestation/publication job depends
on that successful gate, retains the release environment, and rechecks the
same decision after checkout, before attestation and immediately before
publication. Full action pins and non-persistent checkout credentials remain.

Generated validation reports stay under ignored preparation output paths.
Publication staging stays in runner temporary storage, preserving clean
source identity for the final checks. Only the explicitly listed assets are
published. The inner attestation checksums use `ATTESTATION_SHA256SUMS`, so
they cannot collide with the main `SHA256SUMS` release asset.

Publication uses create-only semantics with an existing verified tag, marks
the result as a prerelease, and does not select it as the latest stable
release. There is no delete, asset-clobber or upload-to-existing-release path.
GitHub release creation and asset transfer are separate requests; a failed
attempt may leave a draft or partial release. Reruns fail if that identity
already exists. Any recovery from that state needs an explicit owner decision;
the workflow does not erase or rewrite it automatically.

References: [release policy](release-policy.md),
[single-owner operating model](decisions/2026-09-08-single-person-repository-operating-model.yml),
[GitHub CLI release creation](https://cli.github.com/manual/gh_release_create),
and [GitHub token permission guidance](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token).
