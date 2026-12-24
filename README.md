<p align="center">🌐 <b>English</b> · <a href="README.pt-BR.md">Português (Brasil)</a></p>

<div align="center">

# 🧭 Engineering Workflow

**Start any project with an AI-agent workflow that already works — with Claude Code, opencode or Codex, or with no AI at all.**

Templates, rules and a ready Docker dev sandbox. Point your AI agent at this
library and it sets up your project: branches, tests, pull requests, CI,
releases, and a sandbox you start with one command, on Windows, macOS or Linux.

[![License: Proprietary](https://img.shields.io/badge/license-Proprietary-red)](#-license)
[![Templates](https://img.shields.io/badge/templates-100%2B-8250df)](templates/)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS%20%7C%20WSL2%20%7C%20Windows-4c8bf5)](#-before-you-start)
[![Validated](https://img.shields.io/badge/validated-%60make%20check%60-22c55e)](#-working-on-this-library)

</div>

## 📑 Table of contents

- [✨ What you get](#-what-you-get)
- [✅ Before you start](#-before-you-start)
- [🚀 Set up a project](#-set-up-a-project)
- [🛠️ Every day in your project](#️-every-day-in-your-project)
- [⬆️ Keep it up to date](#️-keep-it-up-to-date)
- [🩺 Troubleshooting](#-troubleshooting)
- [⚙️ How it works](#️-how-it-works)
- [📚 Reference](#-reference)
- [🔧 Working on this library](#-working-on-this-library)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

## ✨ What you get

- **One command to start.** `make start` checks Docker, creates your `.env`,
  builds the image if needed, starts the sandbox in the background, and tells
  you what to run next.
- **AI agents already installed.** Claude Code, opencode and Codex live inside
  the project's Docker image. `make claude-auto` (or `opencode-auto`,
  `codex-auto`) starts one inside the container, not on your machine.
- **Or code by hand.** `make shell` opens a terminal inside the same sandbox,
  with every tool the project needs. No AI is required for anything.
- **Sign in once.** Each agent asks for its login the first time and keeps it
  in a Docker volume. Restarts and rebuilds keep you signed in.
- **Upgrade in one command.** `make agents-upgrade` moves every agent to its
  latest release and keeps your logins.
- **Windows, macOS and Linux.** The same command names work everywhere. On
  Windows without WSL2, run them through `python scripts/dev-up.py`.
- **One set of rules for every agent.** `AGENTS.md` and three instruction
  files (workflow, testing, memory) tell every agent how to work: issue →
  branch → pull request → merge, tests before a merge, no secrets in commits.
- **Your secrets stay hidden.** Inside the sandbox, `.env` is an empty
  read-only file for every agent, and the sandbox refuses to start while
  another secret file is in the project.
- **Release tooling** for projects that ship a program: archives for every
  platform, checksums, Windows icons, and a verified GitHub Release.

## ✅ Before you start

You need three things. The table says how to get each one on your system.

| You need | Linux | macOS | Windows |
|---|---|---|---|
| **Docker**, running | [Docker Engine](https://docs.docker.com/engine/install/) + Compose plugin | [Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/) | [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) with the WSL2 backend |
| **Git** | your package manager | `xcode-select --install` | [Git for Windows](https://git-scm.com/download/win), or Git inside WSL2 |
| **make** | usually installed (`sudo apt install make`) | `xcode-select --install` | inside WSL2 (recommended), **or** Python 3.10+ to use `scripts/dev-up.py` |

To use AI you also need an account or API key for at least one agent:
[Claude Code](https://claude.com/claude-code), [opencode](https://opencode.ai)
or [Codex](https://developers.openai.com/codex). You do not install the agents
yourself: they come inside the sandbox.

> [!TIP]
> **On Windows, use WSL2 if you can.** Install it with `wsl --install` in an
> administrator PowerShell, open Ubuntu, and work from your Linux home folder
> (`~/`), not `/mnt/c`. Every `make` command then works as on Linux, and file
> changes are much faster.

On Linux, add yourself to the `docker` group once, so Docker works without
`sudo`: `sudo usermod -aG docker "$USER"`, then log out and back in.

## 🚀 Set up a project

This works for a **new** project and for an **existing** one. The agent reads
what is already there and only adds what is missing.

**1. Get this library** next to your project:

```bash
git clone https://github.com/<owner>/engineering-workflow.git
```

**2. Describe your project.** Copy the context template into your project and
fill it in: name, what it does, its language and its commands. Short answers
are fine.

```bash
cp engineering-workflow/templates/PROJECT_CONTEXT.md.template my-project/PROJECT_CONTEXT.md
```

**3. Ask your agent to set it up.** Open your agent in your project folder (on
your computer, for this first step only) and say:

> *"Read `../engineering-workflow/WORKFLOW_PROMPT.md` and use it to configure
> this project. The templates are in `../engineering-workflow/templates/`."*

The agent fills in `AGENTS.md`, the Makefile, the Docker sandbox, the CI and
the GitHub settings, replacing every placeholder with your project's values.
For an empty repository, add *"prepare the repository only"*: it does the
setup, writes no application code, and stops at the first pull request.

**4. Start the sandbox:**

```bash
cd my-project
make start
```

From now on you work inside the sandbox. See the next section.

<details>
<summary>No AI agent? Set up by hand</summary>

Copy the templates you need and replace each `<placeholder>`:

```bash
cp engineering-workflow/templates/AGENTS.md.template          my-project/AGENTS.md
cp engineering-workflow/templates/Makefile.template           my-project/Makefile
cp engineering-workflow/templates/Dockerfile.template         my-project/Dockerfile
cp engineering-workflow/templates/docker-compose.yml.template my-project/docker-compose.yml
```

Copy files one by one and drop the `.template` suffix; do not copy the whole
folder. The [placeholder table](#-reference) says what to put in each one.

</details>

## 🛠️ Every day in your project

These commands work in every project set up with this library.

| I want to… | Linux, macOS, WSL2 | Windows without WSL2 |
|---|---|---|
| **start** (first time and every day) | `make start` | `python scripts/dev-up.py start` |
| work with Claude Code | `make claude-auto` | `python scripts/dev-up.py claude-auto` |
| work with opencode | `make opencode-auto` | `python scripts/dev-up.py opencode-auto` |
| work with Codex | `make codex-auto` | `python scripts/dev-up.py codex-auto` |
| code by hand (a shell inside) | `make shell` | `python scripts/dev-up.py shell` |
| follow the logs | `make logs` | `python scripts/dev-up.py logs` |
| check that everything is fine | `make doctor` | `python scripts/dev-up.py doctor` |
| run the tests and checks | `make check` | inside `shell`: `make check` |
| stop | `make stop` | `python scripts/dev-up.py stop` |
| see every command | `make help` | `python scripts/dev-up.py help` |

**Auto or not?** The `-auto` commands let the agent work without asking before
each action. That is safe enough because it runs **inside the container**: it
can change your project folder, but not the rest of your computer. Drop
`-auto` (`make claude`) to approve each action yourself.

| | Claude Code | opencode | Codex |
|---|---|---|---|
| without prompts | `make claude-auto` | `make opencode-auto` | `make codex-auto` |
| asks before each action | `make claude` | `make opencode` | `make codex` |
| `.env` protection | hidden in the sandbox + deny list | hidden in the sandbox + deny list | hidden in the sandbox |

## ⬆️ Keep it up to date

| I want to… | Run |
|---|---|
| upgrade every AI agent to its latest release | `make agents-upgrade` |
| upgrade one agent | `make claude-upgrade` (or `opencode-upgrade`, `codex-upgrade`) |
| see agent versions, logins and newer releases | `make agents-version` |
| apply a change to the Dockerfile | `make dev-build` (`make start` tells you when) |
| bring a project up to the newest workflow | `git pull` in this library, then ask your agent: *"Read `../engineering-workflow/WORKFLOW_PROMPT.md` and update this project's workflow to it."* |

Logins survive upgrades and rebuilds. Only `make reset` signs you out: it
deletes the sandbox's volumes, including the logins and any local database.

## 🩺 Troubleshooting

Run `make doctor` first. It checks Docker, the image, the GitHub token, the
sandbox and every agent's login, and says what to do for each problem.

**"Docker is installed but not running"**: start Docker Desktop and wait
until it says it is running. On Linux: `sudo systemctl start docker`.

**"permission denied" when talking to Docker (Linux)**: your user is not in
the `docker` group. Run `sudo usermod -aG docker "$USER"`, then log out and in.

**"host port … is already in use"**: another program uses the port. Start
on another one: `HOST_PORT=8090 make start`.

**"the dev image is out of date"**: the Dockerfile changed since the image
was built. Run `make dev-build`, then `make start`. Logins are kept.

**`make` fails on Windows** (`'test' is not recognized`, `missing separator`):
`make` needs a POSIX shell. Use WSL2, or the same command through Python:
`python scripts/dev-up.py start`. If PowerShell blocks scripts, run
`powershell -ExecutionPolicy Bypass -File .\scripts\dev-up.ps1 start`.

**`/bin/bash^M: bad interpreter` or `$'\r': command not found`**: the scripts
were checked out with Windows line endings. Fix the checkout once:

```bash
git rm --cached -r . >/dev/null && git reset --hard
```

**The app does not answer, or the agent cannot reach the internet**:
`make stop`, then `make start`. If it persists, run `make doctor`.

**Start completely fresh**: `make reset` (signs every agent out), then
`make start`.

## ⚙️ How it works

```text
your terminal ── make start / make claude-auto ──▶ docker compose ──▶ dev sandbox (Linux container)
                                                                     ├─ /workspace   ← your project folder
                                                                     ├─ claude, opencode, codex  (pinned in the image)
                                                                     └─ logins       ← Docker volumes, one set per project
```

- **The rules live in the repository.** `AGENTS.md` is the project's handbook.
  Claude Code reads `CLAUDE.md`, which imports it and the instruction files;
  opencode loads them through `opencode.json`; Codex reads `AGENTS.md`.
- **The agents live in the image.** The `Dockerfile` pins each agent's
  version, so everyone on the project runs the same one, on any system.
  Nothing comes from your computer except the project, your git config and
  your GitHub CLI login.
- **The logins live in volumes.** Each agent saves its own login in a named
  Docker volume, so re-creating or rebuilding the container keeps it. No API
  key goes through a config file.
- **The image knows what it was built from.** If you edit the Dockerfile,
  `make start` stops and tells you to run `make dev-build`, instead of quietly
  running the old image.
- **The guards are layered.** The container is the outer wall, which is why
  auto mode can skip prompts. Inside it, `.env` is hidden from every agent.
  CI runs on release pull requests, a branch gate checks branch names, and
  `make check` fails loudly instead of reporting a run that did nothing.

`WORKFLOW_PROMPT.md` is the 6-phase prompt the agent follows when it sets up or
updates a project:

| Phase | What happens |
|-------|---------|
| **1. Inspect** | read the project as it is now |
| **2. Configure** | add or update the project's configuration |
| **3. Identify** | find gaps in the workflow |
| **4. Improve** | fix them in place, each with a reason |
| **5. Record** | write down what changed and why |
| **6. Validate** | check that everything works and no secret leaked |

The agent **adapts** the files instead of copying them: placeholders get real
values, sections that do not apply are deleted, and nothing about this library
(its history, its issue numbers) ends up in your project.

## 📚 Reference

<details>
<summary>Every template, and what it is for</summary>

| Template | Purpose |
|----------|---------|
| `PROJECT_CONTEXT.md.template` | Structured project context — identity, stack, architecture, design decisions, status, and backlog; fills AGENTS.md placeholders automatically |
| `README.md.template` | Reader-first README: About and How to use first, developer detail last, always with a GitHub repository link |
| `README.pt-BR.md.template` | The same README in Brazilian Portuguese, linked both ways from the top; update both in one pull request |
| `SECURITY.md.template` | How to report a vulnerability privately (GitHub private reporting), and which versions get fixes |
| `AGENTS.md.template` | Starter agent configuration for your project |
| `opencode.json.template` | OpenCode config with agents and permissions |
| `Makefile.template` | `make check` target running every check in one command, plus opt-in compose targets |
| `WORKFLOW_PROMPT.dev.md.template` | Development-mode workflow prompt (8 phases: plan → branch → implement → test → PR → review/merge → release → cleanup) |
| `Dockerfile.template` | Dev image definition for projects that want a containerized dev environment; installs opencode, Claude Code and Codex at pinned versions |
| `docker-compose.yml.template` | Dev environment for the **demo path**: `docker compose up` works on Linux, macOS and Windows with no host prerequisites beyond Docker. Forwards `GH_TOKEN`/`GITHUB_TOKEN`; defaults host identity inline; invokes the entrypoint through `/bin/bash`; no host-only mounts, no docker socket |
| `docker-compose.agent.yml.template` | Overlay holding the host-only mounts (`~/.config/gh`, `~/.gitconfig`), merged by the developer entry points. No agent comes from the host: opencode, Claude Code and Codex are installed in the image, and their logins live in named volumes in the base file |
| `mise.toml.template` | Toolchain pins shared by host and dev image |
| `.gitattributes.template` | Pins `* text=auto eol=lf` so bind-mounted scripts parse inside the Linux container; `*.ps1/bat/cmd` stay CRLF |
| `.dockerignore.template` | Keeps VCS/agent/memory artifacts out of the dev image |
| `scripts/resolve-gh-token.sh` | Standalone helper (not wired by Dockerfile/compose templates) to resolve `GH_TOKEN`/`GITHUB_TOKEN` — validates with a bounded probe, falls back to the `gh` credential store, never echoes values |
| `scripts/dev-up.py.template` | Cross-platform launcher (stdlib only) for hosts without a POSIX shell — reproduces the Makefile targets on native Windows, including every agent in plain and auto mode |
| `scripts/agents-pin.py.template` | Shows and bumps the agents' pinned versions to the vendors' latest releases; `make agents-upgrade` runs it, then rebuilds |
| `scripts/agents-status.sh.template` | Each agent's version and whether it is signed in (exit codes only, never a credential); used by `make doctor` and `make agents-version` |
| `CLAUDE.md.template` | Claude Code entry point — imports `AGENTS.md` and the instruction files, so Claude follows the same rules |
| `.claude/settings.json.template` | Claude Code secret-file deny list, mirroring `opencode.json` |
| `scripts/dev-up.ps1.template` | Thin PowerShell wrapper around `dev-up.py` (locates Python, forwards args) |
| `scripts/dev-entrypoint.sh.template` | Sandbox entrypoint: starts the dev command (fast reload) when code exists, sleeps for shell access otherwise. Self-detects a stale CRLF checkout and prints the repair command |
| `scripts/open-in-sandbox.sh.template` | Interactive shell inside the sandbox (brings the stack up first) |
| `scripts/ensure-sandbox-running.sh.template` | Brings the sandbox up without gratuitous rebuilds |
| `scripts/setup-host-tools.sh.template` | Host bootstrap: mise install + gh auth + toolchain from mise.toml |
| `scripts/dev-sandbox-rc.sh.template` | `[SANDBOX]` prompt badge and terminal title inside the container |
| `scripts/screenshots.mjs.template` | Playwright harness for reproducible README screenshots (fail-loud guards, both themes, `SCREENSHOTS_DIR` override) |
| `scripts/add_to_path.sh.template` | Idempotent PATH installer for unix release archives — adds the extracted folder to `~/.bashrc` / `~/.zshrc` |
| `scripts/add_to_path.ps1.template` | Idempotent PATH installer for Windows release archives — adds the extracted folder to the user PATH and broadcasts the change |
| `docs/screenshots/README.md.template` | Screenshot regeneration guide, including the missing-fonts → blank-image gotcha |
| `.opencode/.gitignore` | Keeps opencode-generated files (`node_modules`, `package*.json`) uncommitted |
| `.opencode/agents/*.template` | Agent definitions (build, plan, reviewer; optional backend, frontend, visual, tester) |
| `.opencode/instructions/*.template` | Workflow, testing, and memory conventions |
| `.agents/skills/*.template` | Skills (github-workflow command cookbook) — Codex reads `.agents/skills/`; ship the same files in `.claude/skills/` for Claude Code and opencode |
| `.github/workflows/ci.yml.template` | Release-only CI (dev → main) |
| `.github/workflows/ci.node.yml.template` | Node component CI (release-only) |
| `.github/workflows/ci.go.yml.template` | Go component CI (release-only) |
| `.github/workflows/ci.python.yml.template` | Python component CI (release-only) |
| `.github/workflows/ci.flutter.yml.template` | Flutter component CI (release-only) |
| `.github/workflows/ci.rust.yml.template` | Rust component CI (release-only) |
| `.github/workflows/ci.mixed.yml.template` | Mixed components CI (release-only) |
| `.github/workflows/release.go.yml.template` | Release workflow: publishes the platform matrix to a GitHub Release on a `v*` tag (checksums included) |
| `.github/workflows/release.go-gui.yml.template` | Release workflow for a project with a Fyne window: the four native-runner targets link it there, `gui-cross` builds the two arm64 windows with `fyne-cross`, and `publish` waits on a Windows smoke test |
| `.github/workflows/branch-gate.yml.template` | Branch gate: fails a pull request whose branch does not follow the model (feature branches to `dev`, `dev` to `main`) — a guard rail, not a lock |
| `.github/CODEOWNERS.template` | Reviewer assignment rules |
| `.github/ISSUE_TEMPLATE/*.template` | Bug report and feature request templates |
| `.github/pull_request_template.md.template` | PR template |
| `.gitignore.template` | Comprehensive gitignore |
| `dependabot.yml.template` | Dependabot with dependency grouping, targeting `dev` |
| `archetypes/*` | Starter folder archetypes (ai, api-backend, cli, game-multiplayer-text, game-single-player, mobile, web-frontend-only, web-full) |
| `components/makefile.component-*` | Per-component Makefile stubs (the Go one also carries the multiplatform release pipeline; each archive extracts into one folder named after it) |
| `go/internal/tools/winres/` | Windows resource generator and PE verifier (standard library only): icon, DPI-aware manifest and version block for every Go binary, generated on any host — called by the Go fragment's `release-bin` |
| `go/internal/tools/icns/` | macOS `.icns` writer (standard library only) — no `iconutil`, so a darwin archive is produced on any host |
| `go/cmd/app-gui/` | Fyne window entrypoint template: separate binary, embedded icon, `--version`/`--help` answered before a window opens |
| `assets/logo.png` | The single icon source; Windows resources are generated from it, so no committed `.ico` can drift |
| `LICENSE.template` | Proprietary license by default — copy it to the project root and set the README's license name to match |
| `LICENSE-MIT.template` | MIT license text, for projects that choose to open-source under MIT |
| `LICENSE-APACHE.template` | Apache-2.0 license text, for projects that depend on Apache-2.0 libraries |
| `NOTICE.template` | Attribution for those Apache-2.0 dependencies — Apache-2.0 section 4 requires the attribution to travel with the distribution |

</details>

<details>
<summary>Every placeholder, and what to set it to</summary>

Every `<placeholder>` must be replaced before the workflow functions. Copying a
template without filling these produces a valid-looking but silent no-op.

| Placeholder | Appears in | Set to |
|-------------|-----------|--------|
| `<project-name>` | `PROJECT_CONTEXT.md.template` | Your project's name |
| `<decision>`, `<why>` | `PROJECT_CONTEXT.md.template` | A settled design decision and the reason it was made |
| `<done>`, `<in-progress>`, `<next-task>`, `<following-task>` | `PROJECT_CONTEXT.md.template` | Status and backlog entries (backlog listed in build order) |
| `<github-repo-url>` | `README.md.template`, `PROJECT_CONTEXT.md.template`, `AGENTS.md.template` | Your repository URL (e.g. `https://github.com/you/your-project`) |
| `<backend-directory>` | `ci.yml.template`, `dependabot.yml.template`, `Makefile.template` | Backend path (e.g. `backend`) |
| `<frontend-directory>` | `ci.yml.template`, `dependabot.yml.template`, `Makefile.template` | Frontend path (e.g. `frontend`) |
| `<component-directory>` | `ci.*.yml.template`, `release.go.yml.template` | Path to the component the workflow builds (e.g. `backend`; use `.` for a single-component CLI) |
| `<entry-point>` | `ci.yml.template` | Backend entry module (e.g. `main.py`) |
| `<your-github-username>` | `CODEOWNERS.template`, issue/PR templates, `workflow.md.template` | GitHub handle for `ASSIGNEE` and code review |
| `<package-manager>` | `AGENTS.md.template` | `uv`, `poetry`, `npm`, etc. |
| `<backend-test-command>`, `<frontend-test-command>`, `<backend-lint-command>`, `<frontend-lint-command>`, `<frontend-build-command>` | `testing.md.template`, `Makefile.template` | Real commands from your project |
| `<run-dev-command>`, `<run-migrations>` | `AGENTS.md.template` | Commands for local development |
| `<env-file-path>` | `AGENTS.md.template` | Path to your env file (never its contents) |
| `<base-image>` | `Dockerfile.template` | Base image for your stack (e.g. `node:20-slim`, `python:3.12-slim`) |
| `<install-command>` | `Dockerfile.template` | Dependency install command run at image build time |
| `<sys-packages>` | `Dockerfile.template` | OS packages your project needs (commented out by default) |
| `<host-port>`, `<container-port>` | `docker-compose.yml.template`, `Makefile.template` (`<host-port>`; empty when nothing is published) | Ports to publish from the dev container; the host side is overridable via `HOST_PORT` so two sandboxes can run at once |
| `<version>` | `docker-compose.yml.template` | Image tag for any infra service you enable |
| `<license>`, `<license-name>` | `README.md.template` | The license the project ships — the badge slug (`MIT`) and the name in the license section (`MIT`), kept in step with the `LICENSE` file you copy |
| `<year>`, `<copyright-holder>` | `LICENSE.template`, `LICENSE-APACHE.template`, `NOTICE.template` | The copyright year and the copyright holder |
| `<dependency-name>`, `<dependency-url>` | `NOTICE.template` | Each Apache-2.0 dependency you redistribute, with its homepage |

Verify nothing is left before committing:

```bash
grep -rn '<[a-z][a-z0-9-]*>' templates/ 2>/dev/null | grep -v node_modules | grep -v '\.template:.*#'
```

### Copying templates

**Copy `*.template` files individually and strip the suffix.** Do not
`cp -r templates/ <project>/`:

- The generated `.opencode/node_modules/` and `.opencode/package.json` are
  gitignored, so they are absent from `git ls-files` — but they are still on
  disk in a working checkout (~63 MB of opencode plugin dependencies). `cp -r`
  copies them anyway, along with a stray `package.json` your project does not own.
- The `.template` suffix is what marks a file as unconfigured. Renaming on copy
  is the signal that you filled it in.

```bash
# example: pull one template into a target project, rename, then edit
cp templates/AGENTS.md.template            ../myproject/AGENTS.md
cp templates/dependabot.yml.template       ../myproject/.github/dependabot.yml
cp -r templates/.opencode/.gitignore       ../myproject/.opencode/.gitignore
```

Note `.opencode/.gitignore` is an exception: it has no `.template` suffix,
because it needs no configuration and must ship byte-for-byte.

</details>

## 🔧 Working on this library

```bash
make check               # validate everything (the same thing CI runs)
make dev                 # opencode in auto mode on this repository
make dev AGENT=claude    # or AGENT=codex
make agents-version      # versions of the three agents on your computer
make agents-upgrade      # update the ones that are installed
```

`make check` runs `scripts/validate.py` (Python standard library only), which
holds 80+ regression guards: configs parse, templates keep their placeholders,
the secret guards deny real secrets, the sandbox keeps logins, the launcher and
the Makefile agree, and more. Each check guards a mistake a real project made,
and every one is listed in [AGENTS.md](AGENTS.md).

| I want to… | Read |
|---|---|
| understand the full workflow and agent rules | [AGENTS.md](AGENTS.md) |
| run the workflow methodology | [WORKFLOW_PROMPT.md](WORKFLOW_PROMPT.md) |
| report an issue or contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

**What this library does not do:** it has no application code; `make check`
validates the shape of the templates, not the behaviour of a project built
from them; and a release workflow change is unverified until a tagged run
executes it. Skipped is not passed.

## 🤝 Contributing

Issues, ideas and pull requests are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md). The review bar is the same for human and
agent-written code: say what was checked and what was not.

## 📄 License

Proprietary. All rights reserved.
