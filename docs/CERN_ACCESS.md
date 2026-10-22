# CERN access and input storage

A GitHub checkout gives access to the selected code. It does not grant CERN
storage access or install the analysis environment. This repository is private,
so collaborators also need GitHub access before cloning it. Complete
[terminal authentication](GITHUB_ACCESS.md) before running the checks below.

## Evidence received on 20 October 2026

Two owner reports were supplied from `jgomespi` on `lxplus9103.cern.ch`.
The initial ACL/read report is summarized in
`reference/cern_access_owner_20261020.json`. The later complete input-access
check is summarized in `reference/cern_access_owner_complete_20261020.json`.
For the latter, the console summary was received; its full local JSON report
has not yet been collected. Neither report was run under another CMS identity.

| Dependency | What the report establishes | How the release uses it |
|---|---|---|
| Private AFS efficiency production area | Tested private directories grant rights only to the owner and administrators | Selected code, configs and CALTECH lists are already in `efficiency/`; use this checkout |
| Private AFS `JPsiDstar_data_preparation` area | Same restricted ACLs | Producer, worker template and frozen 772-job catalog are already included; materialize a new job area |
| EOS selected ROOT files and efficiency maps | All 18 passed their frozen SHA256 checks as the owner | Still external; another account must test access or use verified identical copies |
| EOS mixing pool | The later owner check opened all 772 expected files, read their first 32 bytes, and confirmed the exact file set | 2,679,884,197 bytes; complete content hashes and another-account test remain pending |
| Personal EOS Python and Condor archive | Both owner read checks passed | Availability to others and complete environment operation remain separate tests |

