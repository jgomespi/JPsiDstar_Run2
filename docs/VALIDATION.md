# Validate a reproduction from this repository

The release is not yet validated as a complete, portable reproduction of the
final presentation. A successful test establishes a specific source commit,
input set, account and runtime; it does not prove that no errors can exist.

## What is already established

The owner's new checkout passed all 18 frozen ROOT hashes and opened every
file in the exact 772-file mixing set. This access check reads the first
32 bytes of each Coffea file; it does not execute the fit or deserialize the
mixing pool. The earlier CERN execution completed the systematics and nominal
notebooks in the previous release checkout. Its saved outputs passed the
explicit `rebuilt-772` reference.

A new nominal calculation in this checkout completed on 22 October at commit
`7b0241a` and passed the `rebuilt-772` reference. It reused the completed
20 October covariance stage, rather than repeating `all`.
An independent CMS account test and a validated portable runtime/input
location remain pending. The exact
historical 771-file cache and the combined result in slide 27 are unresolved.
Raw-data production of the exact selected ROOT/sWeight inputs is also not
fully established. See [REPRODUCE.md](REPRODUCE.md) for the scientific scope.

The `validation_20261020T112904Z` attempt at source commit `96f054f` is
incomplete. Its systematics notebook completed, and a Python stack sample
showed nominal cell 49 running. On 22 October, the owner found neither original
PID matching the run on its launch host, empty outer/nominal logs, and no final
run or numerical-validation report. The cause is undetermined. Preserve this
attempt as recorded in
[the incomplete-run evidence](../reference/lxplus_validation_20261020_incomplete_20261022.json);
it is not an accepted independent second rebuild.

## Completed owner nominal recovery on 22 October 2026

The owner's terminal output records `nominal_recovery_20261022T172213Z` on
`lxplus9103.cern.ch` at source commit `7b0241a`. Imports and the 18-ROOT/exact
772-file preflight passed. The launch requested `--hash-mixing`.
The nominal notebook ran from its first cell and completed all 42 code cells,
with last completed cell 69, in about 2 h 54 min. The strict final layout audit
passed with zero failures.

The final launcher record has `status: completed`, `completed: true` and
`numerical_validation_passed: true`. The validator printed
`Selected-reference validation: PASS` for `rebuilt-772`.
This is a fresh nominal calculation, beyond the 19 October baseline; it is
not just a repeat validation of saved outputs. Its covariance inputs came
from the completed systematics stage of the incomplete 20 October run,
after checking the notebook completion flag and three nonempty matrix files.

See [the machine-readable evidence](../reference/lxplus_nominal_recovery_20261022.json).
The complete [validation JSON](../reference/lxplus_nominal_recovery_20261022_validation.json) and launch
commit sidecar were subsequently supplied. All 45 selected-reference checks
passed: 19 result/configuration checks, 14 mixing-input checks and 12 DD-region
checks. The sidecar confirms the source commit. The JSON is preserved with
formatting and Markdown-escape normalization; it is not an original-file
byte export. The complete mixing hash inventory remains to be collected.

The new values are measured outputs of this execution:

| Quantity | 22 October nominal result |
|---|---:|
| Template f_DPS | 0.37915808026871733 |
| Template total error down / up | 0.06414711784429375 / 0.072232664949985 |
| DD f_DPS | 0.3409443201707163 |
| DD total standard uncertainty | 0.05512970222561837 |
| Template-based sigma_eff | 7.673028787623249 mb |
| GOF toy p-value | 0.5835416458354165 |
| Successfully loaded mixing files / failures | 772 / 0 |
| Successful GOF toys | 10,000 |

Template and DD f_DPS differ from the 19 October execution by about
1.20e-13 and 3.07e-14 in absolute value, respectively.
The historical numerical comparison passes 18 of 19 checks; DD f_DPS is the
only failing numerical item against the 771-file cache. The input summary
also differs by construction. Result references and tolerances are unchanged.

The same validator still reports the historical result as different and the
final-slide combination as pending. Access from another CMS account, a fresh
portable environment installation, a new uninterrupted `all` execution, and
raw-data-to-selected-ROOT/sWeight production are separate unverified scopes.
Preserve both run directories; the earlier attempt remains incomplete.

## Owner: update and start a fresh full run

The following block is for `jgomespi`, using the checkout and interpreter
already observed on lxplus. Other accounts must select their own verified
checkout and runtime. For HTTPS, use a valid current token at the password
prompt as described in [GITHUB_ACCESS.md](GITHUB_ACCESS.md).

