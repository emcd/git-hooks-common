# git-hooks-common

🪝 **Shared Git hook scripts for pre-commit and vendored template fleets.**

This repository provides the Git hooks shared by the Python, Rust, and
documentation templates. Its first hook is a pre-push guard that rejects
`fixup!`, `squash!`, and `amend!` commits before they reach `master` or a
`release-*` branch, so autosquash stacks are folded before merge. Under
managed pre-commit use, however, the guard judges only the first presented
update of a push: later updates in a multi-ref push are unexamined, and
creations may be unpresented or presented with synthesized ranges that can
revisit merged side history. Those limits are stated precisely in the
checker docstring (`scripts/check-fixup-push.py`, lines 14–33). The guard
is an early warning only: `--no-verify` bypasses it, and branch protection
remains the authoritative control.

## Key Features ⭐

- **Protected-branch fixup guard** — rejects `fixup!`, `squash!`, and
  `amend!` commits in the first presented update of a push to `master` or
  a `release-*` branch, so autosquash stacks are folded before merge.
- **Dual consumption** — reference the hook directly by pinned pre-commit
  revision, or vendor a copy whose SHA-256 is pinned in `SHA256SUMS.txt`
  for hermetic template consumers.
- **Pilot retirement utility** — removes only known whole pilot payloads,
  refusing customized copies intact and leaving other legacy hooks such
  as Git LFS undisturbed.

## Usage 💡

Consumers that use pre-commit directly reference this repository by a
pinned revision and enable the hook at the `pre-push` stage:

```yaml
repos:
- repo: <repository-url>
  rev: <pinned-revision>
  hooks:
  - id: check-fixup-push
```

Install the `pre-push` hook type once per clone:

```sh
pre-commit install --hook-type pre-push
```

Template consumers instead vendor the checker verbatim and wire it as the
first regular pre-push hook. Verify the canonical source against the
pinned hashes in `SHA256SUMS.txt` from this repository root first, then
copy the checker and compare the copied destination byte-for-byte:

```sh
sha256sum -c SHA256SUMS.txt
cp scripts/check-fixup-push.py <template-root>/.auxiliary/scripts/
cmp scripts/check-fixup-push.py <template-root>/.auxiliary/scripts/check-fixup-push.py
```

Then declare the hook in the consumer's pre-commit configuration:

```yaml
- id: check-fixup-push
  name: 'Check: No Fixup Commits (Protected Branches)'
  stages: [pre-push]
  fail_fast: true
  language: system
  always_run: true
  pass_filenames: false
  entry: python3 .auxiliary/scripts/check-fixup-push.py
```

The installer script is migration-only material for clones that installed
the guard into the legacy slot during the pilot phase; templates do not
vendor it, and new installations must not use it. To retire a known pilot
install while leaving other legacy hooks intact, run its retire mode while
no push is in progress, from the clone root, pointing at this repository's
script. Retire mode removes only a destination whose bytes are a known
whole pilot payload — the bundled checker's exact bytes or a recorded
pilot digest — and refuses customized copies, even ones mentioning the
guard, without mutation for manual reconciliation:

```sh
python3 <git-hooks-common>/scripts/install-fixup-guard.py --uninstall
```
