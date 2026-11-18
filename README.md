<div align="center">

# 🧭 Engineering Workflow

**Start any project with an AI-agent workflow that already works — for opencode, Claude Code and Codex.**

A methodology, starter templates and a ready dev sandbox: copy them into a project,
fill in a few values, and your agent knows how to branch, test, open pull requests
and release — inside a container, on any OS.

[![License: Proprietary](https://img.shields.io/badge/license-Proprietary-red)](#license)
[![Templates](https://img.shields.io/badge/templates-100%2B-8250df)](templates/)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS%20%7C%20WSL2%20%7C%20Windows-4c8bf5)](#platforms)
[![Validated](https://img.shields.io/badge/validated-%60make%20check%60-22c55e)](#validation)

</div>

## ✨ What you get

- **One set of rules for every agent.** `AGENTS.md` and three instruction files
  (workflow, testing, memory) hold the rules. opencode, Claude Code and Codex all
  read them, so switching agents changes nothing about how the work is done.
- **A dev sandbox with the agents inside.** opencode, Claude Code and Codex are
  installed in the project's Docker image. `make opencode-auto`, `make
  claude-auto` or `make codex-auto` starts one, working in the container, not on
  your machine. Use whichever you like, or switch between them.
- **Sign in once.** Each agent asks for its API key or account the first time and
  keeps it in a Docker volume. Restarts and rebuilds keep you signed in.
- **Upgrades in one command.** `make opencode-upgrade`, `claude-upgrade` or
  `codex-upgrade` finds the latest release, updates the pin, rebuilds, and keeps
  your login. `make agents-upgrade` does all three.
- **A workflow that holds.** Issue → branch → PR → merge, `dev`/`main` branches,
  release-only CI, a branch gate, secret-file guards, and a validator
  (`make check`) that fails on the mistakes past projects actually made.
- **Release tooling** for projects that ship a binary: multi-platform archives,
  checksums, Windows icons and version info, a verified GitHub Release.

## 🚀 Quick start

**New or existing project:**

1. Copy `templates/PROJECT_CONTEXT.md.template` into your project as
   `PROJECT_CONTEXT.md` and fill it in (name, stack, commands).
2. Copy `WORKFLOW_PROMPT.md` into your project.
3. Open the project with any agent and say:
   *"Use the workflow prompt to configure this project."*

The agent fills in `AGENTS.md`, the Makefile, the sandbox, CI and the GitHub setup,
replacing every placeholder with your project's values. For an **empty
repository**, say *"prepare the repository"* instead: the agent does the setup
only, with no application code, and stops at the first setup PR.

## 🛠️ Everyday use (in a project built from these templates)

**1. Start the sandbox** (first time: builds the image):

```bash
make dev-up
```

**2. In a second terminal, start your agent.** Pick one. The first run asks you to
sign in (paste an API key or log in with your account), and the login is kept
from then on:

| | opencode | Claude Code | Codex |
|---|---|---|---|
| **work without prompts** | `make opencode-auto` | `make claude-auto` | `make codex-auto` |
| ask before each action | `make opencode` | `make claude` | `make codex` |
| upgrade to the latest release | `make opencode-upgrade` | `make claude-upgrade` | `make codex-upgrade` |
| what "auto" does | `--auto`: approves what `opencode.json` does not deny | `--dangerously-skip-permissions`: no prompts | `--dangerously-bypass-approvals-and-sandbox`: no prompts |
| `.env` protection in auto mode | yes: masked in the sandbox, plus `opencode.json` deny rules | yes: masked in the sandbox, plus `.claude/settings.json` deny rules | yes: masked in the sandbox (Codex has no file deny list, so this is its only guard) |

Auto mode lets the agent run commands without asking. That is safe enough
because it runs **inside the container**: it can change your project folder,
but not the rest of your machine. Claude asks once to confirm bypass mode, and
remembers the answer.

**3. The rest of the day:**

| I want to… | Run |
|---|---|
| check that everything is ready | `make doctor` (Docker, image, GitHub token, sandbox, each agent's login) |
| run every test and lint | `make check` |
| see versions, logins and newer releases | `make agents-version` |
| upgrade every agent at once | `make agents-upgrade` |
| apply a Dockerfile change | `make dev-build` (`dev-up` tells you when it's needed) |
| open a shell in the sandbox | `make dev-shell` |
| stop / restart | `make dev-down` / `make dev-restart` |
| create `.env` from the example | `make setup` (once; it never overwrites) |
| publish `docs/wiki/` to the GitHub wiki | `make wiki-push` |
| wipe everything, logins included | `make reset` |

On native Windows, run `python scripts/dev-up.py <command>`; the command names are
the same (`dev-up`, `opencode-auto`, `claude-auto`, `codex-auto`, `doctor`, ...).

## ⚙️ How it works

```text
your terminal ── make <agent>-auto ─▶ docker compose ──▶ dev sandbox (Linux container)
                                                          ├─ /workspace      ← your project (bind mount)
                                                          ├─ opencode, claude, codex   (installed in the image, pinned)
                                                          └─ logins          ← named volumes, one set per project
```

- **The rules live in the repository.** `AGENTS.md` is the project's handbook.
  opencode loads it plus `.opencode/instructions/*.md` through `opencode.json`.
  Claude Code reads `CLAUDE.md`, which imports the same files. Codex reads
  `AGENTS.md` natively.
- **The agents live in the image.** The `Dockerfile` pins each agent's version,
  so everyone on the project runs the same one, from any host OS. Nothing is
  mounted from your machine except the project, your git config and your GitHub
  CLI login.
- **The logins live in volumes.** Each agent writes its own credentials to its
  state folder (`~/.claude`, `~/.codex`, `~/.local/share/opencode`), and each of
  those folders is a named Docker volume. Re-creating or rebuilding the container
  keeps them. No API key passes through a compose variable.
- **The image knows what it was built from.** `make dev-build` labels the image
  with a hash of the `Dockerfile` and the files it copies. If you edit them,
  `dev-up` stops and tells you to rebuild, instead of quietly running the old one.
- **The guards are layered.** The container is the outer boundary, which is why
  auto mode can skip prompts. Inside it, `.env` is an empty read-only file for
  every agent, and the sandbox refuses to start while another secret file is in
  the checkout; opencode and Claude Code also deny reading `.env` files through
  their own configs. CI runs on release PRs, a branch gate checks
  branch names, and `make check` fails loudly rather than reporting a run that
  did nothing.

<a id="platforms"></a>

## 🖥️ Platforms

| Platform | Start the sandbox | Run an agent |
|---|---|---|
| Linux | `make dev-up` | `make opencode-auto` / `claude-auto` / `codex-auto` |
| macOS | `make dev-up` | `make opencode-auto` / `claude-auto` / `codex-auto` |
| Windows + WSL2 | `make dev-up` (inside WSL2) | `make opencode-auto` / `claude-auto` / `codex-auto` |
| Windows (native) | `python scripts/dev-up.py dev-up` | `python scripts/dev-up.py opencode-auto` (or `claude-auto`, `codex-auto`) |

To just see a project run, use `docker compose up`. It needs nothing but Docker.

## 🧭 The methodology

`WORKFLOW_PROMPT.md` is a 6-phase prompt an agent runs against a project:

| Phase | Purpose |
|-------|---------|
| **1. Inspect** | Understand the project's current state |
| **2. Configure** | Set up or update project-specific configuration |
| **3. Identify** | Find workflow improvements and gaps |
| **4. Improve** | Update the workflow in place with justified changes |
| **5. Record** | Log improvements in the changelog |
| **6. Validate** | Verify correctness and that no secrets leaked |

The agent **adapts** the files rather than copying them. Placeholders get real
values, sections that don't apply are deleted, and this library's own changelog
is stripped. A file that still carries another project's commands or history is
a defect.

<a id="validation"></a>

## 🔧 Working on this library

```bash
make dev                 # opencode in auto mode on this repo
make dev AGENT=claude    # or AGENT=codex
make check               # validate everything (the same thing CI runs)
make agents-version      # host versions of the three agents
make agents-upgrade      # update whichever are installed
```

`make check` runs `scripts/validate.py` (standard library only), which holds
75+ regression guards: configs parse, templates keep their placeholders, the
secret guards deny real secrets, the sandbox keeps logins, the launcher and the
Makefile agree, and more. Every check is listed in [AGENTS.md](AGENTS.md).

| I want to… | Read |
|---|---|
| understand the full workflow and agent rules | [AGENTS.md](AGENTS.md) |
| run the workflow methodology | [WORKFLOW_PROMPT.md](WORKFLOW_PROMPT.md) |
| report an issue or contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## 📦 Templates available

<details>
<summary>Every template, and what it is for</summary>

| Template | Purpose |
|----------|---------|
| `PROJECT_CONTEXT.md.template` | Structured project context — identity, stack, architecture, design decisions, status, and backlog; fills AGENTS.md placeholders automatically |
| `README.md.template` | Reader-first README: About and How to use first, developer detail last, always with a GitHub repository link |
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

## 🔖 Placeholders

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

## 🧠 Philosophy

- **Conditional over mandatory** — Rules use "when applicable", "if the project provides..."
- **Project-specific values stay out** — The workflow never contains project names, URLs, or credentials
- **Prefer automation** — Scripts and CI over long manual instructions
- **Parallel when beneficial** — Parallel agents for independent tasks, sequential for dependent ones
- **Documentation accuracy** — Verify claims match actual project state

## ⚠️ What this library does not do

- **No application code.** This is a template library only — there is no backend, frontend, or runtime to execute.
- **`make check` validates shape, not behavior.** It asserts file structure, placeholders, and workflow guardrails; it does not build or test a consuming project.
- **Release workflow changes are unverified until they run.** A workflow change proves nothing until a tagged run executes it — skipped is not passed.

## 🤝 Contributing

Issues, ideas, and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report issues, propose changes, and send patches. The review bar is the same for human and agent-written code — say what was verified and what was not.

<a id="license"></a>

## 📄 License

Proprietary. All rights reserved.
