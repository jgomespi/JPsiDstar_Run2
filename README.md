# J/psi + D* production in Run 2

This repository collects the code needed to rerun the current J/psi + D* template fit,
its efficiency-response systematics, and the mixed-event cross-check from the
recorded CERN inputs. It also preserves the active upstream
efficiency and mixing-production code. Other physics projects are outside its scope.

Start with **[the reproduction guide](docs/REPRODUCE.md)**. It explains the
physics goal, each program, the input contracts, and the exact execution order.

This repository is private. To request access, email [joaopedro.fisicauerj@gmail.com](mailto:joaopedro.fisicauerj@gmail.com)
with your GitHub username. After accepting the invitation, authenticate with
your own GitHub account; see [the access guide](docs/GITHUB_ACCESS.md).

## Run on lxplus

First complete [GitHub authentication on lxplus](docs/GITHUB_ACCESS.md).
For HTTPS, the `Password` prompt needs a personal access token. The GitHub
account password and the ChatGPT connector authorization do not authenticate
this terminal session.

```bash
(
  set -e
  mkdir -p "$HOME/workspace"
  cd "$HOME/workspace"
  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= clone \
    https://github.com/jgomespi/JPsiDstar_Run2.git
  cd JPsiDstar_Run2
  PYTHONNOUSERSITE=1 /usr/bin/python3 scripts/check_cern_access.py \
    --paths config/paths.lxplus.json --output logs/cern_access.json
)
```

The block stops if cloning fails. After a successful clone, it tests CERN
reads without the analysis Python stack.
The recorded profile passed the owner access check for all 18 ROOT hashes and
772 mixing reads. Access by other CMS accounts is still unverified. The original private AFS code directories are closed to other
ordinary accounts, and are not required by the checkout. Follow
**[CERN access and input storage](docs/CERN_ACCESS.md)** before running physics.
Select `JPSIDSTAR_PYTHON` explicitly and pass the verified profile with `--paths`.
The nominal run uses the included covariance bundle, rebuilds the mixing cache,
and validates saved results. Each attempt needs a new run directory.
The code and reference files are included here; event files remain on CERN
storage. This repository is private; cloning requires GitHub access and an
authenticated Git connection. See the guide for runtime requirements and
input access.

For a fresh full execution and the remaining acceptance tests, follow
[the validation procedure](docs/VALIDATION.md). It distinguishes a computational
pass from historical-slide reproduction and access by other CMS accounts.

## Entry points

| Task | Entry point |
|---|---|
| Check CERN reads without physics imports | `python3 scripts/check_cern_access.py --paths PROFILE --output NEW_REPORT.json` |
| Verify the selected analysis Python | `bash scripts/run_lxplus.sh environment --paths PROFILE` |
| Check frozen inputs and the 772-file mixing pool | `bash scripts/run_lxplus.sh preflight --paths PROFILE` |
| Rerun the final notebook using the frozen covariance bundle | `bash scripts/run_lxplus.sh nominal --paths PROFILE` |
| Regenerate efficiency-response covariances and rerun the final notebook | `bash scripts/run_lxplus.sh all --paths PROFILE` |
| Rebuild the upstream mixing job area, without submitting | `scripts/materialize_mixing_inputs.py` |

Every analysis execution creates a new directory under `runs/`. Event ROOT files,
Coffea pools, environment archives, proxies, compiled Python files, old notebooks,
and exploratory scans are excluded from this repository.

## Source and validation

The source collection was made on `lxplus9114.cern.ch` on **19 October 2026**.
The original lxplus and EOS directories were preserved. See
[source selection](docs/SOURCE_SELECTION.md) and [slide cross-validation](docs/SLIDE_CROSS_VALIDATION.md).

**Validation status:** the efficiency-systematics and nominal notebooks have now
completed on lxplus. The template fit, its errors, GOF and template-based
sigma_eff reproduce the historical reference. The complete mixing rebuild reads
772 files, while the historical cache was built with 771 successfully read files;
this changes DD f_DPS from 0.3404222 to 0.3409443. Both input references and the
algebraic explanation are preserved. The launcher validates complete rebuilds
against the explicit `rebuilt-772` reference and still reports the historical
difference. The baseline was established from the 19 October CERN calculation.
A second fresh nominal execution at commit `7b0241a` completed on 22 October
and passed `rebuilt-772`, including the strict final figure-layout audit.
It ran from the first cell in a new directory and reused the completed
20 October efficiency-systematics stage. This is an owner-account numerical
reproduction, not a new `all` execution or an independent CMS-account test.
See [the completed-run record](reference/lxplus_nominal_recovery_20261022.json) and
[the validation guide](docs/VALIDATION.md).
The final-slide combination provenance remains pending.

The full run started on 20 October remains recorded as
[incomplete](reference/lxplus_validation_20261020_incomplete_20261022.json).
The successful nominal recovery is separate evidence; it does not change that
earlier attempt's status. Live status, synchronized logs and completed-cell
checkpoints were observed during the recovery.

## Repository origin

This project continues the curated J/psi + D* work previously held on
`joao/jpsidstar-reproducible-release` in
[jgomespi/Efficiency_Quarkonia_OpenCharm](https://github.com/jgomespi/Efficiency_Quarkonia_OpenCharm).
The earlier Git history remains in that source repository, pinned by commit
in the origin record. This repository starts from the curated analysis snapshot.
The efficiency implementation derives from
[Mapse/Efficiency_Quarkonia_OpenCharm](https://github.com/Mapse/Efficiency_Quarkonia_OpenCharm).

The analysis uses the efficiency snapshot included here, so the documented
workflow requires one repository checkout. See
[repository scope and versioning](docs/REPOSITORY.md) for source attribution
and how to record the version used for a result. The remaining upstream
dependencies are described in [UPSTREAM.md](docs/UPSTREAM.md).
