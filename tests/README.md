# Tests

The canonical suite in this directory covers checker behavior (stdin and
pre-commit env presentations, range/baseline semantics), installer
install/refusal/repair/retire behavior, the `SHA256SUMS.txt` pins, and
the `.pre-commit-hooks.yaml` manifest. It needs `pytest` and `git` only:

```sh
python3 -m pytest tests/
```

Symlink fixtures skip on Windows (privilege required to create them);
executable-bit assertions are POSIX-only there.
