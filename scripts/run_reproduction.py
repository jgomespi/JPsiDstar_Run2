#!/usr/bin/env python3
"""Run the selected J/psi+D* notebooks in a new output directory."""
import argparse
import datetime
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from check_cern_access import check_inputs, load_paths
from durable_io import atomic_json, sync_regular_files

ROOT = Path(__file__).resolve().parents[1]
PROGRESS_INTERVAL_SECONDS = 30
TERMINATE_GRACE_SECONDS = 15


class RunInterrupted(Exception):
    pass


def interrupted(signum, frame):
    raise RunInterrupted(signal.Signals(signum).name)


def publish_state(run, state, *logs):
    # Python flush alone does not publish an open file from an AFS client.
    sync_regular_files(sys.stdout, sys.stderr, *logs)
    state['last_update_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    atomic_json(run / 'run_status.json', state)


def run_command(command, run, state, *, logs=(), **kwargs):
    process = subprocess.Popen(command, **kwargs)
    state['child_pid'] = process.pid
    try:
        publish_state(run, state, *logs)
        while True:
            try:
                code = process.wait(timeout=PROGRESS_INTERVAL_SECONDS)
                break
            except subprocess.TimeoutExpired:
                print('[status] phase=' + state['phase'] + ' host=' + state['host']
                      + ' child_pid=' + str(process.pid), flush=True)
                publish_state(run, state, *logs)
    except BaseException:
        if process.poll() is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=TERMINATE_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        state['child_returncode'] = process.returncode
        state.pop('child_pid', None)
        raise
    state['child_returncode'] = code
    state.pop('child_pid', None)
    publish_state(run, state, *logs)
    return code


def preflight(paths, hash_mixing=False):
    return check_inputs(paths, hash_mixing=hash_mixing)


def run_notebook(name, output, env, run, state):
    output.mkdir()
    command = [sys.executable, '-u', str(ROOT / 'scripts/execute_notebook_stdlib.py'),
               str(ROOT / 'analysis' / name), str(output / 'executed.ipynb')]
    print('Executing', name, 'log:', output / 'execution.log', flush=True)
    with (output / 'execution.log').open('x') as log:
        code = run_command(command, run, state, logs=(log,), cwd=ROOT, env=env,
                           stdout=log, stderr=subprocess.STDOUT)
    if code:
        raise RuntimeError(f'{name} failed with exit code {code}; inspect {output / "execution.log"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['environment', 'preflight', 'nominal', 'systematics', 'all'])
    parser.add_argument('--paths', type=Path, required=True,
                        help='Explicit input profile; the recorded owner profile does not establish shared access')
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--systematics-dir', type=Path)
    parser.add_argument('--mixing-reference', choices=['historical', 'rebuilt-772'], default='rebuilt-772',
                        help='Validation reference. This launcher rebuilds all 772 files; historical uses the older 771-file cache result.')
    parser.add_argument('--hash-mixing', action='store_true', help='Also SHA256 every mixing Coffea input; this reads the complete pool.')
    args = parser.parse_args()
    paths = load_paths(args.paths)
    parent = ROOT / 'runs'
    parent.mkdir(exist_ok=True)
    if args.run_dir:
        run = args.run_dir.expanduser().resolve()
        for key in ('project_root', 'data_root', 'efficiency_root', 'mixing_root'):
            source = Path(paths[key]).resolve()
            if run == source or source in run.parents:
                raise ValueError('The run directory must be outside all input/source directories')
        run.mkdir(parents=True)
    else:
        run = Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_'), dir=parent))
    print('RUN DIRECTORY:', run, flush=True)
    state = {'stage': args.stage, 'run_dir': str(run), 'paths': paths,
             'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'mixing_reference': args.mixing_reference,
             'status': 'running', 'phase': 'environment',
             'host': socket.gethostname(), 'launcher_pid': os.getpid(),
             'completed': False, 'full_slide_27_reproduced': False}
    previous_sigterm = signal.signal(signal.SIGTERM, interrupted)
    try:
        publish_state(run, state)
        env_file = run / 'environment.json'
        code = run_command([sys.executable, str(ROOT / 'scripts/capture_environment.py'),
                            '--output', str(env_file)], run, state)
        if code:
            raise RuntimeError('Required imports failed; use the recorded analysis environment. No installation was attempted.')
        if args.stage == 'environment':
            state['completed'] = True
            return 0
        state['phase'] = 'preflight'
        publish_state(run, state)
        report = preflight(paths, args.hash_mixing)
        atomic_json(run / 'input_preflight.json', report)
        if not report['analysis_inputs_passed']:
            raise RuntimeError('Frozen-input preflight failed; inspect input_preflight.json. No notebook was executed.')
        print('Input preflight: PASS (18 ROOT hashes; exact 772-file mixing set; every file opened and read)', flush=True)
        if args.stage == 'preflight':
            state['completed'] = True
            return 0
        # Control every notebook override. An unrelated shell's development flags
        # must not silently reduce production replicas or change a shape model.
        child = {k: v for k, v in os.environ.items() if not k.startswith('JPSIDSTAR_')}
        child.update({'MPLBACKEND': 'Agg', 'PYTHONNOUSERSITE': '1',
                      'JPSIDSTAR_PROJECT_DIR': paths['project_root'],
                      'JPSIDSTAR_DATA_DIR': paths['data_root'],
                      'JPSIDSTAR_EFF_DIR': paths['efficiency_root'],
                      'JPSIDSTAR_MIXING_INPUT_DIR': paths['mixing_root'],
                      'JPSIDSTAR_HIGH_STATISTICS_MODE': '1',
                      'JPSIDSTAR_REBUILD_MIXING_CACHE': '1'})
        systematic = (args.systematics_dir or ROOT / 'reference/efficiency_systematics').resolve()
        if args.stage in ('systematics', 'all'):
            state['phase'] = 'efficiency_systematics'
            systematic = run / 'efficiency_systematics'
            child['JPSIDSTAR_SYSTEMATICS_OUTPUT_DIR'] = str(systematic)
            publish_state(run, state)
            run_notebook('efficiency_systematics.ipynb', systematic, child, run, state)
        if args.stage in ('nominal', 'all'):
            state['phase'] = 'nominal'
            nominal = run / 'nominal'
            child['JPSIDSTAR_EFF_RESPONSE_SYST_DIR'] = str(systematic)
            child['JPSIDSTAR_OUTPUT_ROOT'] = str(nominal)
            state['efficiency_response_systematics_dir'] = str(systematic)
            publish_state(run, state)
            run_notebook('nominal.ipynb', nominal, child, run, state)
            state['nominal_notebook_completed'] = True
            state['phase'] = 'validation'
            publish_state(run, state)
            code = run_command([sys.executable, str(ROOT / 'scripts/validate_reproduction.py'),
                                str(nominal), '--mixing-reference', args.mixing_reference], run, state)
            report_name = 'reproduction_validation_' + args.mixing_reference.replace('-', '_') + '.json'
            validation = json.loads((nominal / report_name).read_text())
            state['validation_report'] = str(nominal / report_name)
            state['numerical_validation_passed'] = validation['current_code_reference_passed']
            state['historical_result_contract_passed'] = validation['historical_result_contract_passed']
            if code:
                raise RuntimeError('The fresh run differs from the selected ' + args.mixing_reference + ' reference; inspect ' + report_name)
        state['completed'] = True
        return 0
    except (KeyboardInterrupt, RunInterrupted) as exc:
        state['status'] = 'interrupted'
        state['error'] = f'{type(exc).__name__}: {exc}'
        print(state['error'], file=sys.stderr, flush=True)
        return 143 if isinstance(exc, RunInterrupted) else 130
    except Exception as exc:
        state['status'] = 'failed'
        state['error'] = f'{type(exc).__name__}: {exc}'
        print(state['error'], file=sys.stderr, flush=True)
        return 1
    finally:
        if state['completed']:
            state.update(status='completed', phase='complete')
        state['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        print('RUN STATUS:', run / 'run_status.json', flush=True)
        try:
            publish_state(run, state)
        finally:
            signal.signal(signal.SIGTERM, previous_sigterm)


if __name__ == '__main__':
    raise SystemExit(main())
