# Offline repository recovery qualification

The recovery runner produces agent-executed technical evidence for a clean,
committed repository candidate. It restores a Git bundle and a source archive,
verifies their tracked contents and runs the existing offline programme validator
in both restorations.

This exercise grants no owner acceptance, independent review, production
authorization or release authorization. Those four claims remain false in every
receipt. It does not exercise a deployed service, recover credentials, establish
custodian capability or authorize a tag. The readiness record keeps technical
recovery evidence separate from those decisions.

## Execute on the committed candidate

Use the existing locked development environment, with Git and the programme
validation dependencies already installed. From the repository root:

    python scripts/check_release_recovery.py \
      --root . \
      --output outputs/release-recovery \
      --commit <exact-candidate-commit> \
      --tree <exact-candidate-tree>

The optional commit and tree arguments must match HEAD. Without them, the runner
records the exact committed HEAD and tree it observes. The root must be the top
of a clean checkout, including the index and untracked files. Shallow history,
missing Git objects and alternate object stores are rejected. Commit the
candidate before running this command; do not treat a working-tree test as
candidate qualification.

The output directory must be new or empty. Within the repository it must be an
ignored directory below outputs/ without a collision with tracked content. A
new or empty external directory is also supported. Existing evidence is never
overwritten. Temporary restorations use the platform temporary directory;
TMPDIR can select a bounded task-specific location on POSIX systems.

The Makefile target accepts RECOVERY_OUTPUT for the same output argument.
For a second run, select a fresh directory, for example:

    make release-recovery-check RECOVERY_OUTPUT=outputs/release-recovery/run-2

Reusing a nonempty output directory fails without changing the earlier receipt.

## What the runner checks

1. Resolve the clean candidate commit and tree and enumerate every tracked
   regular blob, Git object identity, executable mode, byte length and SHA-256.
2. Create a self-contained Git bundle for HEAD and its reachable history, verify
   it with Git, and clone it without submodule initialization or network access.
3. Check out the exact candidate and compare its tree and complete tracked
   inventory with the original.
4. Create a source archive for that commit. Validate its commit marker, member
   names, types, inventory, sizes and modes before writing each regular file.
   Traversal, symlinks, hardlinks, special files and unexpected or missing
   entries are rejected. The runner never calls unrestricted archive extraction.
5. Run the following existing command separately from each restored tree, using
   that tree's source package:

       python -m rareburden validate-programme --root <restored-root> --json

6. Recheck both inventories after validation, confirm the original candidate
   remains clean and unchanged, and remove both temporary restorations.

The runner invokes only local Git operations and offline programme validation.
It disables Git network protocols and package-index acquisition in child-command
configuration. This is a bounded command contract, not operating-system network
isolation. No source acquisition or controlled-data command is invoked.

On POSIX systems the exercise also checks executable permission bits on restored
files. On Windows, it verifies the Git index and archive executable-mode metadata;
the receipt does not claim a POSIX filesystem permission check.

## Existing gitlink scope

The repository contains the Conductor plugin gitlink at
.agents/plugins/conductor, Git mode 160000, object
6e8f9a860bcdd6a2c423473c12e745200688c633. The runner verifies that exact metadata
in the bundle restoration and records the empty directory marker in the source
archive. It does not initialize, fetch or restore the plugin payload. The receipt
lists that payload as excluded and records gitlink_payload_recovered as false.
Unknown gitlinks and changes to this recognized identity are rejected until the
bounded runner's scope is deliberately reviewed.

Ignored and untracked files, credentials, controlled data and deployed services
are outside the recovery inventory. This is a repository backup and restoration
exercise, not evidence that every component of an operational deployment has
been recovered.

## Retained evidence and its interpretation

The output contains:

- receipt.json: exact candidate, environment, actual timings, command records,
  restoration results, exclusions and explicit false authority claims;
- inventory.json: the complete tracked regular-file and gitlink inventory;
- candidate.bundle and source.tar.gz: the actual locally created recovery inputs;
- commands/: stdout and stderr for every recorded command, each bound by its
  SHA-256 and byte count in the receipt.

Unsafe preconditions are rejected before creating an evidence directory. A
failure after output activation preserves a failed receipt, command logs and
any completed backup artifacts. It never converts a failed command into a pass.
The runner limits regular tracked contents and each retained archive to 64 MiB,
the Git object store to 64 MiB, the file count to 20,000 and individual commands
to 120 seconds. A larger candidate needs an explicit engineering review of
these execution limits.

The validate_receipt helper checks the receipt's type, exact candidate, command
and restoration bindings, and lack of authority claims. It does not re-execute
the exercise or authenticate an untrusted author. A consuming readiness record
must pin the exact SHA-256 of an actually executed receipt. Supporting archives
and logs remain with the original evidence packet; copying a receipt into the
repository does not require duplicating those binary artifacts.

The focused tests use small, explicitly labelled fixture repositories. A passing
test suite establishes runner behavior; only a later successful invocation on
the actual clean committed candidate provides recovery evidence for that
candidate.