```bash
(
  set -euo pipefail
  cd /afs/cern.ch/user/j/jgomespi/private/workspace/JPsiDstar_Run2

  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= pull --ff-only origin main

  if [ -n "$(git status --porcelain)" ]; then
    printf '%s\n' "Checkout has local changes; inspect git status before this test." >&2
    exit 1
  fi

  mkdir -p logs
  export JPSIDSTAR_PYTHON=/eos/user/j/jgomespi/.mamba-jpsidstar/envs/python310-jpsidstar/bin/python
  JPSIDSTAR_RUN="runs/validation_$(date -u +%Y%m%dT%H%M%SZ)"
  JPSIDSTAR_LOG="logs/${JPSIDSTAR_RUN##*/}.log"
  test ! -e "$JPSIDSTAR_RUN"
  test ! -e "$JPSIDSTAR_LOG"
  git rev-parse HEAD > "$JPSIDSTAR_LOG.commit"

  nohup bash scripts/run_lxplus.sh all \
    --paths "$PWD/config/paths.lxplus.json" \
    --run-dir "$JPSIDSTAR_RUN" \
    --mixing-reference rebuilt-772 --hash-mixing \
    > "$JPSIDSTAR_LOG" 2>&1 < /dev/null &

  printf '%s\n' "$!" > "$JPSIDSTAR_LOG.pid"
  printf '%s\n' "$JPSIDSTAR_RUN" > logs/latest_validation_run.txt
  printf 'RUN=%s\nLOG=%s\n' "$JPSIDSTAR_RUN" "$JPSIDSTAR_LOG"
)
```

The block stops if updating fails or source changes are present. Every attempt
uses a new run directory. Starting the background process is not a pass.
Wait for this run to finish before updating the checkout again.

The `all` stage captures imports and installed packages, hashes the 18 ROOTs
and the complete mixing pool, regenerates efficiency-response covariances,
executes the full nominal notebook with production statistics and a rebuilt
mixing cache, then validates its saved results. It does not regenerate the
upstream efficiency maps, raw candidate reservoirs, selected ROOTs or sWeights.
Those are frozen inputs to this route.

## Progress within a long cell

The production configuration in cell 17 builds 5,000 joint replicas and three
source-isolation ensembles of 12,000 replicas each: 41,000 replica iterations
for the nominal grid. The source ensembles support uncertainty diagnostics.
A high CPU load shows computation, but does not establish which replica has
been reached or that a numerical result is valid.

The original standard-library executor captured cell stdout/stderr in memory
and only reported cell boundaries. Thus a progress bar could remain hidden
throughout this long cell. The updated executor mirrors cell output to
`execution.log` immediately while retaining the original text in the executed
notebook. Carriage-return progress updates are separated into log lines for
readable `tail` output. Per-replica bars require the notebook's optional
`tqdm` import to be available.

The launcher now writes `run_status.json` before starting the environment
check. While waiting for environment, notebook and validation subprocesses,
it publishes the status and synchronizes regular log files with `fsync` every
30 seconds. It also publishes at stage transitions. The ROOT/mixing preflight
runs in the launcher itself; its timestamp can remain unchanged during hashing.
`phase`, `host`, `launcher_pid`, `child_pid` and `last_update_utc` describe the
current observation. A heartbeat shows that the launcher is waiting; it is
not a replica counter or a numerical validation pass.

