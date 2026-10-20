# Upstream producers and how they connect to the final fit

The normal final-result reproduction uses the frozen CERN inputs. These
producers explain how those input classes are made. Their complete execution
has not been repeated as part of packaging this repository.

## Efficiency production and final maps

Work from `efficiency/`, because the original programs resolve configuration and
output paths relative to that directory. The processor fills weighted numerator
and denominator sums; the driver produces differential maps and raw statistical
payloads for each component and year. The finalizer reconstructs common-grid
maps from those raw sums rather than interpolating already-divided maps.

```bash
cd efficiency
# Use the actual JPsiDstar efficiency environment first.
bash scripts/run_efficiencies.sh 2017_2018
python tools/refinalize_2017_2018_common.py
python tools/audit_final_2017_2018.py
```

The production environment is historically Python 3.9 with the Coffea 0.7 stack;
the final-fit environment is historically Python 3.10. Do not assume these are
interchangeable. Capture the actual interpreter/package set before regenerating
maps. The efficiency processor also references external pileup/muon calibration
files in Mapse's AFS area. Those external calibration files and remote ROOT
availability have not been revalidated in this packaging step.

The eight exact 2018 lists are retained in `efficiency/inputs/caltech/`.
`run_efficiencies.sh` reuses existing lists by default. Refreshing the remote
catalog deliberately changes input provenance and is not needed for the frozen
reproduction. The 2017 directories and the empty pending 2016 entries are
recorded in `config/samples.yaml`.

The selected final grids are:

| Map group | Final axes |
|---|---|
| Dimuon response, dimuon cuts and trigger | pT(J/psi) = [25, 30, 50, 100] GeV; abs(y) = [0, 0.9, 1.2] |
| pT association | pT(J/psi) = [25, 100] GeV; pT(D*) = [4, 10, 20, 30, 60] GeV |

The final map contract requires N_eff >= 25 and raw-sum reconstruction. The old
grid-search scripts are unnecessary once these grids are fixed. The final map
validation is retained because it checks the maps actually consumed by the fit.
New ROOT serialization may change binary file hashes even when histogram
payloads agree; regeneration requires a payload comparison and a new recorded
input manifest before replacing the frozen reference inputs.

## Mixing reservoir production

The authoritative producer is the AFS `JPsiDstar_data_preparation` area collected
on 19 October 2026. Its `prepare_mixing.py` differs from the older EOS copy. The
active wrapper uses `--disable-hlt` and writes the `output_noHLT_preassoc_v1`
campaign. The final fit later consumes these candidate reservoirs.

The compact `reference/mixing_inputs.json.gz` contains 772 active jobs and their
input URLs. It removes the two bad raw files documented in the successful retry
manifests. Pilot queues and retry-only job submissions are excluded.

The original wrapper and submit file in `preparation/` preserve the collected
production settings, including owner-specific runtime, proxy and output paths.
Use the materializer below to create runnable copies; do not submit the original
template directly. The original AFS source area need not be accessible.

Prepare an isolated job directory, a distinct writable EOS-user destination,
and an explicitly selected runtime URI:

```bash
python scripts/materialize_mixing_inputs.py runs/mixing_jobs_001 \
  --eos-output-root /eos/user/YOUR_INITIAL/YOUR_ACCOUNT/JPsiDstar/output_reproduction_001 \
  --runtime-xrd root://eosuser.cern.ch//eos/user/OWNER/ACCOUNT/runtime/python310-jpsidstar-conda-pack.tar.gz \
  --proxy /absolute/path/to/an/existing/valid/x509_proxy
```

Replace the example paths with verified locations. The command restores the
filelists, queue, producer and worker wrapper; it submits no jobs. It rewrites
the output, runtime URI and proxy path and records them in `production_paths.json`.
It does not copy proxy contents. The recorded original runtime URI is retained
in `config/paths.lxplus.json`; its access from another account or Condor worker
has not been established. Verify runtime reads and imports in one worker before
an explicit production submission. This materializer's output endpoint remains
`eosuser.cern.ch`; use an EOS-user output path, or adapt and validate that endpoint
before using a different EOS instance.
The materializer rejects the frozen mixing output area as a destination.

## Selected data, sWeights and selected MC

The final fit uses ten selected-event ROOT files whose hashes are in the input
manifest. The original signal-extraction/ntupling implementation that created
these exact ROOTs has not been reconciled with the legacy `analysis_fit` GitHub
repository. An old repository filename is not sufficient evidence that it made
the frozen inputs. For the autonomous final-fit rerun, retain access to the
fingerprinted staged ROOT files. A complete raw-data-to-result release needs
that additional upstream provenance closed explicitly.

## Original MC storage and access

The 2017 sources are the private EOS areas made publicly readable by Prof. Mapse
Barroso (UERJ-Brazil), under `/eos/user/m/mabarros/Monte_Carlo/dps_official/`,
and Sandro Fonseca (UERJ-Brazil), under `/eos/user/s/sfonseca/LHE_SPS/`. The 2018
CALTECH T2 inputs are identified by the exact frozen XRootD URLs in
`efficiency/inputs/caltech/`. The analysis owner confirms those original sources
are public for this work; they are not relocated or audited in the private-area
correction. See [CERN_ACCESS.md](CERN_ACCESS.md) for the separate status of Joao's
selected inputs and runtimes.