The AFS paths under `/afs/cern.ch/user/j/jgomespi/private/workspace/` resolve
to `/afs/cern.ch/work/j/jgomespi/private/workspace/`. The tested private
directories have no ordinary CMS read/lookup grant. AFS ACLs, including lookup
rights along the path, control access; permissive UNIX file modes do not
override those ACLs. See the [OpenAFS reference](https://docs.openafs.org/Reference/1/fs_listacl.html).

The EOS home directory is mode `700`; the tested analysis, mixing, map and
runtime directories are `755`. Their recorded system ACL is
`u:jgomespi:rwx,u:cbackeosro:rx`; `user.acl` and `sys.eval.useracl` are absent.
This does not establish either general permission or general denial for the
analysis files. EOS evaluates direct-parent/file permissions and can fall back
to UNIX modes. Mounted-path and XRootD access must be tested through the route
actually used. See the [EOS permission rules](https://eos-docs.web.cern.ch/configuration/permission.html).

## Test with the identity that will run the analysis

From an updated checkout in that account's own workspace:

```bash
(
  set -e
  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= pull --ff-only origin main
  PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_cern_access.py \
    --paths config/paths.lxplus.json --output logs/access_$(id -un)_001.json
)
```

The owner has completed this check successfully. It still needs to run from a
different CMS account on lxplus using that account's own normal CERN authentication. Do not copy credentials
or proxies between accounts. A successful test is evidence for the tested
account, not proof that every CMS account has permission. A claim of CMS-wide
access also needs an appropriate group/storage policy.

The command uses the system Python standard library. It hashes all 18 ROOT
files, opens and reads the first 32 bytes of every expected Coffea file, and
checks the exact 772-file name set. It records missing inputs, denied reads and
directory-listing errors separately. It also reports file sizes and tests reads
of the runtime files recorded in the selected profile. It does not execute that
Python, unpickle Coffea, run a fit, submit jobs, change permissions, or test
XRootD authorization. A failed runtime-archive read does not by itself mean
that the final-fit event files are inaccessible; inspect `inputs` and
`runtime_files` separately.

The owner's nominal recovery on 22 October passed imports, input preflight and
the `rebuilt-772` calculation after requesting `--hash-mixing`.
See [the run record](../reference/lxplus_nominal_recovery_20261022.json).
Retain that run's `input_preflight.json` as the complete mixing-content inventory;
its full JSON has not yet been collected here. This later owner success does
not establish access for another CMS account or fingerprint the Condor runtime.

For preservation of both mixing and runtime contents, use a new report path:

```bash
PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_cern_access.py \
  --paths config/paths.lxplus.json --hash-mixing --hash-runtime \
  --output logs/cern_access_fullhash_001.json
```

This reads the entire pool and runtime files and can take longer than the
32-byte access check. The command is already available in the successfully
cloned version; no Git update is needed to run it. These new mixing
hashes record the current files; there is no frozen historical mixing-content
hash reference to compare against. A new report path is required for each test.

The default runtime read test uses the historical interpreter path. Use
`--runtime-python /absolute/path/to/your/environment/bin/python` to inspect
another interpreter file. A readable executable alone does not prove that its
shared libraries, Python modules or environment directories are usable.

## Select inputs and Python explicitly

`config/paths.lxplus.json` is the recorded owner profile. It is retained for
traceability and owner reruns; it is not a shared-installation declaration.
If that profile passes for the account doing the run, select it explicitly:

```bash
export JPSIDSTAR_PATHS="$PWD/config/paths.lxplus.json"
```

For a verified copy elsewhere, start with `config/paths.example.json`, edit all
four roots to real absolute paths, and select that new file instead. Preserve
the relative layout: `data_root` is the directory containing `Data/`, whereas
`efficiency_root` contains the eight map ROOTs directly. Run the same access
test with the new profile. Do not change the ROOT hashes to make a copy pass.

Every caller must also select a validated analysis interpreter:

```bash
export JPSIDSTAR_PYTHON=/absolute/path/to/your/validated/environment/bin/python
bash scripts/run_lxplus.sh environment --paths "$JPSIDSTAR_PATHS"
bash scripts/run_lxplus.sh preflight --paths "$JPSIDSTAR_PATHS"
```

For the owner, the interpreter that passed on 19 October was
`/eos/user/j/jgomespi/.mamba-jpsidstar/envs/python310-jpsidstar/bin/python`.
Other accounts must establish access and imports independently or provide
their own environment. A newly created environment has not yet been validated.
The existing Condor pack is a mixing-production input; it has not been shown
to reproduce the nominal fit. The launcher never substitutes a personal
interpreter automatically. Both notebooks use the explicitly supplied paths;
they no longer search another AFS/EOS production when a map is missing.

## What should be preserved in shared storage

The preferred destination is a group-managed EOS release area, with a named
maintainer, enough quota, read access for the intended CMS group, and writes
limited to maintainers. No such path or quota has been confirmed yet. A
dedicated release directory in personal EOS can be an interim option after
independent access tests; it still depends on that account's lifetime and quota.

Preserve only the inputs consumed by this release:

| Item | Scope |
|---|---|
| Frozen final ROOTs | Exactly the 18 files in `input_manifest.json`: 17,268,151 bytes in total |
| Mixing reservoirs | Exactly the 772 catalogued outputs, keeping their relative paths: 2,679,884,197 bytes in the complete owner inventory |
| Validated runtime archive(s) | Existing Condor archive for mixing; a separately verified fit environment if one is distributed |
| Identity records | ROOT hashes, complete mixing/runtime hashes, environment records, source commit and destination profile |

The known 18 ROOTs, mixing pool and existing Condor archive together occupy
3,294,511,099 bytes (about 3.29 GB). This uses the earlier measured 597,358,751-byte
Condor archive size; it is a capacity estimate, not a content fingerprint.
A separately packaged nominal-fit environment, new outputs and storage overhead
need additional space. The complete fit environment size has not been measured.

The code, configs, filelists and covariance checkpoint are already in GitHub.
Copying entire AFS workspaces, old scans, logs or caches is unnecessary.
Intermediate efficiency outputs can be regenerated with the included producer;
the current final-fit route consumes the eight frozen final maps. The full
raw-data-to-selected-ROOT/sWeight production provenance remains an open task
described in [UPSTREAM.md](UPSTREAM.md).

After a destination is confirmed, first inventory and fingerprint the source,
copy into a new release directory, compare source/destination hashes, and test
the destination with an independent CMS account. Only then add a shared profile
and call it supported. The current owner paths and source files stay preserved.
No shared copy or ACL change has been made by this correction.

## Public original MC sources

As confirmed by the analysis owner, the original sources below are already
publicly readable for this work and are outside this private-area investigation:

| Source | Recorded location |
|---|---|
| Prof. Mapse Barroso (UERJ-Brazil), private EOS made publicly readable | `/eos/user/m/mabarros/Monte_Carlo/dps_official/` |
| Sandro Fonseca (UERJ-Brazil), private EOS made publicly readable | `/eos/user/s/sfonseca/LHE_SPS/` |
| CALTECH T2 | Exact `root://k8s-redir.ultralight.org:1094//store/group/uerj/mabarros/...` URLs in `efficiency/inputs/caltech/*.txt` |

The configured original locations, frozen CALTECH lists and Mapse's public
calibration paths are retained. This audit does not relocate or recheck them.
