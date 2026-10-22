"""Test live publication, interrupted-run state, and atomic checkpoint replacement."""
import contextlib
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import durable_io
import run_reproduction as runner


class RunProgressTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def read_state(self, run):
        return json.loads((run / 'run_status.json').read_text())

    def wait_for(self, condition):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if condition():
                return
            time.sleep(0.01)
        self.fail('fixture did not reach its synchronization point')

    def call_environment(self, action):
        repo = self.root / 'repo'
        repo.mkdir()
        run = self.root / 'run'
        paths = {key: str(self.root / 'inputs') for key in
                 ('project_root', 'data_root', 'efficiency_root', 'mixing_root')}
        arguments = ['run_reproduction.py', 'environment', '--paths', 'unused.json',
                     '--run-dir', str(run)]
        with patch.object(runner, 'ROOT', repo), patch.object(sys, 'argv', arguments), \
                patch.object(runner, 'load_paths', return_value=paths), \
                patch.object(runner, 'run_command', side_effect=action), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = runner.main()
        return code, self.read_state(run)

    def test_sigterm_state_exists_before_work_and_remains_incomplete(self):
        previous_handler = signal.getsignal(signal.SIGTERM)

        def interrupt(command, run, state):
            live = self.read_state(run)
            self.assertEqual(live['status'], 'running')
            self.assertEqual(live['phase'], 'environment')
            self.assertFalse(live['completed'])
            self.assertEqual(live['launcher_pid'], os.getpid())
            raise runner.RunInterrupted('SIGTERM')

        code, state = self.call_environment(interrupt)
        self.assertEqual(code, 143)
        self.assertEqual(state['status'], 'interrupted')
        self.assertFalse(state['completed'])
        self.assertIn('finished_utc', state)
        self.assertIn('SIGTERM', state['error'])
        self.assertNotIn('numerical_validation_passed', state)
        self.assertEqual(signal.getsignal(signal.SIGTERM), previous_handler)

    def test_environment_success_does_not_claim_numerical_validation(self):
        code, state = self.call_environment(lambda *args: 0)
        self.assertEqual(code, 0)
        self.assertTrue(state['completed'])
        self.assertEqual(state['status'], 'completed')
        self.assertEqual(state['phase'], 'complete')
        self.assertNotIn('numerical_validation_passed', state)

    def test_environment_failure_is_recorded(self):
        code, state = self.call_environment(lambda *args: 2)
        self.assertEqual(code, 1)
        self.assertEqual(state['status'], 'failed')
        self.assertFalse(state['completed'])
        self.assertIn('Required imports failed', state['error'])

    def test_real_sigterm_stops_the_child_and_records_interruption(self):
        repo = self.root / 'repo'
        (repo / 'scripts').mkdir(parents=True)
        (repo / 'scripts/capture_environment.py').write_text(
            "from pathlib import Path\nimport sys, time\n"
            "Path(sys.argv[2]).with_name('child_ready').touch()\n"
            "time.sleep(8)\n")
        run = self.root / 'run'
        scripts = Path(runner.__file__).parent
        harness = (
            "import sys\nfrom pathlib import Path\n"
            "sys.path.insert(0, sys.argv[1])\nimport run_reproduction as runner\n"
            "runner.ROOT=Path(sys.argv[2])\n"
            "runner.load_paths=lambda _: {key: str(runner.ROOT/'inputs') for key in "
            "('project_root','data_root','efficiency_root','mixing_root')}\n"
            "sys.argv=['runner','environment','--paths','unused','--run-dir',sys.argv[3]]\n"
            "raise SystemExit(runner.main())\n")
        process = subprocess.Popen([sys.executable, '-c', harness, str(scripts), str(repo), str(run)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            self.wait_for(lambda: (run / 'child_ready').exists() and (run / 'run_status.json').exists())
            self.wait_for(lambda: 'child_pid' in self.read_state(run))
            child_pid = self.read_state(run)['child_pid']
            process.send_signal(signal.SIGTERM)
            process.communicate(timeout=5)
            self.assertEqual(process.returncode, 143)
            state = self.read_state(run)
            self.assertEqual(state['status'], 'interrupted')
            self.assertFalse(state['completed'])
            self.assertNotIn('child_pid', state)
            self.assertIn('finished_utc', state)
            with self.assertRaises(ProcessLookupError):
                os.kill(child_pid, 0)
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=10)

    def test_waiting_child_publishes_heartbeats_and_fsyncs_its_open_log(self):
        run = self.root / 'run'
        run.mkdir()
        ready, release = self.root / 'ready', self.root / 'release'
        code = ("from pathlib import Path\nimport sys, time\n"
                "print('child is running', flush=True)\n"
                "Path(sys.argv[1]).touch()\ndeadline=time.monotonic()+8\n"
                "while not Path(sys.argv[2]).exists():\n"
                "    if time.monotonic()>deadline: sys.exit(9)\n"
                "    time.sleep(0.01)\n")
        state = {'status': 'running', 'phase': 'nominal', 'host': 'fixture', 'completed': False}
        result = {}
        log_path = run / 'execution.log'
        with log_path.open('x') as log, patch.object(runner, 'PROGRESS_INTERVAL_SECONDS', 0.03), \
                patch.object(durable_io.os, 'fsync', wraps=os.fsync) as fsync:
            def work():
                try:
                    result['code'] = runner.run_command(
                        [sys.executable, '-u', '-c', code, str(ready), str(release)],
                        run, state, logs=(log,), stdout=log, stderr=subprocess.STDOUT)
                except BaseException as exc:
                    result['error'] = exc

            thread = threading.Thread(target=work, daemon=True)
            thread.start()
            try:
                self.wait_for(lambda: ready.exists() and (run / 'run_status.json').exists())
                first = self.read_state(run)['last_update_utc']
                self.wait_for(lambda: self.read_state(run)['last_update_utc'] != first)
                self.assertTrue(thread.is_alive())
                self.assertIn('child is running', log_path.read_text())
                self.assertIn(log.fileno(), [call.args[0] for call in fsync.call_args_list])
                self.assertFalse(self.read_state(run)['completed'])
                self.assertIn('child_pid', self.read_state(run))
            finally:
                release.touch()
                thread.join(timeout=10)
            self.assertFalse(thread.is_alive())
            if 'error' in result:
                raise result['error']
            self.assertEqual(result['code'], 0)
            self.assertNotIn('child_pid', self.read_state(run))
            self.assertFalse(self.read_state(run)['completed'])

    def test_publication_error_does_not_leave_the_child_running(self):
        run = self.root / 'run'
        run.mkdir()
        state = {'status': 'running', 'phase': 'nominal', 'host': 'fixture', 'completed': False}
        created = []
        real_popen = subprocess.Popen

        def create(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            created.append(process)
            return process

        with patch.object(runner.subprocess, 'Popen', side_effect=create), \
                patch.object(runner, 'publish_state', side_effect=OSError('fixture publication failure')):
            with self.assertRaisesRegex(OSError, 'fixture publication failure'):
                runner.run_command([sys.executable, '-c', 'import time; time.sleep(10)'], run, state)
        self.assertIsNotNone(created[0].poll())
        self.assertNotIn('child_pid', state)

    def test_failed_replacement_keeps_the_previous_complete_json(self):
        path = self.root / 'checkpoint.json'
        durable_io.atomic_json(path, {'version': 1})
        path.chmod(0o640)
        with patch.object(durable_io.os, 'replace', side_effect=OSError('fixture replace failure')):
            with self.assertRaisesRegex(OSError, 'fixture replace failure'):
                durable_io.atomic_json(path, {'version': 2})
        self.assertEqual(json.loads(path.read_text()), {'version': 1})
        self.assertEqual(list(self.root.iterdir()), [path])
        durable_io.atomic_json(path, {'version': 3})
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)

    def test_sync_skips_pipes_and_memory_and_deduplicates_regular_files(self):
        reader, writer = os.pipe()
        try:
            with os.fdopen(writer, 'w') as pipe, (self.root / 'log').open('w') as log, \
                    patch.object(durable_io.os, 'fsync') as fsync:
                durable_io.sync_regular_files(io.StringIO(), pipe, log, log)
                fsync.assert_called_once_with(log.fileno())
        finally:
            os.close(reader)


if __name__ == '__main__':
    unittest.main()
