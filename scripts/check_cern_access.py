#!/usr/bin/env python3
"""Check frozen inputs with the caller's own CERN identity, using only stdlib.

Reads ROOT files completely for their frozen SHA256, and at least 32 bytes of
every expected mixing file. Does not unpickle Coffea, run physics, or alter ACLs.
"""
import argparse
import datetime
import fnmatch
import getpass
import gzip
import hashlib
import json
import os
import platform
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_paths(path):
    paths = json.loads(Path(path).read_text())
    for key in ('project_root', 'data_root', 'efficiency_root', 'mixing_root'):
        value = paths.get(key, '')
        if not value or not Path(value).is_absolute() or value.startswith('/absolute/path/to/'):
            raise ValueError(f'Set {key} to the actual absolute input location in {path}')
    if paths.get('expected_mixing_files') != 772:
        raise ValueError('This release requires the frozen 772-file mixing set')
    if paths.get('mixing_glob') != 'Run2/*/*/*/output_mixing_*.coffea':
        raise ValueError('Unexpected mixing layout; preserve the frozen Run2 directory structure')
    return paths


def read_file(path, full_hash=False):
    """Use open/read, not access() or stat() alone, to test the current identity."""
    row = {'path': str(path), 'readable': False}
    try:
        with Path(path).open('rb') as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError('Expected a regular file')
            row.update(size_bytes=info.st_size, modified_ns=info.st_mtime_ns)
            if full_hash:
                digest = hashlib.sha256()
                for block in iter(lambda: handle.read(1024 * 1024), b''):
                    digest.update(block)
                row['sha256'] = digest.hexdigest()
                row['bytes_read'] = info.st_size
            else:
                row['bytes_read'] = len(handle.read(32))
            if info.st_size == 0:
                raise ValueError('Empty input file')
        row['readable'] = True
        row['status'] = 'read_ok'
    except (OSError, ValueError) as exc:
        row.update(status=('permission_denied' if isinstance(exc, PermissionError) else
                           'missing' if isinstance(exc, FileNotFoundError) else 'read_error'),
                   error=f'{type(exc).__name__}: {exc}', errno=getattr(exc, 'errno', None))
    return row


def mixing_inventory(root, pattern):
    found, errors = set(), []

    def on_error(exc):
        errors.append({'path': str(exc.filename), 'errno': exc.errno,
                       'error': f'{type(exc).__name__}: {exc}'})

    # Walk only this campaign. os.walk(onerror=...) preserves denied listings;
    # a glob returning no names must not be reported as proof of missing files.
    for directory, _, files in os.walk(root / 'Run2', onerror=on_error):
        for filename in files:
            relative = (Path(directory) / filename).relative_to(root).as_posix()
            if len(Path(relative).parts) == 5 and fnmatch.fnmatchcase(relative, pattern):
                found.add(relative)
    return found, errors


