# git-hooks-common

Shared Git hook scripts for the emcd template fleet (Python, Rust, and
documentation templates). Template lanes vendor pinned copies of these
scripts by SHA-256 (see `SHA256SUMS.txt`) so consumers stay hermetic;
direct pre-commit consumption via `.pre-commit-hooks.yaml` is also
available and carries identical semantics.

## Fixup guard (`scripts/check-fixup-push.py`)

Rejects `fixup!`/`squash!`/`amend!` subjects in the pushed update
pre-commit presents, for `master` and `release-*` branches.
First-presented-update semantics, stated precisely in the checker
docstring: ordinary presented updates check old..new; later updates
in multi-ref pushes are unexamined; deletions are ignorable;
creations may be unpresented or use synthesized ranges (which can
revisit merged side history) or root-introducing names-only
presentation (checked over protected-history baseline). Early
warning only — `--no-verify` bypasses it, and branch protection
remains the authoritative control. Run directly as a Git hook, the
same script reads the full stdin ref stream; that mode is for native
installs, not a template-managed configuration.

Vendoring consumption (template lanes): copy the checker only
(`scripts/check-fixup-push.py`) verbatim into the template's
`.auxiliary/scripts/`, wire `check-fixup-push` as the first regular
pre-push hook (`python3 .auxiliary/scripts/check-fixup-push.py`),
and pin the checker's SHA-256 against `SHA256SUMS.txt` in template
validation. The installer is migration-only canonical material:
template lanes do not vendor it.

## Pilot retirement (`scripts/install-fixup-guard.py --uninstall`)

Migration-only utility for clones that installed the guard into the
legacy slot during the pilot phase. It removes `pre-push.legacy`
only when it is a recognized guard copy (regular file carrying the
guard marker), leaving Git LFS or any other legacy hook intact, and
refuses symlink, non-regular, and unrelated destinations without
mutation. New installations must not use the installer; there is
nothing to install beyond the regular pre-commit entry.

## Tests

The canonical suite in `tests/` covers checker behavior (stdin and
pre-commit env presentations, range/baseline semantics), installer
install/refusal/repair/retire behavior, the `SHA256SUMS.txt` pins,
and the `.pre-commit-hooks.yaml` manifest. It needs `pytest` and
`git` only:

```sh
python3 -m pytest tests/
```

Symlink fixtures skip on Windows (privilege required to create
them); executable-bit assertions are POSIX-only there.
