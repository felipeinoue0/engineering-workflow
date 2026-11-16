<div align="center">

# 🧭 Engineering Workflow

**Reusable AI-agent development workflow for opencode, Claude Code and Codex.**

Configure any project with a proven 6-phase methodology, starter templates, and reference agent definitions.

[![License: Proprietary](https://img.shields.io/badge/license-Proprietary-red)](#license)
[![Templates](https://img.shields.io/badge/templates-100%2B-8250df)](templates/)
[![Platforms](https://img.shields.io/badge/platforms-Linux%20%7C%20macOS%20%7C%20WSL2%20%7C%20Windows-4c8bf5)](#platforms)
[![Validated](https://img.shields.io/badge/validated-%60make%20check%60-22c55e)](#validation)

</div>

## ✨ What's inside

```
engineering-workflow/
├── WORKFLOW_PROMPT.md      # Core workflow — copy into your project and run with OpenCode
├── AGENTS.md               # Reference agent configuration (demonstrates the pattern)
├── opencode.json           # Working OpenCode config with agents and permissions
├── Makefile                # `make check` — validates this library
├── .opencode/              # Reference agent definitions and instructions
├── templates/              # Starter files for new projects
└── .github/                # GitHub config, incl. CI that runs `make check`
```

Run `make check` to validate the library after changing anything here — it
asserts the shipped configs parse, the templates still carry their placeholders,
the reference files do not, and the secret-file guard still denies real secrets.

## 🚀 How to use

### Option A: Run the workflow on an existing project

1. Copy `PROJECT_CONTEXT.md.template` to your project root as `PROJECT_CONTEXT.md` and fill it in (recommended — speeds up configuration)
2. Copy `WORKFLOW_PROMPT.md` into your project root
3. Open your project with OpenCode
4. Tell the agent: "Use the workflow prompt to configure this project"
5. The agent will inspect your project and configure everything automatically

### Option B: Use templates for a new project

1. Browse `templates/` for starter files
2. Start with `PROJECT_CONTEXT.md.template` — fill in your project's identity, stack, and commands
3. Copy the other files you need into your project
4. The agent will use `PROJECT_CONTEXT.md` to populate `AGENTS.md` and other config automatically
5. Customize as needed

### Option C: Prepare an empty repository

For a repository that exists but has no implementation yet, the workflow's job is
**setup, not implementation**. Tell the agent to prepare the repository:

1. fill `PROJECT_CONTEXT.md` from your brief
2. configure `AGENTS.md`, `opencode.json`, and `.opencode/` (agents, instructions, skills)
3. add the `Makefile`, a CI workflow, Dependabot, `CODEOWNERS`, and issue/PR templates
4. create the `dev` branch, a milestone, the setup issue, and the setup PR → merge to `dev`
5. **stop** — no application code. The implementation issues follow, in the build
   order recorded in `PROJECT_CONTEXT.md`, each with its own issue and branch.

The agent **adapts** the reusable files rather than copying them: placeholders get
real values, inapplicable sections are deleted, and the library's own changelog and
provenance are stripped. A file that still carries another project's commands or
history is a defect.

## 🧰 Prerequisites

- [GitHub CLI](https://cli.github.com/) authenticated (`gh auth login`) — or use the Docker Compose template if your project runs its dev environment in a container
- Git configured
- An AI agent on the host for working on this repository — opencode, Claude Code or Codex. `make dev` starts opencode in auto mode, `make dev AGENT=claude` or `AGENT=codex` the others; `make agents-upgrade` updates whichever are installed.
- Projects built from the templates need none of them on the host: the dev sandbox installs all three in its image, and each keeps its login in a Docker volume (`make claude-auto`, `make codex-auto`, `make opencode-auto`).

## 🤝 Contributing

Issues, ideas, and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report issues, propose changes, and send patches. The review bar is the same for human and agent-written code — say what was verified and what was not.

## 🧭 6-phase methodology

The workflow follows a structured approach:

| Phase | Purpose |
|-------|---------|
| **1. Inspect** | Understand the project's current state |
| **2. Configure** | Set up or update project-specific configuration |
| **3. Identify** | Find workflow improvements and gaps |
| **4. Improve** | Update the workflow in place with justified changes |
| **5. Record** | Log improvements in the changelog |
| **6. Validate** | Verify correctness and no secrets leaked |

## 📚 Documentation

| I want to… | Read |
|---|---|
| understand the full workflow and agent rules | [AGENTS.md](AGENTS.md) |
| run the workflow methodology | [WORKFLOW_PROMPT.md](WORKFLOW_PROMPT.md) |
| report an issue or contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## 📦 Templates available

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
| `.opencode/skills/*.template` | Skills (github-workflow command cookbook) |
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

## 🔖 Placeholders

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
| `<host-port>`, `<container-port>` | `docker-compose.yml.template` | Ports to publish from the dev container; the host side is overridable via `HOST_PORT` so two sandboxes can run at once |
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

## 📄 License

Proprietary. All rights reserved.
