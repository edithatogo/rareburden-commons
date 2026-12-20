# Rare disease evidence and denominators

## Start with local reconciliation
Run `node benchmarks/workbench-public/reconcile.mjs` from the repository root.
The default checks public evidence offline. Add `--json` for the source trail.
[Compare a new question](local/README.md) or inspect [current decisions](local/decisions.json).
Use Workbench only for a specific scientific uncertainty that could change an interpretation.
- [x] Add the local checks for the Track 017 methods exercise. Track 016 remains unchanged.

## Current public follow-up
Use `--question R4 --json` for the [follow-up evidence](selective/record.json).
- [x] Check the PHOENIX strata and mortality-adjusted analysis for the Track 017 exercise.
The default text shows this case first. JSON keeps the newer review in `current` and
preserves the historical array. See [verification](selective/README.md).

## Earlier exercises
- [x] Build the public, source-linked methods exercise for Track 017 review.
Track 016 owner disposition was expired at the baseline check. No readiness change is proposed.
Older studies are represented by bibliographic metadata and question or outcome classifications.
Aggregate effects in the new review are published estimates. No participant or small-cell data are included.
The paired-response example is synthetic. It checks which joint outcomes the margins can identify.
A repeated group, changing follow-up and co-treatment can all change the interpretation of survival.
The FDA and EMA survival summaries need reconciliation before reuse.

## Reproduce the checks
Use Node.js 26.15.0 and run node --test from this directory. No network access is required.
Use contradictions/data for the earlier three pairs. Direct and reviewed entries share an issue ID.
References resolve against the union of the two source lists. An addition can require a correction.
IDs are local to an edition. Multiple sources and reports can describe the same underlying study.
Earlier inputs, time logs, versions and joint checks are in the pinned [benchmark archive](https://github.com/edithatogo/searchright/tree/705d63e363ff3fa01293da81112730345f1c3641/benchmarks/workbench-public/editions/).
The archive preserves 17 and 18 December 2026 retrieval work. Exact times appear where recorded.
Source versions without an explicit date or edition remain unspecified. Source terms are unverified
unless recorded in the original. These files select public metadata and authored assessments by project.

## Scope
This public research snapshot was assembled on 18 December 2026 in Brisbane.
Edition names retain the original sequence. Use dates, cutoffs and locators within each record.
Unknown editions and unreported results remain unknown. External materials keep their own terms.
Source links support inspection. No new licence is asserted over the referenced materials.
This branch provides research examples only. It conveys no operational or scientific approval.
Run shasum -a 256 -c SHA256SUMS from this directory to check the public files.
