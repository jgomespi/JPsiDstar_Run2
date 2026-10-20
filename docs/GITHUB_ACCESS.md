# GitHub access from lxplus

`jgomespi/JPsiDstar_Run2` is private. Before cloning, the GitHub account must
have access to it and the terminal must be able to authenticate that account.
CMS membership and access to CERN storage do not grant GitHub access.
Authorizing a GitHub connector in ChatGPT does not log Git on lxplus into GitHub.

## Request access

To request access, email Joao at [joaopedro.fisicauerj@gmail.com](mailto:joaopedro.fisicauerj@gmail.com) and include
your GitHub username. Say whether you plan to rerun the analysis or also
contribute changes. Access is granted to your own GitHub account through a
collaborator invitation; accept the invitation before cloning.

Each person uses their own authentication, such as a GitHub SSH key or a
compatible personal access token. Creating a token does not grant access to a
private repository that the account cannot already access. The email request
is for repository access and setup help; the owner's personal token is not
shared with collaborators.

For this private repository owned by a personal account, GitHub collaborator
invitations grant both read and write access. Proposed source changes should
still use a separate branch and pull request. See
[GitHub's personal-repository permissions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository).

Cloning downloads the project. A commit records a change locally. Sending that
commit to GitHub with `git push` also requires repository write permission and
an authentication method that allows writes. Running the analysis does not
require a commit or push. See [contributing changes](REPOSITORY.md#contributing-changes).

## HTTPS for the repository owner

For `jgomespi`, an HTTPS clone can use a fine-grained personal access token
limited to reading this repository. A GitHub account password is not accepted
for HTTPS Git operations. No extra client installation is required.

In a browser, logged into the `jgomespi` GitHub account:

1. Open [New fine-grained token](https://github.com/settings/personal-access-tokens/new).
2. Set a name such as `lxplus-JPsiDstar` and an expiration, for example 30 days.
3. Under **Resource owner**, select `jgomespi`.
4. Under **Repository access**, choose **Only select repositories** and select
   `JPsiDstar_Run2`.
5. Under **Repository permissions**, set **Contents: Read-only**. Metadata read
   access is included automatically; no write permission is needed for cloning.
6. Generate the token and copy it for the password prompt below.

At the lxplus terminal, run this block. The parentheses keep `set -e` inside a
subshell: if cloning fails, the block stops without closing the login shell or
trying to run analysis files in the parent directory.

```bash
(
  set -e
  mkdir -p "$HOME/workspace"
  cd "$HOME/workspace"
  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= clone \
    https://github.com/jgomespi/JPsiDstar_Run2.git
  cd JPsiDstar_Run2
  git rev-parse HEAD
)
```

When prompted, enter your GitHub username, then paste the generated token at
`Password`. The token is not displayed while you type. Enter it only at that
prompt; do not put it in the clone URL, shell command, repository or chat.

The `env` and `git -c` options apply only to this invocation. They bypass graphical
askpass programs and configured credential helpers, so a headless lxplus shell
can prompt directly. They do not write the token to a credential file or change
global Git configuration. This route prompts again for later network operations;
the token must still be valid and have the required repository access.

## Colleagues and SSH

Each colleague needs access to the private repository through their own GitHub
account, after accepting the collaborator invitation. They must authenticate as
themselves. The owner's token must not be shared.

For collaborators, this guide uses SSH with their own GitHub account's key.
GitHub documents limitations for fine-grained tokens used as repository/outside
collaborators, so the owner's token-creation example above is not a universal
collaborator setup. If HTTPS is required, GitHub also documents personal access
tokens (classic) with the `repo` scope for private Git operations. Those tokens
have broader scope than the owner example; configure authentication for the
account and access actually needed. No collaborator needs the owner's token.

With GitHub SSH authentication already configured, clone using:

```bash
(
  set -e
  mkdir -p "$HOME/workspace"
  cd "$HOME/workspace"
  git clone git@github.com:jgomespi/JPsiDstar_Run2.git
  cd JPsiDstar_Run2
  git rev-parse HEAD
)
```

SSH authentication must first be configured for that account and host; an HTTPS
token does not configure SSH. See GitHub's
[SSH setup instructions](https://docs.github.com/en/authentication/connecting-to-github-with-ssh).
A working SSH identity still needs permission to access this repository.

## Update an existing HTTPS checkout

From inside the correct checkout, use the same terminal authentication route:

```bash
(
  set -e
  git status --short
  env -u GIT_ASKPASS -u SSH_ASKPASS GIT_TERMINAL_PROMPT=1 \
    git -c core.askPass= -c credential.helper= pull --ff-only origin main
  git rev-parse HEAD
)
```

For an SSH checkout with authentication already configured, use
`git pull --ff-only origin main` instead.

## Recognize a failed clone

`Invalid username or token` and `Password authentication is not supported`
are GitHub authentication errors; no project source has been downloaded.
The graphical `gnome-ssh-askpass` display warning is a separate prompt issue.
The HTTPS command above addresses terminal prompting, but a valid token is
still required.

If cloning fails, stop at that error. A later `cd: No such file or directory`
or `can't open file .../workspace/scripts/...` is a consequence of continuing
outside the missing checkout. If a destination already exists, inspect it
before deciding whether to use it; do not delete an existing checkout to retry.

After a successful clone, continue with the independent
[CERN storage checks](CERN_ACCESS.md) and [reproduction guide](REPRODUCE.md).
GitHub authentication, CERN file access and physics-environment validation are
separate requirements.

Official references: [GitHub tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
and [Git credential prompting](https://git-scm.com/docs/gitcredentials).
