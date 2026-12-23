#!/usr/bin/env python3
"""Install check-fixup-push.py as the executable legacy pre-push hook.

Installs or retires check-fixup-push.py as the legacy pre-push hook.

Historically, this installer copied the guard script next to it
into the Git hooks directory as ``pre-push.legacy`` with executable
bits set. The fleet contract has since narrowed to pre-commit
presentation semantics (see the guard docstring), under which new
installations need no legacy hook; this installer's remaining role
is retiring pilot installations. ``--uninstall`` removes the legacy
destination only when it is a regular file whose bytes are a known
whole guard payload: the bundled checker's exact bytes or a
recorded pilot digest. Customized or unknown copies refuse without
mutation for manual reconciliation, leaving Git LFS or any other
hook intact; symlink and non-regular destinations likewise refuse.
Without ``--uninstall``, the same known-payload rule governs
upgrades: executable landed via staged temporary file (exclusive
link for fresh installs, atomic replace for known-payload
upgrades), identical copies repaired, unknown content refused.
Migration assumes a quiescent clone: run it while no push or other
hook writer is active; simultaneous writers are outside its scope.
"""

import hashlib as _hashlib
import os as _os
import stat as _stat
import subprocess as _subprocess
import sys as _sys
import tempfile as _tempfile
from pathlib import Path as _Path

# Whole-file SHA-256 digests of the checker payloads the pilot
# installer deployed. Add a digest whenever the bundled checker
# changes, so genuine pilot copies stay recognizable while any
# customized copy refuses intact.
_KNOWN_PILOT_SHA256: frozenset[ str ] = frozenset( (
    '2914f68d2a8dd4679f6348ce9176112903fd2567949abeb5631473c83a36ed75',
    '7edf69bc403eb27830e19d05f15876344a6a4590a7ecd6ce4d68988c923905a4',
) )


def bundled_payload( ) -> bytes | None:
    ''' Reads the checker beside this installer, if present. '''
    try:
        return _Path( __file__ ).resolve( ).with_name(
            'check-fixup-push.py' ).read_bytes( )
    except OSError:
        return None


def is_known_payload( data: bytes, current: bytes | None ) -> bool:
    ''' Reports whether data is a known whole guard payload. '''
    if current is not None and data == current:
        return True
    return _hashlib.sha256( data ).hexdigest( ) in _KNOWN_PILOT_SHA256


def hooks_directory( ) -> _Path:
    ''' Resolves the Git hooks directory for the current repository. '''
    argv = [
        'git', 'rev-parse', '--path-format=absolute', '--git-path', 'hooks',
    ]
    proc = _subprocess.run(  # noqa: S603 — fixed git argv, no shell
        argv,
        capture_output = True,
        text = True,
        check = False,
    )
    if proc.returncode != 0:
        print(
            f"install-fixup-guard: git rev-parse failed: "
            f"{proc.stderr.strip( )}",
            file = _sys.stderr,
        )
        raise SystemExit( 1 )
    return _Path( proc.stdout.strip( ) )


def make_executable( path: _Path ) -> None:
    ''' Adds executable bits for owner, group, and others. '''
    path.chmod( path.stat( ).st_mode | 0o111 )


def refuse( message: str ) -> int:
    ''' Reports a refusal without mutating anything. '''
    print( f'install-fixup-guard: {message}', file = _sys.stderr )
    return 1


def write_staged( directory: _Path, payload: bytes ) -> _Path:
    ''' Stages payload executable in a temp file beside the target. '''
    fd, name = _tempfile.mkstemp(
        prefix = '.pre-push.legacy.', dir = str( directory ) )
    with _os.fdopen( fd, 'wb' ) as stream:
        stream.write( payload )
    staged = _Path( name )
    staged.chmod( 0o755 )
    return staged


def place_staged( staged: _Path, destination: _Path, upgrade: bool ) -> bool:
    ''' Links fresh installs exclusively; replaces owned upgrades. '''
    try:
        if upgrade:
            _os.replace( staged, destination )
        else:
            _os.link( staged, destination )
    except FileExistsError:
        return False
    return True


def uninstall( destination: _Path ) -> int:
    ''' Retires only a recognized guard copy; refuses everything else. '''
    try:
        mode = destination.lstat( ).st_mode
    except FileNotFoundError:
        print( 'install-fixup-guard: no legacy hook to retire' )
        return 0
    if _stat.S_ISLNK( mode ) or not _stat.S_ISREG( mode ):
        return refuse(
            f'{destination} is not a regular file; refusing to '
            'touch it.' )
    if not is_known_payload(
        destination.read_bytes( ), bundled_payload( )
    ):
        return refuse(
            f'{destination} is not a known whole guard payload; '
            'refusing to remove it. Reconcile it manually, then '
            're-run.' )
    destination.unlink( )
    print( f'install-fixup-guard: retired legacy hook at {destination}' )
    return 0


def main( ) -> int:
    ''' Installs or repairs the legacy guard hook; refuses surprises. '''
    destination = hooks_directory( ) / 'pre-push.legacy'
    if '--uninstall' in _sys.argv[ 1: ]:
        return uninstall( destination )
    source = _Path( __file__ ).resolve( ).with_name( 'check-fixup-push.py' )
    payload = source.read_bytes( )
    try:
        mode = destination.lstat( ).st_mode
    except FileNotFoundError:
        mode = None
    if mode is not None and _stat.S_ISLNK( mode ):
        return refuse(
            f'{destination} is a symbolic link; refusing to follow '
            'it. Reconcile it manually, then re-run.' )
    if mode is not None and not _stat.S_ISREG( mode ):
        return refuse(
            f'{destination} is not a regular file; refusing to '
            'touch it. Reconcile it manually, then re-run.' )
    existing = destination.read_bytes( ) if mode is not None else None
    if (
        existing is not None
        and not is_known_payload( existing, payload )
    ):
        return refuse(
            f'{destination} already exists with content that is '
            'not a known guard payload; refusing to overwrite it. '
            'Reconcile it manually, then re-run.' )
    if existing == payload:
        make_executable( destination )
        print(
            f'install-fixup-guard: repaired executable hook at '
            f'{destination}' )
        return 0
    staged = write_staged( destination.parent, payload )
    try:
        placed = place_staged( staged, destination, existing is not None )
    finally:
        staged.unlink( missing_ok = True )
    if not placed:
        return refuse(
            f'{destination} appeared during installation; refusing '
            'to overwrite it. Re-run to reconcile.' )
    verb = 'upgraded' if existing is not None else 'installed'
    print( f'install-fixup-guard: {verb} executable hook at {destination}' )
    return 0


if __name__ == '__main__':
    _sys.exit( main( ) )