def check_inputs(paths, hash_mixing=False, release_root=ROOT):
    manifest = json.loads((release_root / 'reference/input_manifest.json').read_text())
    root_checks = []
    for item in manifest['files']:
        base = Path(paths['efficiency_root' if item['kind'] == 'efficiency' else 'data_root'])
        observed = read_file(base / item['relative_path'], full_hash=True)
        root_checks.append(dict(item, **{k: v for k, v in observed.items() if k != 'sha256'},
                                observed_sha256=observed.get('sha256'),
                                passed=observed['readable'] and observed.get('sha256') == item['sha256']))
    with gzip.open(release_root / 'reference/mixing_inputs.json.gz', 'rt') as handle:
        catalog = json.load(handle)
    expected = {job['output_subdir'] + '/output_mixing_' + job['tag'] + '.coffea'
                for job in catalog['jobs']}
    if len(expected) != paths['expected_mixing_files']:
        raise ValueError('Frozen mixing catalog and configured count differ')
    mixing = Path(paths['mixing_root'])
    actual, errors = mixing_inventory(mixing, paths['mixing_glob'])
    rows = []
    for relative in sorted(expected):
        row = read_file(mixing / relative, full_hash=hash_mixing)
        row['path'] = relative
        rows.append(row)
    root_ok = all(row['passed'] for row in root_checks)
    set_ok = actual == expected and not errors
    reads_ok = all(row['readable'] for row in rows)
    return {
        'analysis_inputs_passed': root_ok and set_ok and reads_ok,
        'root_inputs_passed': root_ok, 'root_inputs': root_checks,
        'expected_root_size_bytes': sum(row['size_bytes'] for row in manifest['files']),
        'mixing_file_set_passed': set_ok, 'mixing_files_readable': reads_ok,
        'mixing_count': len(actual), 'expected_mixing_count': len(expected),
        'mixing_readable_count': sum(row['readable'] for row in rows),
        'missing_or_unlisted_mixing_files': sorted(expected - actual),
        'unexpected_mixing_files': sorted(actual - expected), 'mixing_listing_errors': errors,
        'mixing_files': rows, 'mixing_contents_hashed': hash_mixing,
        'mixing_read_mode': 'complete_sha256' if hash_mixing else 'first_32_bytes_of_every_file',
        'mixing_known_size_bytes': sum(row.get('size_bytes', 0) for row in rows),
        'mixing_size_inventory_complete': reads_ok,
        'mixing_manifest_sha256': hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
        'mixing_manifest_meaning': 'Hash of this report inventory; not a frozen content reference for Coffea inputs',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--paths', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='New JSON report in your own workspace')
    parser.add_argument('--runtime-python', type=Path, help='Your interpreter; otherwise inspect the recorded candidate if present')
    parser.add_argument('--hash-mixing', action='store_true', help='Read complete mixing files and record their current SHA256')
    parser.add_argument('--hash-runtime', action='store_true', help='Read complete runtime files and record their current SHA256')
    args = parser.parse_args()
    paths = load_paths(args.paths)
    # Reserve a new report before doing long reads; never overwrite a past test.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as handle:
        report = {
            'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'hostname': platform.node(), 'user': getpass.getuser(), 'uid': os.getuid(),
            'paths': paths, 'paths_file': str(args.paths.resolve()),
            'scope': 'This identity and the lxplus mounted paths only; no XRootD authorization or physics execution tested',
            'inputs': check_inputs(paths, hash_mixing=args.hash_mixing),
        }
        runtime = []
        candidate = args.runtime_python or paths.get('analysis_python_candidate_from_startup')
        for role, value in [('analysis_python', candidate), ('condor_runtime_archive', paths.get('mixing_runtime_archive'))]:
            if value:
                runtime.append(dict(read_file(Path(value).expanduser(), args.hash_runtime), role=role))
        report['runtime_files'] = runtime
        report['runtime_file_checks_passed'] = all(row['readable'] for row in runtime) if runtime else None
        report['runtime_imports_tested'] = False
        report['all_requested_checks_passed'] = (report['inputs']['analysis_inputs_passed'] and
                                                 all(row['readable'] for row in runtime))
        json.dump(report, handle, indent=2)
        handle.write('\n')
    inputs = report['inputs']
    print('Caller:', report['user'], 'uid', report['uid'], 'on', report['hostname'])
    print('ROOT hashes:', 'PASS' if inputs['root_inputs_passed'] else 'FAIL')
    print('Mixing reads:', inputs['mixing_readable_count'], '/', inputs['expected_mixing_count'])
    print('Exact mixing file set:', 'PASS' if inputs['mixing_file_set_passed'] else 'FAIL')
    print('Known mixing bytes:', inputs['mixing_known_size_bytes'], '(complete:', inputs['mixing_size_inventory_complete'], ')')
    for row in runtime:
        print(row['role'] + ':', row['status'])
    print('Report:', args.output.resolve())
    print('Runtime imports, worker access and other CMS identities are separate tests.')
    return 0 if report['all_requested_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