This matters on AFS: Python stream flushing can leave writes in the local
client cache until the file is closed or synchronized. A log viewed from a
different node may therefore look empty. See the OpenAFS documentation on
[save-on-close semantics](https://docs.openafs.org/AdminGuide/HDRWQ29.html).
The empty logs observed on the original launch host do not establish a cause
for the incomplete October attempt.

`nominal/executed.ipynb` is now an atomic checkpoint, written at startup and
after every completed code cell. Inspect
`metadata.stdlib_execution.completed` and `last_completed_cell`; the existence
of that file alone does not mean the notebook finished. A failed cell also
preserves its text output and error. Checkpoints preserve evidence; they do
not serialize the live Python namespace or resume execution at the next cell.

SIGTERM and keyboard interruption are recorded as `status: interrupted` when
the launcher can handle the signal and write its output. The active child is
terminated and waited for. SIGKILL, node loss and storage failure cannot be
made to run finalization code: a stale `running` record must be checked on the
recorded host, rather than interpreted as a successful or still-active run.

These changes affect execution records and persistence. Notebook source,
replica counts, seeds, fit settings and numerical tolerances are preserved.
Local tests exercise live logs, real SIGTERM handling, a checkpoint surviving
a killed next cell, and atomic JSON replacement failure. The updated launcher
completed the owner nominal recovery described above. A running process retains
its loaded source; update the checkout only after that attempt has ended.

## Recover using the completed covariance stage

The following owner-specific route checks the completed systematics notebook
from the incomplete October run, verifies that the covariance JSON and its
three matrix files exist, then starts the nominal notebook in a new directory.
The nominal notebook runs from its first cell with production statistics,
rebuilds the mixing pool and performs the normal numerical validation.
The earlier directory remains evidence. If the covariance check fails, use
the fresh `all` procedure above instead of reusing an incomplete bundle.

```bash
(
  set -euo pipefail
  cd /afs/cern.ch/user/j/jgomespi/private/workspace/JPsiDstar_Run2

  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= pull --ff-only origin main
  if [ -n "$(git status --porcelain)" ]; then
    git status --short
    printf '%s\n' 'Checkout has local changes; inspect before running.' >&2
    exit 1
  fi

  export JPSIDSTAR_PYTHON=/eos/user/j/jgomespi/.mamba-jpsidstar/envs/python310-jpsidstar/bin/python
  JPSIDSTAR_SYSTEMATICS="$PWD/runs/validation_20261020T112904Z/efficiency_systematics"
  PYTHONNOUSERSITE=1 /usr/bin/python3 - "$JPSIDSTAR_SYSTEMATICS" <<'PY'
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
notebook = json.loads((root / 'executed.ipynb').read_text())
if notebook.get('metadata', {}).get('stdlib_execution', {}).get('completed') is not True:
    raise SystemExit('Covariance notebook is incomplete; use a fresh all run.')
summary = json.loads((root / 'efficiency_systematics_for_final.json').read_text())
files = [summary['year_response']['covariance_file'],
         summary['efficiency_binning']['covariance_file'],
         summary['combined_efficiency_response_covariance_file']]
for name in files:
    path = root / name
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit('Missing or empty covariance file: ' + str(path))
print('Completed covariance stage found:', root)
PY

  mkdir -p logs
  JPSIDSTAR_RUN="runs/nominal_recovery_$(date -u +%Y%m%dT%H%M%SZ)"
  JPSIDSTAR_LOG="logs/${JPSIDSTAR_RUN##*/}.log"
  test ! -e "$JPSIDSTAR_RUN"
  test ! -e "$JPSIDSTAR_LOG"
  git rev-parse HEAD > "$JPSIDSTAR_LOG.commit"
  nohup bash scripts/run_lxplus.sh nominal \
    --paths "$PWD/config/paths.lxplus.json" \
    --run-dir "$JPSIDSTAR_RUN" \
    --systematics-dir "$JPSIDSTAR_SYSTEMATICS" \
    --mixing-reference rebuilt-772 --hash-mixing \
    > "$JPSIDSTAR_LOG" 2>&1 < /dev/null &
  printf '%s\n' "$!" > "$JPSIDSTAR_LOG.pid"
  printf '%s\n' "$JPSIDSTAR_RUN" > logs/latest_validation_run.txt
  printf 'HOST=%s\nRUN=%s\nLOG=%s\n' "$(hostname)" "$JPSIDSTAR_RUN" "$JPSIDSTAR_LOG"
)
```

## Owner: inspect the last launched run

This block can be repeated while the job runs. It does not rerun the notebooks
or validate the same saved outputs again. The pointer records only the most
recent run launched with the block above; older runs and logs remain intact.

```bash
(
  set -euo pipefail
  cd /afs/cern.ch/user/j/jgomespi/private/workspace/JPsiDstar_Run2
  IFS= read -r JPSIDSTAR_RUN < logs/latest_validation_run.txt
  tail -n 40 "logs/${JPSIDSTAR_RUN##*/}.log"

  PYTHONNOUSERSITE=1 /usr/bin/python3 - "$JPSIDSTAR_RUN" <<'PY'
import json
from pathlib import Path
import sys

run = Path(sys.argv[1])
reports = [
    ('run_status.json', ('status', 'phase', 'host', 'launcher_pid', 'child_pid',
                         'last_update_utc', 'finished_utc', 'completed',
                         'numerical_validation_passed', 'error')),
    ('nominal/reproduction_validation_rebuilt_772.json',
     ('current_code_reference_passed', 'historical_result_contract_passed',
      'full_slide_27_reproduced')),
]
for relative, keys in reports:
    path = run / relative
    print('\n' + relative)
    if not path.is_file():
        print('Not available yet; inspect the log and process status.')
        continue
    data = json.loads(path.read_text())
    for key in keys:
        print(key + ':', data.get(key))
    for group in ('checks', 'mixing_input_checks', 'dd_region_checks'):
        for check in data.get(group, []):
            if not check['passed']:
                print('FAILED:', check)
PY
)
```

`run_status.json` now exists during execution. `status: running` and
`completed: false` are expected while it works; file presence is not a
completion test. A numeric PID is meaningful only on the recorded launch host.
To inspect the recorded process, use:

```bash
(
  set -euo pipefail
  cd /afs/cern.ch/user/j/jgomespi/private/workspace/JPsiDstar_Run2
  IFS= read -r JPSIDSTAR_RUN < logs/latest_validation_run.txt
  PYTHONNOUSERSITE=1 /usr/bin/python3 - "$JPSIDSTAR_RUN" <<'PY'
import json
from pathlib import Path
import socket
import subprocess
import sys

run = Path(sys.argv[1])
state = json.loads((run / 'run_status.json').read_text())
host = state['host']
if socket.gethostname() != host:
    raise SystemExit('Connect to the launch host before inspecting its PID: ' + host)
pid = state.get('child_pid') or state['launcher_pid']
try:
    arguments = subprocess.check_output(['ps', '-ww', '-p', str(pid), '-o', 'args='], text=True)
except subprocess.CalledProcessError:
    raise SystemExit('Recorded PID is absent; inspect status and retained outputs.')
if run.name not in arguments:
    raise SystemExit('Recorded PID belongs to a different process.')
subprocess.run(['ps', '-ww', '-p', str(pid), '-o', 'pid,ppid,etime,time,pcpu,stat,args'], check=False)
PY
)
```

For attempts made before live status was added, a missing `run_status.json`
does not distinguish ongoing computation from an unrecorded interruption.
Consult the original launch host and preserve the existing output directory.

The computational pass requires `completed: true`,
`numerical_validation_passed: true` and `current_code_reference_passed: true`.
A fresh failure requires diagnosis; preserve the log, executed notebook,
input hashes and environment instead of changing tolerances or replacing
reference values.

`historical_result_contract_passed: false` is expected for this complete-pool
reference: the historical DD cache loaded 771 files. Likewise,
`full_slide_27_reproduced: false` remains an explicit unresolved result, not a
successful reproduction of the slide. The formula and covariance of the
combined template/DD estimate still have to be recovered or established.

## Independent CMS account

After accepting GitHub access and cloning into that account's own workspace,
run this from the root of its checkout, using its own CERN authentication:

```bash
(
  set -euo pipefail
  test "$(id -un)" != jgomespi
  test -f scripts/check_cern_access.py
  PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_cern_access.py \
    --paths config/paths.lxplus.json \
    --output "logs/access_$(id -un)_$(date -u +%Y%m%dT%H%M%SZ).json"
)
```

Use the actual output report to distinguish ROOT/mixing reads from runtime
archive access. No credential or proxy is transferred from the owner.

If input and runtime-file reads pass, test whether the recorded interpreter
actually imports the required packages from that other account:

```bash
(
  set -euo pipefail
  export JPSIDSTAR_PYTHON=/eos/user/j/jgomespi/.mamba-jpsidstar/envs/python310-jpsidstar/bin/python
  bash scripts/run_lxplus.sh environment --paths "$PWD/config/paths.lxplus.json"
)
```

This deliberately tests the recorded personal interpreter; it does not assume
that it is shared. If it fails, preserve the report and establish a runtime
accessible to that account. A readable interpreter binary is insufficient.
After a suitable runtime and input location are established, the other account
must also complete a fresh `all` run to demonstrate numerical reproduction.

A successful second-account test demonstrates the tested identities and paths.
CMS-wide availability still requires the intended storage/group access policy.
It also does not demonstrate installation from a newly packaged environment.

## Remaining release work

Before claiming autonomous reproduction beyond the owner, preserve the frozen
input files and validated runtime in an agreed maintained location, compare
source/destination content hashes, and test that location. The complete mixing
hash inventory from `input_preflight.json` and the run's `environment.json`
are records to retain. The packed Condor runtime is a separate upstream input;
it has not been shown to be the nominal-fit runtime.

Recover or define the combined-result calculation and its shared covariance
before claiming the final slide is reproduced. Reproduction from raw data also
needs the exact selected-event and sWeight production provenance resolved.
The earlier historical-cache mismatch must remain visible in result reports.
