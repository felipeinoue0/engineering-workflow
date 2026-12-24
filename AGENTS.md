# engineering-workflow — AI Agent Instructions

## Project Objective

Reusable AI-agent development workflow template library — for opencode, Claude Code, Codex, or any agent that reads `AGENTS.md`. Provides a 6-phase methodology, starter templates, and reference agent definitions that can be copied into any project.

### Problem

Every new project needs the same workflow setup — branching strategy, CI pipelines, agent configs, coding conventions. Doing this manually is slow, inconsistent, and error-prone. Teams waste hours configuring the same patterns from scratch.

### Goal

Provide starter templates and a structured methodology that any project can adopt in minutes. Users copy templates, fill in project-specific values, and get a fully configured AI-agent workflow.

### Main Technology

- Templates: Markdown (`.md`) and JSON (`.json`)
- CI: GitHub Actions (`.github/workflows/`)
- Agents: opencode agent definitions (`.opencode/agents/`); Claude Code entry point (`CLAUDE.md`, `.claude/settings.json`); Codex reads `AGENTS.md`
- Instructions: shared instruction files every agent follows (`.opencode/instructions/`)
- Development: Docker Compose (optional template for consumer projects; not used by this repo)

### Core Architecture

```text
PROJECT_CONTEXT.md (user fills in)
  ↓
WORKFLOW_PROMPT.md (6-phase methodology)
  ↓
AGENTS.md (populated from PROJECT_CONTEXT.md)
  ↓
opencode.json (agent definitions + permissions)
  ↓
.opencode/ (agent prompts + instructions)
  ↓
templates/ (copyable starter files)
```

## Project Structure

This is a **template library repository** — no application code, no backend, no frontend.

```
engineering-workflow/
├── AGENTS.md                 # THIS FILE — working example for this repo
├── opencode.json             # Working opencode config with model assignments
├── CLAUDE.md                 # Claude Code entry point — imports AGENTS.md and the instructions
├── .claude/settings.json     # Claude Code secret-file deny list (mirrors opencode.json)
├── WORKFLOW_PROMPT.md        # Core 6-phase methodology
├── README.md                 # Usage documentation (global English)
├── README.pt-BR.md           # The same, in Brazilian Portuguese
├── CONTRIBUTING.md           # Issue / PR / "help without writing code" rules
├── ROADMAP.md                # Milestone tracking
├── Makefile                  # `make check` / `dev` / `clean`
├── scripts/
│   ├── validate.py           # Template-library validation (stdlib only)
│   └── release-notes.sh      # PR-based release notes (squash merges hide commits)
├── docs/
│   └── wiki/                 # Wiki source — synced by hand to the GitHub wiki
├── .opencode/                # Reference agent definitions and instructions
│   ├── agents/
│   │   ├── build.md          # Build agent definition
│   │   ├── plan.md           # Plan agent definition
│   │   └── reviewer.md       # Reviewer agent definition
│   ├── instructions/
│   │   ├── workflow.md        # Standard iteration workflow
│   │   ├── testing.md         # Testing requirements (incl. visual checks)
│   │   └── memory.md          # 4-tier session memory rules
│   └── skills/
│       └── github-workflow/
│           └── SKILL.md       # Git/issue/PR command cookbook
├── templates/                # Generic copyable templates (with placeholders)
│   ├── AGENTS.md.template
│   ├── PROJECT_CONTEXT.md.template
│   ├── opencode.json.template
│   ├── CLAUDE.md.template + .claude/settings.json.template
│   ├── Makefile.template
│   ├── README.md.template + README.pt-BR.md.template  # reader-first README, global English + Brazilian Portuguese
│   ├── WORKFLOW_PROMPT.dev.md.template   # development-mode workflow prompt (8 phases)
│   ├── .opencode/
│   │   ├── agents/           # build, plan, reviewer, backend, frontend, visual, tester
│   │   ├── instructions/     # workflow, testing, memory
│   │   └── skills/           # github-workflow
│   ├── .github/              # workflows (7 CI variants: generic, node, go, python, flutter, rust, mixed; + release.go; + branch-gate), CODEOWNERS, ISSUE_TEMPLATE, PR template
│   ├── archetypes/           # starter folder templates (ai, api-backend, cli, game-multiplayer-text, game-single-player, mobile, web-frontend-only, web-full)
│   ├── components/           # per-component Makefile templates (node, go, python, flutter, rust, generic) — the go one carries the multiplatform release pipeline
│   ├── Dockerfile.template
│   ├── docker-compose.yml.template      # demo path: works with `docker compose up` on any OS
│   ├── docker-compose.agent.yml.template # optional overlay: host-only agent mounts
│   ├── mise.toml.template    # toolchain pins (host + dev image)
│   ├── .dockerignore.template
│   ├── .gitattributes.template # pins LF so bind-mounted scripts parse in the Linux container
│   ├── scripts/              # resolve-gh-token.sh, dev-sandbox helpers (dev-entrypoint, open-in-sandbox, ensure-sandbox-running, setup-host-tools, dev-sandbox-rc), dev-up.py + dev-up.ps1 (native Windows), PATH installers (add_to_path.sh, add_to_path.ps1), release-notes.sh, masked-env (the empty file the sandbox mounts over `.env`)
│   ├── docs/wiki/            # wiki sources (Home, _Sidebar, Verifying-claims)
│   ├── CONTRIBUTING.md.template
│   ├── SECURITY.md.template  # private vulnerability reporting for the project
│   ├── .gitignore.template
│   ├── dependabot.yml.template
│   ├── LICENSE.template      # proprietary (all rights reserved) — the project's own license
│   ├── LICENSE-MIT.template  # MIT text, swapped in when the project open-sources
│   ├── LICENSE-APACHE.template # Apache-2.0 text, for Apache-licensed dependencies
│   └── NOTICE.template       # attribution for those dependencies
└── .github/                  # GitHub config for THIS repo
    ├── CODEOWNERS
    ├── ISSUE_TEMPLATE/
    ├── pull_request_template.md
    └── workflows/
        ├── validate.yml       # Runs `make check` on dev -> main PRs
        └── branch-gate.yml    # Fails a PR whose branch does not follow the model
```

