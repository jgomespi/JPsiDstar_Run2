"""Exercise notebook capture, failure records and output before cell completion."""
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import time
import unittest

RUNNER = Path(__file__).resolve().parents[1] / 'scripts/execute_notebook_stdlib.py'


class NotebookRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.input = self.root / 'input.ipynb'
        self.output = self.root / 'executed.ipynb'

    def notebook(self, *sources):
        cells = [{'cell_type': 'code', 'metadata': {}, 'execution_count': None,
                  'source': [source], 'outputs': []} for source in sources]
        self.input.write_text(json.dumps({'cells': cells, 'metadata': {},
                                         'nbformat': 4, 'nbformat_minor': 5}))

    def command(self):
        return [sys.executable, str(RUNNER), str(self.input), str(self.output)]

    def test_shared_state_and_original_notebook_streams(self):
        self.notebook("import sys\nvalue = 6\nprint('first', end='')\n"
                      "sys.stderr.write('\\rprogress 1/2\\rprogress 2/2\\n')\n",
                      "print(value * 7)\n")
        result = subprocess.run(self.command(), capture_output=True, text=True, check=True)
        notebook = json.loads(self.output.read_text())
        self.assertTrue(notebook['metadata']['stdlib_execution']['completed'])
        self.assertEqual(notebook['cells'][0]['outputs'], [
            {'name': 'stdout', 'output_type': 'stream', 'text': ['first']},
            {'name': 'stderr', 'output_type': 'stream',
             'text': ['\r', 'progress 1/2\r', 'progress 2/2\n']},
        ])
        self.assertEqual(notebook['cells'][1]['outputs'][0]['text'], ['42\n'])
        self.assertIn('first', result.stdout)
        self.assertEqual(result.stderr, '\nprogress 1/2\nprogress 2/2\n')
        self.assertEqual(notebook['cells'][1]['execution_count'], 2)

    def test_output_is_visible_while_cell_waits(self):
        self.notebook("import sys\nprint('WAITING_FOR_RELEASE', flush=True)\n"
                      "sys.stderr.write('\\rprogress 1/2')\nsys.stderr.flush()\n"
                      "sys.stdin.readline()\nprint('released')\n")
        process = subprocess.Popen(self.command(), stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        buffers = {'stdout': b'', 'stderr': b''}
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ, 'stdout')
                selector.register(process.stderr, selectors.EVENT_READ, 'stderr')
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    for key, _ in selector.select(timeout=0.1):
                        data = os.read(key.fileobj.fileno(), 65536)
                        if not data:
                            selector.unregister(key.fileobj)
                        buffers[key.data] += data
                    if (b'WAITING_FOR_RELEASE' in buffers['stdout'] and
                            b'progress 1/2' in buffers['stderr']):
                        break
            self.assertIn(b'WAITING_FOR_RELEASE', buffers['stdout'])
            self.assertIn(b'progress 1/2', buffers['stderr'])
            self.assertIsNone(process.poll())
            checkpoint = json.loads(self.output.read_text())
            self.assertFalse(checkpoint['metadata']['stdlib_execution']['completed'])
            self.assertIsNone(checkpoint['metadata']['stdlib_execution']['last_completed_cell'])
            self.assertEqual(checkpoint['cells'][0]['outputs'], [])
            stdout, _ = process.communicate(input=b'\n', timeout=5)
            self.assertEqual(process.returncode, 0)
            self.assertIn(b'released', stdout)
            notebook = json.loads(self.output.read_text())
            self.assertEqual(notebook['cells'][0]['outputs'][0]['text'],
                             ['WAITING_FOR_RELEASE\n', 'released\n'])
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate()

    def test_completed_cell_survives_a_killed_next_cell(self):
        self.notebook("value = 42\nprint('accepted cell')\n",
                      "import sys\nprint('WAITING_IN_SECOND_CELL', flush=True)\n"
                      "sys.stdin.readline()\n")
        process = subprocess.Popen(self.command(), stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
        captured = b''
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    for key, _ in selector.select(timeout=0.1):
                        data = os.read(key.fileobj.fileno(), 65536)
                        if not data:
                            selector.unregister(key.fileobj)
                        captured += data
                    if b'WAITING_IN_SECOND_CELL' in captured:
                        break
            self.assertIn(b'WAITING_IN_SECOND_CELL', captured)
            self.assertIsNone(process.poll())
            process.kill()
            process.communicate(timeout=5)
            checkpoint = json.loads(self.output.read_text())
            metadata = checkpoint['metadata']['stdlib_execution']
            self.assertFalse(metadata['completed'])
            self.assertEqual(metadata['last_completed_cell'], 0)
            self.assertEqual(metadata['code_cells_executed'], 1)
            self.assertEqual(checkpoint['cells'][0]['outputs'][0]['text'], ['accepted cell\n'])
            self.assertIsNone(checkpoint['cells'][1]['execution_count'])
            self.assertEqual(checkpoint['cells'][1]['outputs'], [])
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate()

    def test_failure_keeps_original_streams_and_partial_notebook(self):
        self.notebook("import sys\nprint('before failure')\n"
                      "sys.stderr.write('\\rprogress before failure')\n"
                      "raise ValueError('fixture failure')\n")
        result = subprocess.run(self.command(), capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        notebook = json.loads(self.output.read_text())
        self.assertFalse(notebook['metadata']['stdlib_execution']['completed'])
        self.assertEqual(notebook['metadata']['stdlib_execution']['failed_cell'], 0)
        outputs = notebook['cells'][0]['outputs']
        self.assertEqual(outputs[0]['text'], ['before failure\n'])
        self.assertEqual(outputs[1]['text'], ['\r', 'progress before failure'])
        self.assertEqual(outputs[2]['ename'], 'ValueError')
        self.assertEqual(outputs[2]['evalue'], 'fixture failure')
        self.assertIn('before failure', result.stdout)
        self.assertIn('\nprogress before failure', result.stderr)
        self.assertIn('ValueError: fixture failure', result.stderr)


if __name__ == '__main__':
    unittest.main()
