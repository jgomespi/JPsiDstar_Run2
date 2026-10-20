# Repository scope and versioning

## One checkout for this analysis

`jgomespi/JPsiDstar_Run2` is the dedicated repository for associated
J/psi + D* production in Run 2. The main branch is `main`.
It includes the nominal fit, response systematics, mixing producer and the
efficiency implementation selected for this analysis.

The included efficiency snapshot fixes the code version used by the workflow.
A second repository checkout, submodule or moving efficiency branch is not a
runtime dependency. CERN event inputs, calibration files and the recorded
environments remain external dependencies described in the reproduction and
upstream guides.

The existing `jgomespi/Efficiency_Quarkonia_OpenCharm` fork remains available
for its original scope and history. This separation concerns only J/psi + D*.

## Origin and attribution

The migration starts from commit
`5f61efae2901e8eceaf8695472ca93a30e5112e4` on
`joao/jpsidstar-reproducible-release` in
[jgomespi/Efficiency_Quarkonia_OpenCharm](https://github.com/jgomespi/Efficiency_Quarkonia_OpenCharm).
The 66 commits reachable from that source remain in the original repository.
The prepared analysis snapshot is commit
`45b78446365e2c10234dc9d7024d4bdc644c6377` in that same repository.
`JPsiDstar_Run2` starts a separate Git history from the snapshot; those source
commits are provenance references, rather than parents of the new `main`.
The initial import retained the curated snapshot bytes. Subsequent path and
access changes are recorded in Git and `reference/source_provenance.json`.
Producer code, input fingerprints, covariance matrices and numerical references
remain unchanged by the access correction. One checkout contains all code required
by the documented analysis run.

The efficiency implementation derives from
[Mapse/Efficiency_Quarkonia_OpenCharm](https://github.com/Mapse/Efficiency_Quarkonia_OpenCharm).
Its selected CERN version and file fingerprints are recorded in
`reference/source_provenance.json`. The Git base used when curating the release
was `36c097718acbc78483311444a6fd39d4c2219f09`; the collected CERN efficiency
checkout was at `c62037d77954c32f727bd23a7668ad2304187e04`.
Their compared production code matched; the remote documentation was newer.

The source for the current nominal notebook is the CERN file with SHA256
`6da0af8c929d527df24ab7b61766a9e679faa925b56ddc715088a632a7c3e2ed`.
The release's path assignments and plot-layout correction are recorded
separately from that original fingerprint.

Machine-readable repository origin is in `reference/repository_origin.json`.
The selection rationale and actual CERN validation history remain in
[SOURCE_SELECTION.md](SOURCE_SELECTION.md).

## Record a reproducible result

For each result, retain the Git commit and any local diff, path configuration,
the run's environment and input reports, executed notebooks, result tables and
validation report. Record whether mixing used the historical cache or a complete
772-file rebuild. A numerical pass does not close the pending combined-result
provenance or physics systematic studies.

When changing an input or a method, keep the previous reference and document why
the new version differs. Changing a tolerance or replacing a reference number
is a separate decision from demonstrating that a run agrees with it.

An efficiency improvement made elsewhere must be reviewed as an explicit update
to the included snapshot, with its source commit and checks recorded. A mutable
upstream branch must not silently change the analysis.

Before starting new work on an existing clean checkout:

```bash
(
  set -e
  git status --short
  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= pull --ff-only origin main
  git rev-parse HEAD
)
```

For HTTPS, use your token at the password prompt as described in
[GITHUB_ACCESS.md](GITHUB_ACCESS.md). An already authenticated SSH checkout
can use a plain `git pull --ff-only origin main`.

Keep existing run directories as records of the commit that produced them.
Use a new directory for each execution after an update. Tags used for a result
should identify a fixed commit and describe the supported reproduction scope.

## Contributing changes

To request access or discuss a contribution, email Joao at
[joaopedro.fisicauerj@gmail.com](mailto:joaopedro.fisicauerj@gmail.com) with your GitHub username and a short description of the planned
change. Accept the repository invitation and use your own authentication as
explained in [GITHUB_ACCESS.md](GITHUB_ACCESS.md).

A normal reproduction needs a clone and read access; it does not need a commit.
A commit records source changes locally. Pushing changes to this repository
requires write permission and authentication that permits writes. The
read-only token used for the owner's clone example cannot push changes.

For a contribution, use a separate branch and select the files deliberately:

```bash
git switch -c work/my-change
# Edit the relevant source or documentation and perform the applicable checks.
git diff
git add path/to/changed_file
git diff --cached
git commit -m "Describe the change"
```

Replace the example branch, path and message with the actual contribution.
Git may first ask for your own author name and email; that identity is separate
from GitHub authentication. Inspect `git diff --cached` before the commit step.

Once repository write access and authentication are configured, push the branch
and open a pull request for review:

```bash
git push -u origin work/my-change
```

For HTTPS on lxplus, use the terminal authentication options in
[GITHUB_ACCESS.md](GITHUB_ACCESS.md), replacing its `pull` operation with this
`push` command. For SSH, use the configured account key. Keep event inputs,
runtime archives, credentials and generated run directories outside commits.