## Development Commands

This repo has no application code to build or test. The "product" is the templates and workflow documentation, so the only thing to validate is that the shipped files hold their shape.

### Run All Checks

```bash
make check
```

Runs `scripts/validate.py`, which asserts:

| Check | Asserts |
|---|---|
| JSON configs parse strictly | `opencode.json` and the template load under strict `json.load` — no comments, no trailing commas |
| Reference files have no project placeholders | Root `AGENTS.md`, `opencode.json`, and `.opencode/agents/*.md` contain no project-specific `<placeholder>` a copying agent would try to resolve |
| Templates keep their placeholders | Each parameterized template still carries its markers — catches a project path getting hardcoded into a copyable file |
| Instruction templates match their reference | Every section in `.opencode/instructions/*.md` exists in its template counterpart — catches a rule being documented here but shipped nowhere |
| Instruction templates keep their content | Each shared section ships at least 90% of the reference's substantive lines — catches a heading present in both files but gutted to a stub in the template |
| Instruction templates share their placeholders | Reference and template name every placeholder identically — catches one file using `<milestone>` where the other uses `<milestone-name>`, so a copied project is never handed a name the reference never mentions |
| Instruction config pointers resolve | A constant the instructions tell an agent to read from `AGENTS.md` — like `ASSIGNEE` — is defined in both the root and the template copy, so the instruction resolves in a copied project too |
| Agent prompts agree with the testing instruction on services | Where a shipped prompt tells the agent to mock a service, it names which side of the line it means — a third-party production API is never called from a test, a local service the project starts itself is how an integration suite gets its dependencies — because "do NOT call real external services" forbids both and leaves the agent two readings |
| Every agent has exactly one prompt source | Each agent in the config has a matching markdown file, and no `prompt` key in the JSON to drift against it |
| Secret-file guard denies real secrets | Permission tables are resolved as OpenCode resolves them (last match wins, agent over global) against a corpus of leak commands, for every agent in both configs |
| Shipped CI paths match its working directories | A `paths:` filter naming a directory no job builds is a *valid* workflow that never triggers — CI that never runs looks fine, so there is no failure to notice |
| Shipped CI installs from lockfiles | `npm ci`, `uv sync --locked`, and `cargo … --locked`, never the unlocked forms and never a fallback to them (`uv sync --locked \|\| uv sync`) — the unlocked form rewrites the lockfile on a runner and passes against a dependency set nobody reviewed, and the component fragments are held to the same rule |
| Shipped CI optional blocks are valid | The commented-out `services:` and e2e job still parse when uncommented, and keep their health checks — nobody executes commented lines, so they rot unnoticed |
| `.opencode/.gitignore` is not self-ignored | A guard that ignores itself is dropped on clone, silently un-shipping the rule |
| Dependabot targets `dev`, not the default branch | Its default is the repo's *default* branch, which would put release PRs on `main` and bypass the integration branch |
| no devcontainer artifacts ship | The devcontainer solution is gone from every shipped file — docs that still name it advertise a setup a copying project cannot reproduce |
| compose template forwards both GitHub tokens | `docker-compose.yml.template` interpolates `GH_TOKEN` *and* `GITHUB_TOKEN` at runtime — forwarding only one silently breaks the projects that set the other, and the failure surfaces as an unauthenticated `gh` inside the container, not as a config error |
| compose optional blocks are valid | The commented-out Postgres and Redis services still parse when uncommented, and keep their health checks — nobody executes commented lines, so they rot unnoticed |
| Dockerfile build ARGs are in scope where they are used | An ARG declared before the first `FROM` expands empty in every instruction after it — a download URL built from an unset version 404s at build time in a way no linter catches. Each pre-FROM ARG must be re-declared after FROM |
| compose build args reach the Dockerfile | Compose passes `HOST_UID`/`HOST_GID` as build args so the image can bake a passwd entry and home matching the host user — an arg the Dockerfile never declares is silently dropped, and the shell greets the user with "I have no name!" on first interactive use. Every key in the compose `args:` block must have an `ARG` in the Dockerfile |
| compose template host port is overridable | The dev service publishes `"${HOST_PORT:-<host-port>}:<container-port>"`, not a literal — a hardcoded host port collides when two dev sandboxes run, and the second container can be left with no network attachment at all, which kills DNS inside it (the in-container agent then cannot reach the model API) |
| no literal GitHub token value ships | No template contains a 30+ character token assigned to `GH_TOKEN`/`GITHUB_TOKEN` — a pasted real token would authenticate from the image into every project that copies the template, and the check is the only thing standing between that typo and a published secret |
| release workflow publishes tagged builds with checksums | `templates/.github/workflows/release.go.yml.template` builds all six platform combinations, writes `checksums.txt`, creates the GitHub Release, and fails on an empty upload — a workflow that builds archives and never publishes them, or publishes them unverifiable, is a green run over a release page with nothing on it |
| go component ships a multiplatform release target | `templates/components/makefile.component-go` carries `release`, `release-bin`, and `checksums`, and its `PLATFORMS` list matches the release workflow's matrix — the workflow calls `make release-bin`, so a fragment without it fails on the first tag of every project that copied the template |
| go component packages one top-level folder per archive | `release-bin` stages the platform folder, compresses **that folder** (no `zip -j`, no `tar` of the stage directory's contents), and fails the build when the archive does not carry exactly one top-level entry named like the archive — a flat archive scatters the binary, the installer and the licenses into the download directory, where `add_to_path` then adds the wrong folder to `PATH` and the README's `cd` step fails |
| Windows resources ship for every Go binary | `templates/go/internal/tools/winres` ships (standard library only, no module-path import, with tests and a README), `templates/assets/logo.png` is the single icon source, and `release-bin` writes the `.syso` from it for the host, builds with it, verifies the finished exe with `-verify-console -require-resources`, and removes the object — Go has no icon/manifest/version flag, so a release built without this is an iconless console program with an empty Properties page and nothing fails |
| GUI binary ships with its platform packaging | `templates/go/cmd/app-gui` is a separate `//go:build fyne` entrypoint that embeds the one icon and answers `--version`/`--help` before a window opens, `templates/go/internal/tools/icns` writes the macOS container without `iconutil`, and `release-gui-bin` links the window with CGO and `-H windowsgui` (or packages a prebuilt one via `GUI_BINARY`), verifies it, and puts both binaries plus `.desktop`/`.icns`/`.app` in one archive — the window cannot be the CLI binary on Windows, and a project that has to rediscover this ships a console program that opens a terminal next to its window |
| GUI release workflow builds each platform on a runner that can | `templates/.github/workflows/release.go-gui.yml.template` builds the four window platforms on runners whose OS matches (CGO is linked on the target, never cross-compiled), cross-builds the two arm64 windows with `fyne-cross` and hands them over through `GUI_BINARY`, and makes `publish` need every build job plus a `windows-latest` smoke job that runs `--version` on the CLI and `--help` on the window — copying the CLI workflow's `ubuntu-latest` matrix would publish six console archives and a green run |
| release archives are verified before publishing | `winres -verify-archives` reads every finished `.tar.gz`/`.zip` and fails on an empty directory, a flat or misnamed layout, a missing binary or file, an unsafe or arch-suffixed member, a wrong-machine or wrong-subsystem exe, and (with `-commit`) a binary from another revision or a modified tree; `release-bin`/`release-gui-bin` run `verify-release` last, and both workflows pass the tagged commit as `PROVENANCE_COMMIT` — the build only checks the stage, so without this the artifact itself is unverified |
| README points readers to Releases | `templates/README.md.template` links the GitHub-repository-URL placeholder followed by `/releases` inside the `## Repository` section — a README that documents the code but not the download leaves the reader hunting for a binary that is already published |
| documented models are assigned | Every model id named in `AGENTS.md` prose is assigned to an agent in the paired `opencode.json` — prose documents an id that no config assigns, and it fails at spawn rather than at config load, so it surfaces as an agent that will not start |
| reference and template agree on models | Root and template configs assign the same model to every agent they both define — the template is what consumers copy, and it is the one mirrored fact with nothing comparing it |
| plan-first rule reaches every writing agent | `## Plan first` is present in the `build`, `visual`, and `tester` prompts, in both tiers — `plan.md` forbidding `build` enforces the split in one direction only. Presence is checkable, behaviour is not, so this guards the prompt text and nothing more |
| release merges never delete or bypass the integration branch | A `dev` → `main` merge must not pass `--delete-branch` (its head is `dev` itself), must use a **merge commit** (`--merge`) so `dev` stays an ancestor and no back-merge is needed, and must never instruct a `git push origin dev` — the squash-plus-back-merge pair was a direct push that bypassed branch protection, and the guidance ships in the template too |
| CI verification claims document that skipped is not passed | `AGENTS.md`, its template, and every workflow template state that a gated-out or never-triggered run is not a pass — a run that executed nothing still reads as green |
| every skill ships in both tiers | Every skill under `.agents/skills/` has a `.template` counterpart, and vice versa — catches a skill advertised in `AGENTS.md` but never shipped to a copied project |
| skills reach every agent | Every file under `.agents/skills/` (Codex) has a byte-identical copy under `.claude/skills/` (Claude Code and opencode), and the reverse, in both tiers, with no symlinks and nothing left in `.opencode/skills/` — a skill in only one folder is a skill one agent never loads, and two copies that differ give two agents different instructions under one name |
| wiki-push mirrors the source | Run for real against local bare repositories, for both Makefiles: `make wiki-push` publishes `docs/wiki/*.md` except `README.md`, removes a page that exists only in the wiki, makes no commit when nothing changed, and fails on a missing wiki with the save-the-first-page instruction — the wiki was synced by hand, and a hand step is the step that gets skipped |
| memory directory is gitignored in both tiers | `.opencode/memory/` is listed in `.gitignore` and `templates/.gitignore.template` — an unignored memory dir commits per-machine session notes |
| every agent has a scripted upgrade path | `Makefile` carries `agents-version` and `agents-upgrade` (host agents), `templates/Makefile.template` carries `agents-version` (each with a `##` help comment), and `templates/Dockerfile.template` pins `OPENCODE_VERSION`, `CLAUDE_CODE_VERSION` and `CODEX_VERSION` to real versions that an installer uses — an unpinned agent is whatever the layer cache held, so two developers on one project silently run different agents |
| make help lists the target names in a project that includes a file | Both Makefiles grep only the **first** makefile in `$(MAKEFILE_LIST)` — the variable holds every makefile make has read, and grep prefixes each match with the file it came from, so a project whose Makefile includes another file (`-include .env .env.local`) prints the file name where the target name should be, for every target. The check runs the shipped `help` recipe in a scratch makefile that includes a file and asserts the names come through |
| the dev-up launcher starts the services the project names | `templates/scripts/dev-up.py.template` names the services an `up` starts in **one** list, and every `compose up` call reads it — the calls live in four different functions, so a project whose compose file also carries its application stack (the database, the migration job) would otherwise have to edit four call sites, and a missed one brings up half the stack. The check drives the launcher against a fake `docker` and reads the services it asks for |
| the build context carries no local credentials | `templates/.dockerignore.template` excludes the local configuration (`.env`, `.env.*`, `.envrc`) and the per-checkout sandbox state, matching what `templates/.gitignore.template` excludes — the whole workspace is handed to the Docker daemon as the build context, and one `COPY . .` puts a credential in an image layer, where deleting the file later does not remove it. The check *applies* the shipped patterns (a typo that excludes nothing cannot pass) and asserts the source is not swallowed |
| screenshot harness ships, wired, and fail-loud | `templates/scripts/screenshots.mjs.template` exists with a `SCREENSHOTS_DIR` override and its fail-loud guard, `templates/docs/screenshots/README.md.template` documents regeneration, and `templates/Makefile.template` carries a `screenshots` target — two of four projects lost their capture recipe to gitignored memory and `/tmp`, and a gutted harness that writes blank PNGs fails invisibly |
| README template is reader-first with a valid TOC | `templates/README.md.template` carries the required sections in reader-first order (About and How to use before How to develop), a Table of contents whose links all resolve to headings, and the GitHub-repository-URL placeholder — the four finished projects drifted on exactly these (wrong section order, dead anchors, no repository link) |
| documented archetypes match shipped files | The `archetypes (...)` list in `README.md` and `AGENTS.md`, and the archetype entries in `GENERIC_TEMPLATES`, name exactly the files under `templates/archetypes/` — the docs had drifted to three names, one of which never existed, while eight files shipped, and nothing compared the list to the directory |
| shipped workflows trigger by class: CI on release PRs, release on tags only | `ci*.yml*` templates trigger on `pull_request:` targeting `main` plus `workflow_dispatch:`, and never on `push:` — a push trigger runs CI on every feature branch of every project that copies the template, contradicting the release-only model, and the run is real so nothing reads as broken. `release*.yml*` templates are the one exception: they trigger on `push:` scoped to `tags: ['v*']` and must never carry a `branches:` filter, because that is what publishes the binaries |
| third-party actions are pinned to a commit SHA | Every `uses:` in `.github/workflows/` and the workflow templates that is not GitHub's own `actions/*` or a local `./` action names a 40-character commit SHA with a `# vX.Y.Z` comment — a tag is mutable, so whoever controls a third-party action can move it to new code that runs with the repository's token; pinning also fixed `astral-sh/setup-uv@v10`, a tag that never existed, which broke the Python CI of every project that copied it |
| shipped workflows declare a permissions block | Every shipped workflow carries a top-level `permissions:` — without one it inherits the repository's default token, broader than any job here needs, and GitHub does not require the declaration so nothing fails when it is dropped |
| workflow jobs declare a name | Every job in shipped workflows has an explicit `name:` — GitHub status checks match job names (not job ids), so a required check like `CI (Go)` blocks forever if the job is only named `go` |
| CONTRIBUTING ships in both tiers | `CONTRIBUTING.md` and `templates/CONTRIBUTING.md.template` exist and the template README links to it — the "send code" and "help without writing code" rules are shipped to every project |
| env files are gitignored in both tiers | `.gitignore` and `templates/.gitignore.template` ignore `.env`, `.env.*`, and `.envrc`, and re-include `!.env.example` — a committed secrets file stays in history after deletion, and a missing re-include silently stops tracking the placeholder a project copies |
| instruction pairs are derived and complete | `INSTRUCTION_PAIRS` is discovered from disk (every `.opencode/instructions/*.md` and `.agents/skills/*/SKILL.md`), so a new file is covered by the parity checks the moment it exists, and an orphaned template with no reference is reported — a hand-maintained map silently skips new files |
| no build artifacts are tracked | `git ls-files` carries no build-artifact path (`__pycache__`, `node_modules`, `.pytest_cache`, `.venv`, `dist`, `.egg-info`, …) or bytecode suffix (`.pyc`, `.pyo`) — this repo tracked `scripts/__pycache__` once (#34), and `git add -f` defeats the ignore rule, so the tracked list is the only thing that settles it. Reports `skip` if `git` is unavailable |
| base compose runs on any OS | `docker-compose.yml.template` defaults `HOST_UID`/`HOST_GID` inline, invokes the entrypoint through `/bin/bash`, and carries no host-only mount — a missing bind-mount source is fatal on Windows, and an exec-bit invocation fails there because a bind mount does not preserve it, so one absent `~/.config/gh` or one direct `./script` would break the single command this file exists to support |
| agent overlay carries every host-only mount and no agent | `docker-compose.agent.yml.template` mounts `.config/gh` and `.gitconfig`, and mounts no agent binary, config or login from the host — a host binary only executes in the Linux container when the host is Linux (the agent was unavailable on macOS and Windows), and a host login mounted in is shared with every project |
| mount points belong to the runtime user | The shipped Dockerfile creates every mount destination the shipped compose files use — the named volumes' own paths, and the parent of every bind mount inside the runtime user's home — and chowns them to `$HOST_UID:$HOST_GID`. Docker creates a destination the image does not contain **as root**, and the container runs as `$HOST_UID`, so the agent dies with `EACCES: permission denied, mkdir '/home/devuser/.cache/opencode'` and the build fails with `mkdir /go/pkg/mod/cache: permission denied` — both inside a container that still reports `Up`. The three sandboxes that adopted this library shipped with the sandbox never run; this is the check that says so |
| cross-platform launcher ships for native Windows | `dev-up.py.template` exists, merges the agent overlay, and passes the host identity; `dev-up.ps1.template` references it. Native Windows has no POSIX shell, so the Makefile cannot serve it |
| line endings are pinned and self-detected | Both `.gitattributes` files force LF, and the entrypoint's CRLF guard precedes the `set -euo pipefail` it protects, is tagged line by line, and is preceded by nothing but comments — `.gitattributes` only applies when git *writes* a file, so a stale tree keeps CRLF while `git status` stays clean, and bash cannot parse a command line ending in `\r` |
| sandbox rc writes the title only to a terminal | `templates/scripts/dev-sandbox-rc.sh.template` guards both `__sandbox_set_title` definitions (zsh and bash) with `[ -t 1 ]` — the rc is sourced by *login* shells too, so `bash -lc`/`zsh -lc` run the non-interactive branch, and an unguarded write puts the OSC title escape at the start of whatever that command printed |
| agent gate never blocks sandbox startup | `dev-up` depends on no agent target and `preflight` contains no `test -x` — the regression this guards is a startup gate on an opencode binary that could not exist on Windows or macOS, which made `make dev-up` fail there while looking like a missing dependency |
| agent logins persist in volumes | The dev service mounts a named, declared volume at each agent's state directory (`~/.local/share/opencode`, `~/.claude`, `~/.codex`), the image sets `CLAUDE_CONFIG_DIR` into `~/.claude`, and no compose file passes an agent API key — `dev-up` re-creates the container, so a login in its writable layer is lost on every start and the developer pastes the key again each time, with nothing reporting it as a defect |
| every agent has a plain and an auto target | `templates/Makefile.template` defines `<AGENT>_CMD` and a different `<AGENT>_AUTO_CMD` for opencode, claude and codex, with `dev-<agent>`/`dev-<agent>-auto` through one `dev-agent` recipe and `<agent>`/`<agent>-auto` shortcuts; the launcher is driven against a fake `docker` for all six and must exec that agent, auto differing from plain — an agent one entry point lacks is unavailable to half the hosts |
| Claude Code reads the shared rules | `CLAUDE.md` and its template import `@AGENTS.md` and every instruction file, and `.claude/settings.json` in both tiers denies Read/Edit of `.env`, `.env.*`, `.envrc` and the environment-dumping Bash commands — Claude Code reads only `CLAUDE.md`, so an instruction file it does not import reaches every agent but Claude, silently |
| agents upgrade in one command | `templates/Makefile.template` carries `agents-upgrade` (bump the pins, `dev-build`, `--force-recreate`) and `opencode-upgrade`/`claude-upgrade`/`codex-upgrade`, the launcher carries the same commands, and `agents-pin.py` — driven against a scratch Dockerfile — changes exactly the pinned agent's ARG and refuses `--version latest` — an upgrade done by hand is an upgrade nobody does, and a pin that is not a version is the unpinned image the pins exist to prevent |
| a stale dev image is refused | The Dockerfile labels the image with `DEV_IMAGE_INPUTS`, `dev-build` passes it, `dev-up`/`dev-agent`/`dev-shell` (and the launcher's equivalents) run `check-image`, `IMAGE_INPUTS` names the Dockerfile and every file it COPYs, and `make image-inputs-hash` and the launcher print the same hash for the same files — `dev-up` does not rebuild, so without this an edited Dockerfile keeps running the old image and fails later as something else (eznit's `go.mod requires go >= X` inside the log stream) |
| doctor reports every login without printing one | `make doctor` and the launcher's `doctor` exist, `doctor` runs `scripts/agents-status.sh`, which checks the Claude Code and Codex logins by the exit code of their own status commands and never runs `cat`, `auth export` or `auth list` — one command answers "why does this not work", and it must not answer it with a credential |
| Go fragment has race and vuln gates | `templates/components/makefile.component-go` carries a documented `race` (`go test -race`) and `vuln` (govulncheck at a pinned `GOVULNCHECK_VERSION`), each exiting 1 when it cannot run — cthrone and eznit grew them on their own, and a gate that skips for lack of a C compiler or a network reads as green |
| setup never overwrites and preflight refuses a taken port | Run for real in a scratch directory: `make setup` creates `.env` from `.env.example` with mode 600 and a second run keeps a filled-in `.env`; `check-port` (in `preflight`) refuses a port another process holds, naming it and the `HOST_PORT=` override, and passes when `HOST_PORT` is empty — a second copy replaces secrets with placeholders, and a taken port fails half-way through a Compose start with an error that names neither |
| the sandbox hides the secrets file from every agent | `docker-compose.yml.template` mounts the empty `templates/scripts/masked-env` read-only over `/workspace/.env`, and `preflight` (and the launcher's) runs `check-secrets` — driven in a scratch directory, it passes `./.env` and `*.env.example`, refuses `.env.local`, `.envrc` and a nested `.env`, and the launcher's `secret_files()` agrees; the entry points create the `.env` target, and `make setup` fills that empty placeholder — Codex has no file deny list and a deny list only matches strings, so before this `make codex-auto` could read every key in `.env` |
| dev-up does not rebuild and dev-restart exists | `templates/Makefile.template`'s `dev-up` carries no `--build` and touches the entrypoint's start marker, `dev-down` uses `$(COMPOSE_UP)`, `dev-restart` runs `dev-down` then `dev-up` through `$(MAKE)`, and a `%:` catch-all fails an unknown goal — a start that rebuilds is a rebuild command wearing a start's name (eznit #103), and a run that exits 0 without doing anything sends the caller to debug state that never changed (eznit #104). `dev-up.py.template` is held to the same rule because native Windows has no Makefile |
| README template documents per-platform commands | `templates/README.md.template` names WSL2, the `dev-up.py` launcher, the OS-independent `docker compose up` path, and the `git reset --hard` CRLF remedy, with a Troubleshooting TOC entry — without it a Windows or macOS reader follows the POSIX quick start, hits a `make` error, and has no documented alternative |
| sandbox starts cleanly: Codex package, app with every start, Docker checked | `templates/Dockerfile.template` installs Codex from its npm package (a pinned, SHASUMS-checked Node.js when the base has no npm), `preflight` depends on `check-docker`, and `dev-agent`/`dev-shell` start a stopped sandbox through `ensure-up`, which touches the start marker before `up -d`; driven against a fake `docker`, `make check-docker` and the launcher refuse a stopped daemon or a missing Compose by name, and the launcher's `claude` on a stopped sandbox creates the marker — the bare Codex executable signs in and then cannot start its server, an agent started without the marker leaves the app port silent, and a closed Docker Desktop fails with a socket error that names neither (all three found in projects built from these templates) |
| first run is one command, with the same names on every host | `templates/Makefile.template` has `start` (depending on `setup`, `preflight`, `check-image`, `ensure-up`; no log stream, no re-create), `stop`/`logs` aliases, and a `make help` that leads with a "Start here" block; the launcher offers every command that block names plus `setup` and `reset`; driven against a fake `docker`, the launcher's `setup` fills the empty `.env` mask target owner-only and never overwrites a filled one, and its `start` returns with the next commands and the app URL — a first run used to be three commands in the right order across two terminals, `dev-up` ended on a log stream that looked like a hang, and a README command missing from the launcher does not exist on native Windows |
| README ships in global English and Brazilian Portuguese | `README.md`/`README.pt-BR.md` and `templates/README.md.template`/`templates/README.pt-BR.md.template` exist, each file's first visible line links the other language, every in-page `#anchor` resolves to a heading by GitHub's own slug rule (emoji dropped, its variation selector kept), and the library pair has the same number of `##` sections — projects built from the library added a translation on their own, and a translation that silently loses a section or a link misleads every reader who does not read English |
| branch gate enforces the documented branch model | `templates/.github/workflows/branch-gate.yml.template` accepts every branch type `AGENTS.md` documents, requires the issue number in the branch name, and lets `dev` target `main` — the release pull request's head branch *is* `dev`, so a gate demanding a `release/` prefix blocks the library's own release flow, and a port of the reference project's `feature\|fix\|hotfix` regex rejects every `feat/` branch the library documents |
| Apache license template is complete | `templates/LICENSE-APACHE.template` carries all nine sections, the `END OF TERMS AND CONDITIONS` marker, and the appendix with a filled copyright line — a copy truncated after section 9 still opens and reads complete, and what it drops is the appendix, which is where the attribution boilerplate lives |
| license templates ship their attribution | `templates/NOTICE.template` ships beside `templates/LICENSE-APACHE.template` and names the Apache License, Version 2.0 — Apache-2.0 section 4 requires the attribution to travel with the distribution, and the NOTICE is the small file that ends up in the release archive while the long license text does not |
| README points at a shipped license | `templates/README.md.template` links `LICENSE`, `templates/LICENSE.template` exists, and the license section's placeholder follows the documented lowercase-hyphenated shape — the template used to link a file the library never shipped, and a placeholder the copying tooling does not recognise is left in the published README |
| license default is proprietary and MIT ships as an option | `templates/LICENSE.template` carries `All rights reserved` and the copyright placeholders and contains no MIT grant, while `templates/LICENSE-MIT.template` ships the complete MIT text and `templates/AGENTS.md.template` documents the swap — MIT from the first commit grants irrevocable permissions before there is a stable release to license, and tightening afterwards is impossible for the copies already published |
| branch gate guidance ships in both tiers | `AGENTS.md` and its template both name the gate, call it a guard rail and not a lock, and warn against requiring the CI check on `dev` — a gate that ships as a file but is documented in neither tier is a file nobody turns on, and a required check an administrator can override is not protection |
| shipped gates cannot swallow a failure | No shipped workflow step, component fragment, or root `check` recipe hides a failure behind `\|\| true` or `2>/dev/null`; a fragment that reports its checks did not run must `exit 1`; the root `check` must collect a component's failure and return it — the exit status of a `for` loop is its last iteration's, so a backend that failed followed by a frontend that passed reported a green `make check`, and a gate that cannot fail is worse than no gate because it is reported as passing |
| release template uses curated header and PR-based release notes | `templates/.github/workflows/release.go.yml.template` uses `scripts/release-notes.sh` (PR-based grouping by label), writes a curated emoji header with Download/Verify sections, guards against unsubstituted placeholders/stale versions, and states skipped is not passed — because squash merges make `--generate-notes` miss shipped changes and the header must stay fail-loud |
| This table matches the validator | The rows above are checked against `scripts/validate.py`'s own check list — documentation that can silently drift from the code it documents is the defect |

Every check here guards a failure mode that is otherwise silent — a rule that looks shipped but is not, a run that looks green but executed nothing. The last row guards the table itself: it was stale for three commits after #25 added checks, because nothing compared it to anything. Standard library only, so CI needs no install step.

### Ad-hoc Checks

For a quick look without the full run:

```bash
# List the placeholders each template still carries
grep -roE "<[a-z][a-z0-9-]*>" templates/ | sort -u -t: -k3 | head -30

# Confirm both configs are strict JSON
python3 -c "import json; json.load(open('opencode.json'))"
python3 -c "import json; json.load(open('templates/opencode.json.template'))"
```

## Runtime Environment

The AI agent runs at the workspace root, on the host (this repository has no sandbox). Any supported agent works and follows the same rules:

| Agent | Reads | Start (auto mode) |
|---|---|---|
| opencode | `AGENTS.md`, `opencode.json` (loads `.opencode/instructions/*.md`) | `make dev` |
| Claude Code | `CLAUDE.md` (imports `AGENTS.md` and the instructions), `.claude/settings.json` | `make dev AGENT=claude` |
| Codex | `AGENTS.md` — read `.opencode/instructions/*.md` at session start | `make dev AGENT=codex` |

`make agents-version` and `make agents-upgrade` cover all three. On the host, `make dev AGENT=claude` uses `--permission-mode auto`, not the sandbox's `--dangerously-skip-permissions`: with no container around it, nothing else bounds what a skipped prompt can touch. `.opencode/` is where the shared instructions, skills and memory live — it is not a statement about which agent runs. Claude Code's deny list cannot carve `.env.example` out of `.env.*` (a deny always beats an allow there), so under Claude ask before reading it.

### What the agent CAN do

- Edit Markdown, JSON, and YAML files
- Run git and GitHub CLI commands
- Create and manage issues, PRs, and milestones
- Validate template syntax

### What the agent CANNOT do

- Run `docker` or `docker compose` commands (not available in this environment)
- Access the Docker socket
- Modify the host filesystem beyond the workspace

## Key Conventions

- **Assignee**: `felipeinoue0` — `workflow.md` tells agents to read `ASSIGNEE` from here before assigning issues and PRs
- **Two-tier branch model**: `main` (release only) ← `dev` (integration) ← feature branches
- **Issue-first workflow**: No code without an issue — open/organize, create branch, build, test, PR
- **Conventional commits**: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`, `ci:`
- **Template/reference separation**: Root files are working examples for THIS repo; `templates/` contains generic copyable versions with placeholders
- **Model assignments**: `opencode.json` is the source of truth — it assigns `opencode/big-pickle` to `build` and `opencode/mimo-v2.6-flash-free` to `plan`. This line restates that on purpose: `make check` fails if the two ever disagree, so the copy cannot rot. Any agent may point at any model the install offers, and nothing in the prompts depends on which — swap the ids in the config and the workflow is unchanged. Verify a new id with `opencode models` before assigning it: a catalog entry on models.dev does not guarantee the installed build offers it, and an unresolvable id fails at spawn rather than at config load.
- **Bash default**: the top-level `permission` block sets `bash` to `*: "ask"`, so any command without an explicit rule prompts instead of running. OpenCode's own default is `allow`. Agents that need unattended commands list them — see the allow lists under each agent in `opencode.json`.
- **GitHub credentials**: `GH_TOKEN` or `GITHUB_TOKEN` — either name works. Neither is defined here: values belong in the host environment and reach a container only through the runtime interpolation in `templates/docker-compose.yml.template`. `workflow.md` names these variables, so a copied project knows which ones to set.

## Environment and Secret-File Rules

- Never access `.env`, `.env.*`, `.envrc`, or any other environment/secret file without explicit permission.
- Never open, read, print, summarize, quote, or send the contents of `.env`, `.env.*`, or any other environment/secret file. `.env.example` is the one exception: it holds placeholders and is safe to read.
- Read `.env.example` with the **Read tool**, not with `cat`. Bash denies cover every `.env*` path on purpose — see the note below on why the example file is not carved out of them.
- Never run commands that reveal environment values — `printenv`, `env`, and `docker compose exec SERVICE env` (or `docker compose run SERVICE env`). `docker compose config` looks like harmless inspection but renders the *interpolated* values, keys included, so it is on the deny list for the same reason.
- Never display, repeat, log, store, or include secret values in responses, code changes, or commits.
- To confirm a variable is set, check for presence, never print it: run `test -n "$VAR" && echo set` in the shell that would consume it, substituting the variable's real name.

### Enforcement and its limits

`opencode.json` enforces the rules above at the tool level. The top-level `permission` block denies `read` and `edit` of `*.env`, `*.env.*`, and `*.envrc` while allowing `*.env.example`, and denies `bash` commands that match those paths or dump the environment (`printenv`, `env`, `docker compose config`, `docker inspect`, `docker compose exec … env`). Every agent inherits it, and each agent repeats the deny list locally so a copied project stays guarded when one file is edited in isolation.

Treat it as a backstop, not as the permission. The rules match **command strings and file paths**, not intent, so they have known gaps you must not rely on your way past:

- An allowed interpreter can still reach a file. `uv run python -c "print(open('.env').read())"` matches no deny pattern, because the pattern is matched against the command string, not what the command does.
- A repo-wide `grep -rn SECRET .` ignores `.gitignore`, so it will read a `.env` that is correctly excluded from version control. Prefer the Grep tool, which is gitignore-aware.
- The Grep *tool* has its own `permission.grep` namespace, and its patterns match the search **regex**, not the file path — so `*.env` denies cannot cover it. What protects the Grep tool is `.gitignore` excluding `.env` and `.envrc`. If your project ever stops ignoring them, the guard is gone for that tool.
- Rules are evaluated with the **last matching pattern winning**, and agent-level rules take precedence over global ones. A broad allow placed after a narrow deny silently reinstates the leak — which is why every agent that allows `grep *` also denies `grep *.env`, `grep *.env.*`, and `grep *.envrc` explicitly, positioned *after* the allow.

One consequence of last-match-wins is worth understanding before you edit these lists: a `bash` pattern matches the **whole command string**, and one command can name several files. So there is no way to allow `.env.example` while denying `.env` in the same namespace — `cat .env .env.example` matches an example allow and would print the secret. That is why the example file is carved out of `read` and `edit`, which match **one path per call**, but not out of `bash`.

If the user explicitly permits reading environment configuration:

1. Read only non-secret variables.
2. Do not read or reveal variables whose names contain: `KEY`, `TOKEN`, `SECRET`, `PASSWORD`, `PASS`, `CREDENTIAL`, `AUTH`, `PRIVATE`, `CERT`, `COOKIE`, `WEBHOOK`, `DATABASE_URL`, `CONNECTION_STRING`.
3. You may read safe configuration variables such as: `NODE_ENV`, `ENVIRONMENT`, `PORT`, `HOST`, `API_URL`, `DEBUG`.
4. Do not reveal the values of ambiguous variables. Ask for permission before reading them.
5. If a file holds both safe and secret variables, read only the explicitly approved safe variables.
6. Never include secret values in the final answer. Refer to them only by variable name.
7. Prefer checking whether a variable exists rather than printing its value.

## Development Workflow

### Git Workflow

- Branch from `dev` (not `main`)
- Never push directly to `dev` or `main`
- Branch naming: `<type>/<issue-number>-<slug>` (e.g., `feat/11-configure-models-and-workflow`)
- Branch types: `feat/`, `fix/`, `refactor/`, `docs/`, `test/`, `chore/`, `ci/`
- Use conventional commits: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`, `ci:`
- Do NOT merge pull requests unless explicitly instructed
- Do NOT automatically create release PRs or merge to main — user must explicitly request
- Always return to `dev` branch after completing any merge
- Every change is tracked on GitHub: **issue → branch → PR → merge**

### Branch Strategy

```text
main          ← release merges
  └── dev     ← integration branch (all feature branches merge here)
        ├── feat/11-configure-models-and-workflow
        ├── fix/12-template-placeholder
        └── docs/13-update-readme
```

- Feature branches: `feat/<issue>-<slug>` → merge to `dev`
- Release: `dev` → `main` (PR)
- Hotfixes: `fix/<issue>-<slug>` → merge to `dev`, cherry-pick to `main` if urgent

### Branch gate

`.github/workflows/branch-gate.yml` fails a pull request whose branch does not
follow the model above, so the author finds out before a reviewer does. It is a
**guard rail, not a lock**: an administrator can override a failed required
check, and a check nobody blocks on is noise. Branch protection (below) is the
control; the gate is the feedback.

### Repository settings (configure by hand)

These live in the repository settings, not in a file, so nothing in this repo
can set them for you. Verify them once after a transfer.

**Branch protection** (Settings → Branches → Rules):

- `dev`: require a pull request, and require the **Branch gate** check. Do
  *not* require the CI check here — CI runs on release pull requests only, so
  a required check that never runs leaves every pull request waiting forever.
- `main`: require a pull request, and require both **Validate** and **Branch
  gate**. Do not allow deletions: `dev` is the head of the release pull
  request, so deleting it with `--delete-branch` breaks every future pull
  request's base.

**Other settings worth turning on:**

- Secret scanning and push protection (Settings → Code security). A pushed
  token stays in the history even after it is deleted.
- Tag protection for `v*`, so a published release tag cannot be moved.
- Dependabot targeting `dev` — see `templates/dependabot.yml.template`. This
  repo does not run Dependabot against itself; a project that does needs the
  config in its own `.github/dependabot.yml`.

### Milestones

- Every issue MUST be assigned to a milestone before work begins
- Milestones represent releases or sprint iterations
- Use `gh issue edit <number> --milestone "<milestone-name>"`
- Track milestone progress on the GitHub Milestones page

### Project board

- Use GitHub Projects (classic or Projects v2) to visualize work across the board (Backlog → Todo → In Progress → Review → Done).
- **Issues are the source of truth; the board is a view of them.**
- Link issues and PRs to the project board; keep cards moving with the workflow steps above.
- Use board fields/statuses to reflect `issue → branch → PR → merge` state rather than duplicating it in comments.
- For automation, prefer built-in workflows or `gh project` commands — document any project-specific board in `PROJECT_CONTEXT.md`.

### Agents

Agent definitions live in `opencode.json` and `.opencode/agents/`:

- **build** (primary): Full development work with all tools enabled.
- **plan** (primary): Analysis and planning without making changes.
- **reviewer** (subagent): Reviews code for bugs, security, and regressions.

Each agent's instructions live in exactly one place: the body of
`.opencode/agents/<name>.md`. Model assignments, permissions, and mode live in
`opencode.json`. Do not duplicate the prompt into `opencode.json` — two prompt
sources for one agent drift apart, and nothing states which one wins.

This repo is a template library with no application code, so it configures only
these three. `backend`, `frontend`, `visual`, and `tester` ship as templates under
`templates/` for consuming projects that do have a backend and frontend.

### Skills

- Load relevant skills when working on specific domains (e.g., template design, GitHub workflow, OpenCode configuration)
- `github-workflow` ships in both tiers — `.agents/skills/github-workflow/SKILL.md` is this repo's copy (mirrored byte for byte in `.claude/skills/`, because Codex reads `.agents/skills/` while Claude Code and opencode read `.claude/skills/`), `templates/.agents/skills/github-workflow/SKILL.md.template` is the copyable one. It is the command cookbook; `workflow.md` remains the policy authority.

### Session Memory (4-tier)

- At the START of every new chat: read `.opencode/memory/global.md` then
  `.opencode/memory/current.md` and resume from "Next action" — this is how
  long-running work survives between sessions. If the state references an
  issue/branch/PR, continue that work unless the user says otherwise.
- At meaningful milestones (issue created, branch renamed, code done, tests
  run, PR opened, merged) update `global.md`; update `current.md` after each
  step and at session end rotate the oldest archive out so only 3 remain.
- Durable, reusable lessons (a footgun, the command that works, a decision's
  rationale) go to `lessons.md`; offload them there when `global.md` approaches
  its cap rather than letting tracked work and lessons share one file.
- Keep sizes bounded: `global.md` ≤ ~200 lines, `lessons.md` ≤ ~100 lines,
  `current.md` ≤ ~100 lines, archive files ≤ ~50 lines each; never store
  secrets/tokens/credentials.
- The whole `.opencode/memory/` directory is gitignored and must never be
  committed. Full rules: `.opencode/instructions/memory.md`.

### Rules for Agents

All workflow rules that agents must follow are documented in this file. This repo demonstrates the pattern that other projects should adopt:

- branch strategy and naming conventions;
- CI strategy — `.github/workflows/validate.yml` runs on release PRs (`dev` → `main`) and manual dispatch, not on feature-branch PRs, which are gated by local `make check`;
- milestone and issue conventions;
- development commands — `make check`, `make dev`, `make clean` (see Development Commands);
- template/reference file separation;
- environment and secret-file rules;
- any project-specific constraints or permissions.

### CI triggers (read this before claiming a change is verified)

CI here runs on release PRs (`dev` → `main`) and manual dispatch — never on a
feature-branch push. Two things can make a run verify nothing:

- a `paths:` filter that the change does not touch means the workflow does not
  trigger at all; and
- a job gated behind a label or `if:` condition comes back `skipped`, not
  `passed`.

**Skipped is not passed.** A triggered run whose jobs were all gated out, or a
run that never happened, is not coverage. Do not describe a change as "CI
passed" unless a run actually executed the job that covers it; if it did not,
say the change is unverified and test it locally.

The same rule applies locally: a test runner reporting `[no test files]` — or
`0 tests collected` — for a package is **not** a pass for that package. It was
compiled, not exercised. Say which packages ran nothing rather than describing
the suite as green.
