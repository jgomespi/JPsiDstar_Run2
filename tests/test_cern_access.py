"""Storage and job-configuration checks that do not need CERN or physics packages."""
import errno
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_cern_access as access


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.release = self.base / 'release'
        (self.release / 'reference').mkdir(parents=True)
        shutil.copyfile(ROOT / 'reference/mixing_inputs.json.gz', self.release / 'reference/mixing_inputs.json.gz')
        self.paths = json.loads((ROOT / 'config/paths.lxplus.json').read_text())
        for key in ('project_root', 'data_root', 'efficiency_root', 'mixing_root'):
            self.paths[key] = str(self.base / key)
        manifest = json.loads((ROOT / 'reference/input_manifest.json').read_text())
        self.roots = []
        for index, item in enumerate(manifest['files']):
            base = self.paths['efficiency_root' if item['kind'] == 'efficiency' else 'data_root']
            path = Path(base) / item['relative_path']
            path.parent.mkdir(parents=True, exist_ok=True)
            content = ('synthetic-root-' + str(index)).encode()
            path.write_bytes(content)
            item.update(sha256=hashlib.sha256(content).hexdigest(), size_bytes=len(content))
            self.roots.append(path)
        (self.release / 'reference/input_manifest.json').write_text(json.dumps(manifest))
        with gzip.open(ROOT / 'reference/mixing_inputs.json.gz', 'rt') as handle:
            catalog = json.load(handle)
        self.mixing = []
        for job in catalog['jobs']:
            path = Path(self.paths['mixing_root']) / job['output_subdir'] / ('output_mixing_' + job['tag'] + '.coffea')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'fixture-mixing-content-' * 3)
            self.mixing.append(path)

    def check(self, **kwargs):
        return access.check_inputs(self.paths, release_root=self.release, **kwargs)

    def test_every_input_is_actually_opened(self):
        with mock.patch.object(access, 'read_file', wraps=access.read_file) as reader:
            report = self.check()
        self.assertTrue(report['analysis_inputs_passed'])
        self.assertEqual(reader.call_count, 18 + 772)
        self.assertEqual(report['mixing_readable_count'], 772)
        self.assertTrue(all(row['bytes_read'] == 32 for row in report['mixing_files']))

    def test_changed_root_fails_without_changing_reference(self):
        self.roots[0].write_bytes(b'changed-payload')
        report = self.check()
        self.assertFalse(report['analysis_inputs_passed'])
        self.assertFalse(report['root_inputs'][0]['passed'])

    def test_missing_and_extra_mixing_files_fail(self):
        missing = self.mixing[0]
        missing.unlink()
        extra = missing.parent / 'output_mixing_unexpected.coffea'
        extra.write_bytes(b'extra')
        report = self.check()
        self.assertFalse(report['mixing_file_set_passed'])
        self.assertFalse(report['mixing_files_readable'])
        self.assertEqual(report['mixing_readable_count'], 771)
        self.assertEqual(len(report['missing_or_unlisted_mixing_files']), 1)
        self.assertEqual(len(report['unexpected_mixing_files']), 1)

    def test_permission_error_is_not_missing(self):
        with mock.patch.object(Path, 'open', side_effect=PermissionError(errno.EACCES, 'denied')):
            row = access.read_file(Path('/test/denied'))
        self.assertFalse(row['readable'])
        self.assertEqual(row['status'], 'permission_denied')

    def test_denied_listing_fails_even_if_known_files_are_readable(self):
        with mock.patch.object(access, 'mixing_inventory', return_value=(set(), [{'errno': errno.EACCES}])):
            report = self.check()
        self.assertTrue(report['mixing_files_readable'])
        self.assertFalse(report['analysis_inputs_passed'])
        self.assertTrue(report['mixing_listing_errors'])

    def test_complete_mixing_hash_mode_records_actual_content(self):
        report = self.check(hash_mixing=True)
        expected = hashlib.sha256(self.mixing[0].read_bytes()).hexdigest()
        self.assertTrue(report['analysis_inputs_passed'])
        self.assertTrue(all(row['sha256'] == expected for row in report['mixing_files']))

    def test_placeholder_profile_rejected(self):
        with self.assertRaises(ValueError):
            access.load_paths(ROOT / 'config/paths.example.json')


class LauncherAndProductionTests(unittest.TestCase):
    def test_launcher_requires_python_and_explicit_paths(self):
        env = dict(os.environ)
        env.pop('JPSIDSTAR_PYTHON', None)
        result = subprocess.run(['bash', str(ROOT / 'scripts/run_lxplus.sh'), 'nominal'],
                                env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Set JPSIDSTAR_PYTHON', result.stderr)
        env['JPSIDSTAR_PYTHON'] = sys.executable
        result = subprocess.run(['bash', str(ROOT / 'scripts/run_lxplus.sh'), 'nominal'],
                                env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('--paths', result.stderr)

    def test_materialized_jobs_use_explicit_runtime_output_and_proxy(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            proxy = base / 'proxy'
            proxy.write_text('synthetic-content-never-to-be-copied')
            target = base / 'jobs'
            runtime = 'root://eosuser.cern.ch//eos/user/t/test/runtime.tar.gz'
            command = [sys.executable, str(ROOT / 'scripts/materialize_mixing_inputs.py'), str(target),
                       '--eos-output-root', '/eos/user/t/test/output-new',
                       '--runtime-xrd', runtime, '--proxy', str(proxy)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(list((target / 'filelists').glob('*.txt'))), 772)
            wrapper = (target / 'run_prepare_mixing.sh').read_text()
            self.assertIn('RUNTIME_XRD="' + runtime + '"', wrapper)
            self.assertIn('EOS_OUTPATH="/eos/user/t/test/output-new/${OUTSUBDIR}"', wrapper)
            self.assertNotIn('/jgomespi/', wrapper)
            submit = (target / 'submit_noHLT_preassoc_Run2.sub').read_text()
            self.assertIn('x509userproxy = ' + str(proxy), submit)
            self.assertNotIn(proxy.read_text(), submit)
            subprocess.run(['bash', '-n', str(target / 'run_prepare_mixing.sh')], check=True)
            # Aliases and .. must not bypass the frozen-destination protection.
            frozen = json.loads((ROOT / 'config/paths.lxplus.json').read_text())['mixing_root']
            command[2] = str(base / 'forbidden')
            command[4] = frozen + '/scratch/..'
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((base / 'forbidden').exists())
            command[4] = '/eos/user/t/test/output-new-2'
            command[6] = runtime + '$(invalid)'
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((base / 'forbidden').exists())


if __name__ == '__main__':
    unittest.main()
