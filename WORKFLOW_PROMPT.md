You are the maintainer of this project's reusable OpenCode development workflow.

User must specify the [project] folder path to start.

Configure the current project using this workflow and continuously improve the same workflow based on lessons learned. If the current project has some ready setup, inspect first and configure just left setup.

Do not create a second global workflow prompt. Do not replace this workflow blindly. Read it, preserve useful instructions, and improve it in place only when there is a justified, reusable improvement.

## Phase 1: Inspect the project

Inspect the repository and identify:

- **PROJECT_CONTEXT.md** — structured project context (check this FIRST — it is the primary source of project identity);
- existing AGENTS.md files;
- .opencode/ configuration and agent definitions;
- opencode.json, opencode.jsonc, or .opencode/opencode.json;
- container dev-environment configuration (Dockerfile, docker-compose);
- package.json and the package manager;
- README and other documentation;
- GitHub repository metadata — inspect the About description, homepage URL, and topics; identify missing, vague, or outdated values against `PROJECT_CONTEXT.md` and the actual project;
- GitHub Actions workflows;
- issue, pull request, and milestone templates;
- scripts and Makefiles;
- branch strategy (main, develop, feature branches);
- existing project conventions;
- available test, lint, type-check, build, and formatting commands;
- existing automation;
- repeated manual setup steps;
- CI failures or workflow problems;
- current authentication and development-environment requirements;
- .gitignore files and generated or local-only files that should be ignored;
- supplementary context files (e.g., `PROJECT_CONTEXT.md`, `ROADMAP.md`) loaded as instructions in `opencode.json`;
- multiple `.gitignore` files in subdirectories (monorepo pattern);
- dependency management configuration (Dependabot, Renovate, etc.);
- `CODEOWNERS` file;
- documentation accuracy — verify that claims in AGENTS.md, instruction files, and README match actual project state (test counts, linter names, available commands).

Do not copy secrets, tokens, credentials, private URLs, private issue content, or unrelated business logic.

When configuring multiple projects, inspect each project independently and apply the same workflow to each. Commit and push each project separately — do not batch commits across repos.

## Phase 2: Configure the current project

Use this workflow as the default process.

Create or update only the project-specific configuration that is necessary. Prefer updating existing files over creating duplicates.

### Repository preparation vs. implementation

When the target project has no implementation yet — a fresh repository, or one
holding only scaffolding — the job of this workflow is **preparation, not
implementation**:

1. fill `PROJECT_CONTEXT.md` from the user's brief;
2. configure `AGENTS.md`, `opencode.json`, and `.opencode/` (agents, instructions, skills);
3. add the `Makefile`, CI workflow, Dependabot, `CODEOWNERS`, and issue/PR templates;
4. scaffold the README from `README.md.template` (user-first order: about and
   how-to-use for the reader before developer detail) and the screenshot harness
   — `scripts/screenshots.mjs`, the `make screenshots` target, and
   `docs/screenshots/`. Both ship from day one, **before any UI exists**, so the
   project knows screenshots will be needed and can always regenerate them;
5. create the `dev` branch, the milestone, and the setup issue, then the setup branch;
6. open the setup PR, merge it into `dev`, and close the issue;
7. **stop.** Do not write application code.

The application issues come next, in the build order recorded in
`PROJECT_CONTEXT.md`, each with its own issue and branch. A setup pass that also
implements is two changes wearing one PR, and it makes "is the workflow itself
correct?" impossible to answer from the review.

The one exception is a `go.mod`-or-equivalent manifest when a project's gate
cannot run without it; add the manifest, not the feature.

### Verify the GitHub About and topics

During every setup, inspect repository metadata with
`gh repo view --json description,homepageUrl,repositoryTopics`. Check filled
values too: a generic description can be improved even when it is nonempty.
Write a concise description of what the project does and who it serves, using
verified project context. Add a small set of specific, lowercase GitHub topics
for the product, stack, and use case; preserve existing relevant topics and
remove obsolete ones only when the project evidence supports it. Set a homepage
only when a working project URL is known; never invent a deployment URL.

Use `gh repo edit` for the changes authorized by the setup request. Read the
metadata back with `gh repo view` and record the verified description and topics
in the setup result. If access is unavailable, report the metadata check as
unverified and state which changes remain; local README edits alone do not
complete this step. Keep the README About section and any in-app About view
consistent with this description, including a link to the source repository.

### Write the README for the reader

Scaffold the project README from `README.md.template`; do not write it from
scratch. Order it for the reader, not the developer:

- **About** and **How to use** come first — what the project is, and how a user
  uses it without opening the source. Ship only the essential implementation
  surface; the code is the detailed version.
- Developer detail (**How to develop**, commands, ports) comes last.
- Keep the Table of contents in sync with the `##` headings — a dead anchor is
  worse than no TOC.
- Always fill the **Repository** section with the GitHub URL from
  `PROJECT_CONTEXT.md`, and link the running app to it too (an About page or
  footer), so a reader is one click from the source.
- Delete the optional sections rather than leaving placeholders.

### Using PROJECT_CONTEXT.md

If `PROJECT_CONTEXT.md` exists in the project root:

1. Read it as the primary source of project identity
2. Use its sections to populate `AGENTS.md` placeholders:

| PROJECT_CONTEXT.md section | AGENTS.md section |
|---|---|
| "Identity" | "Project Objective" |
| "Problem" | "Problem" |
| "Goal" | "Goal" |
| "Stack" | "Main Technology" |
| "Architecture" | "Core Architecture" |
| "Directory Layout" | "Project Structure" |
| "Key Commands" | "Development Commands" |
| "Topology" | "Development Commands" (component list) |
| "Notes" | "Key Conventions" |

3. Do not ask the user to re-provide information already in `PROJECT_CONTEXT.md`
4. If `PROJECT_CONTEXT.md` is incomplete, fill gaps from codebase inspection
5. If `PROJECT_CONTEXT.md` does not exist, infer project context from codebase inspection (existing behavior) and ask the user for any information that cannot be inferred

**Design Decisions**, **Status**, and **Backlog** do not map to an `AGENTS.md`
section — they shape *how* the agent works rather than *what the project is*:
respect settled decisions (do not re-open them), do not re-do finished work, and
create implementation issues in the recorded build order.

### Agent permissions (mandatory)

When configuring opencode.json, ensure the plan agent has restricted Task tool permissions:

```json
"task": {
  "*": "deny",
  "explore": "allow",
  "reviewer": "allow"
}
```

This prevents plan mode from spawning build agents that bypass read-only restrictions. The plan agent should only spawn `explore` and `reviewer` subagents — both read-only. Implementation is handled by the build agent.

### Branch/PR/Milestone linking (mandatory)

When configuring a project, ensure:
- Branch names include issue numbers: `<type>/<issue-number>-<slug>`
- PRs reference issues: `Closes #<number>`
- Issues are assigned to milestones before work begins
- PRs are assigned to milestones when created
- CODEOWNERS file exists with project owner

Project-specific configuration may include:

- repository and issue-tracker information;
- branch naming conventions;
- labels and tags;
- package manager and lockfile;
- development commands;
- container dev-environment setup (optional — only if the project uses one);
- GitHub CLI requirements;
- OpenCode installation or verification;
- GitHub Actions requirements;
- pull request conventions;
- milestone conventions;
- README structure;
- project-specific .gitignore entries.

Keep project-specific values separate from this reusable workflow.

### Adapt, do not copy

Files reused from `engineering-workflow` are reused by **adapting** them, never by
copying them verbatim:

- replace every `<placeholder>` with a real value; leave none unreplaced;
- delete the sections that do not apply — a repository with no UI drops the
  frontend and visual-QA guidance rather than shipping instructions for code it
  will never have;
- replace example commands, directories, stack names, and branch slugs with the
  project's own;
- strip provenance that belongs to `engineering-workflow` itself — its
  `CHANGELOG`, issue numbers, and rationale about the library. A copied changelog
  is history about the library, not about the consumer project;
- keep the reusable rules that do apply, unchanged in intent.

A reused file that still carries another project's commands or history is a
defect: it tells a future agent to run commands this project does not have, and it
hides where the project's own rules are.

When creating issues, assign to a milestone before work begins. Use `gh issue edit <number> --milestone "<name>"`. Track progress on the GitHub Milestones page.

When creating PRs, PRs can merge multiple related issues (e.g., two bugs in the same module). Do not bundle unrelated changes into a single branch or PR. If additional issues are discovered during implementation, create a separate issue and branch.

If the project uses linting or formatting tools:

- verify that lint and format commands exist in package.json scripts or equivalent;
- ensure CI runs lint and type-check commands when applicable;
- document available commands in AGENTS.md or instruction files;
- do not add new linting tools unless the project has none and the team wants one;
- common tools by language: clang-format/clang-tidy (C++), ruff (Python), oxlint/eslint (JavaScript/TypeScript), prettier (multi-language).

If AGENTS.md already exists:

- preserve valid existing instructions;
- remove contradictions only when clearly justified;
- merge compatible instructions;
- do not duplicate rules;
- update it rather than creating another equivalent instruction file;
- AGENTS.md is the primary source of project-specific rules for agents — ensure it contains all workflow rules agents need (branch strategy, CI strategy, milestones, development commands, environment rules);
- if rules are only in .opencode/instructions/workflow.md, consider whether they should also be in AGENTS.md for visibility.

If instruction files exist (`.opencode/instructions/*.md`, `PROJECT_CONTEXT.md`, or similar):

- verify that claims about tests, linters, commands, and file counts match actual project state;
- update outdated descriptions rather than leaving contradictions;
- remove references to features or tools that no longer exist or have not been implemented yet.

If .opencode/agents/ already exists:

- preserve useful agents;
- update them only when needed;
- avoid creating duplicate agents;
- use specialized agents for planning, exploration, testing, review, documentation, or CI when useful;
- use parallel agents for independent tasks when this reduces elapsed time;
- do not force parallel execution for small, dependent, or sequential tasks.

When updating workflow files across multiple repos, update templates first, then reference files, then configured projects. Validate consistency across all repos. Commit and push each repo separately.

If the project uses a containerized dev environment (Docker Compose):

- keep setup reproducible;
- verify Node.js, npm, GitHub CLI, and OpenCode when required;
- use the repository's package manager and lockfile;
- document authentication without storing credentials;
- forward GitHub tokens at runtime (`GH_TOKEN` and `GITHUB_TOKEN`) instead of baking them into the image;
- make setup easy for a new contributor to follow;
- move repeated manual setup steps into the image when practical;
- verify the Dockerfile builds successfully and includes all required dependencies;
- document any manual setup steps that remain after container creation;
- when the project already has a Makefile with its own `help`, `doctor`, `check`, `test` or `setup`, put the sandbox targets in an included file (`include sandbox.mk`) and rename the colliding ones (`dev-doctor`, `setup-host`) rather than replacing the project's — its targets are what its users and agents already run;
- when the image has the project's runtime in it, the sandbox targets will also be run *inside* the sandbox by an agent; guard them (`[ -f /.dockerenv ]`) so they say "you are already inside the sandbox" instead of failing on a missing `docker`;
- drive the developer entry points against real Docker at least once (`make dev-up`, an agent target, `scripts/dev-up.py doctor`) — a fake `docker` in a test only proves what the fake was written to answer.

If GitHub Actions are used:

- inspect existing workflows before adding new ones;
- preserve working workflows;
- update only affected workflows;
- use Actions for CI, tests, linting, type checking, builds, releases, and other repository automation when appropriate;
- investigate the cause of CI failures instead of weakening checks merely to make them pass;
- treat a gate that cannot fail — a target that collects zero tests, a job that always skips — as unverified, not passed;
- use branch-based CI: feature branches from `dev`, merge to `dev`, release PR from `dev` to `main`;
- run CI **only** on `dev` → `main` PRs — never on feature branch PRs or push to `dev`;
- require local testing for feature branches;
- do NOT automatically create release PRs or merge to main — user must explicitly request;
- always return to `dev` branch after completing any merge;
- document local testing commands in AGENTS.md or README so contributors can verify before pushing.

If .gitignore exists:

- preserve valid existing entries;
- add only project-specific generated files, local configuration, credentials, caches, logs, or build output;
- do not add broad patterns that hide source files or important configuration;
- do not remove an existing entry unless it is clearly incorrect or obsolete.

Keep the README simple and readable. Update it when setup, usage, development commands, authentication, or the normal contribution workflow changes. Prefer short, step-by-step instructions.

## Phase 3: Identify workflow improvements

Compare the actual project experience with this workflow.

Find:

- repeated manual steps;
- unnecessary configuration;
- missing automation;
- unclear instructions;
- steps that caused wasted time;
- CI failures that could be prevented;
- gates that cannot fail — a test target that collects no tests, a job that always skips, an assertion with no possible failure;
- setup steps that should move into the container dev environment;
- tasks that should become scripts or GitHub Actions;
- tasks that could safely use parallel agents;
- rules in this workflow that are too specific, redundant, or ineffective;
- missing .gitignore entries or unnecessary ignore rules;
- documentation that contradicts actual project state;
- dependency management gaps (no Dependabot/Renovate for active repos);
- workflow inconsistencies across repos (templates vs reference files vs configured projects).

Classify every proposed change as one of:

- global improvement;
- project-specific rule;
- automation candidate;
- documentation improvement;
- unnecessary or obsolete rule.

Only promote a project practice to this workflow if it is useful for most future projects or can be expressed as an optional, conditional rule.

Do not promote:

- project names;
- repository names;
- framework-specific commands;
- business rules;
- private URLs;
- issue IDs;
- branch names;
- project-only labels;
- project-only .gitignore entries;
- assumptions that are not broadly reusable.

## Phase 4: Improve this workflow in place

Update this workflow directly only when an improvement is justified.

Requirements:

- preserve existing useful instructions;
- do not create a second workflow prompt;
- do not duplicate rules;
- resolve contradictions;
- prefer short, conditional rules;
- prefer automation over long instructions;
- keep parallel-agent usage conditional;
- keep issue, branch, CI, pull request, milestone, README, container dev-environment, .gitignore, and testing practices;
- keep project-specific values outside this workflow;
- make the workflow idempotent so it can be run repeatedly;
- do not silently remove an existing rule;
- if removing or substantially changing a rule, explain why;
- when the project uses multiple .gitignore files, verify each independently;
- when the project has supplementary context files loaded as instructions, verify their accuracy;
- distinguish between template files (with placeholders) and reference files (final values);
- do not create duplicates of reference files;
- when updating workflow files across repos, update templates first, then reference files, then configured projects.

Use language such as:

- “when applicable”;
- “when the repository uses…”;
- “if the project provides…”;
- “for independent tasks…”;
- “when required by the project…”

Do not make parallel-agent execution mandatory. Use it when tasks are independent and the parallel work provides a practical benefit. Use sequential execution when tasks depend on one another or parallelism would add overhead.

## Phase 5: Record the improvement

If this workflow already contains a changelog, update that changelog when the workflow changes.

If no changelog exists, add a short changelog section inside this workflow only if doing so is consistent with the file's existing format. Do not create a separate prompt or duplicate workflow file solely to record a change.

Each changelog entry must include:

- date;
- problem observed;
- improvement made;
- reason it is reusable;
- whether it is mandatory or conditional.

Use the following format:

CHANGELOG

- YYYY-MM-DD
  Problem: <what was observed>
  Improvement: <what changed>
  Reusable reason: <why this applies beyond one project>
  Requirement: <mandatory or conditional>

## Harvest improvements back to engineering-workflow

When a consumer project you just configured produces a reusable improvement to this workflow (a rule, a check, a script, or a guard that would have prevented the same mistake in any other project), open an issue in the `engineering-workflow` repository describing:

- **What you observed** — the footgun, friction, or gap
- **What you changed in the consumer project** — the concrete fix
- **Why it's reusable** — why the next project would benefit
- **How you would port it** — which templates/reference files in `engineering-workflow` change, and whether it needs a new validator check
- **Requirement** — mandatory or conditional

Open the issue before closing out the consumer project's work, and if you actually port it, apply the change to `engineering-workflow` in the same spirit: apply to templates first, reference files second, then validate with `make check`. Improvements are not optional — if you notice a reusable fix, you are expected to capture it.

Do not keep reusable improvements siloed in a single project.

## Phase 6: Validate

Before finishing:

- show the files that were changed;
- show the relevant diff;
- verify that no secrets were added;
- verify that no duplicate instructions were created;
- verify that project-specific details did not leak into this workflow;
- verify that the README remains simple;
- read back the GitHub About description, homepage, and topics; verify that missing or outdated metadata was addressed, or explicitly report unavailable access;
- verify that agent parallelism is conditional rather than mandatory;
- verify that setup and CI instructions match the actual project;
- verify that .gitignore changes are project-specific and do not hide important files;
- verify that AGENTS.md and instruction files do not contain outdated claims about tests, linters, or commands;
- verify that AGENTS.md contains all necessary workflow rules for agents;
- verify that all .gitignore files in the project were checked;
- verify that templates, reference files, and configured projects are consistent;
- verify that all unreplaced placeholders have been adapted;
- report commands that were run and their results;
- report remaining manual steps.

Do not create a new global workflow prompt. Maintain and improve the existing canonical workflow.

CHANGELOG

- 2026-11-25
  Problem: Setup checked repository files but missed GitHub metadata, leaving projects with a vague About description and no discoverable topics.
  Improvement: Inspect description, homepage, and topics during setup, improve them from verified context, preserve relevant topics, and read back the result. Keep the README and in-app About consistent and never invent a homepage URL.
  Reusable reason: A configured codebase can still present an empty or misleading repository landing page; metadata needs an explicit inspection and verification step.
  Requirement: mandatory during setup; changes depend on repository access.
- 2026-11-18
  Problem: The library's own docs conceded that `make codex-auto` could read every key in `.env`: Codex has no file deny list, and the opencode/Claude deny lists only match path and command strings, so no rule could close it. Separately, `testing.md` told agents to dispatch a workflow before calling it done, which GitHub refuses (`HTTP 404 … not found on the default branch`) for a workflow that has not reached the default branch yet — every new CI file.
  Improvement: The sandbox keeps the secret out of the container: `docker-compose.yml.template` mounts an empty tracked `scripts/masked-env` read-only over `/workspace/.env`, for every agent in every mode. `check-secrets` (in `preflight`, and `secret_files()` in the launcher) refuses to start while another `.env*`/`.envrc` is in the checkout, since those cannot be masked by name. The entry points create the `.env` target so Docker never makes it on the host as root, and `make setup` fills that empty placeholder. A new validator check drives `check-secrets`, the launcher and `make setup` in a scratch directory; eight mutations each fail it. The dispatch rule now says what to do for a new workflow: run its steps locally and name the release PR as its first real run.
  Reusable reason: An unattended agent with the project's keys is the risk the sandbox exists to bound, and a guard that relies on the agent honouring a deny list does not cover the agent that has none. Keeping the secret out of the container covers all of them, including agents added later.
  Requirement: mandatory (the mask and the guard); conditional (the dispatch note).
- 2026-11-18
  Problem: Adopting the sandbox into an existing project (a Python + Node video studio with its own Makefile) surfaced three gaps. `dev-up.py.template` queried `docker compose ps --format {{State}}` — no dot, an invalid Go template — so on real Docker every state lookup failed: `doctor` always reported the sandbox stopped, `agents-version` always refused, and every agent or shell start waited the full 180 s timeout. The validator drove the launcher against a fake `docker` that answered exactly `{{State}}`, so the check encoded the bug. Separately, `Dockerfile.template`'s `useradd` fails for uid 1000 on `node:*` (and recent `ubuntu:*`) bases, which already have a user there; and nothing said what to do when the project's Makefile already owns `help`/`doctor`/`check`.
  Improvement: The launcher asks for `{{.State}}`/`{{.Health}}`. The validator's fake `docker` now behaves like Compose — it answers only the dotted field and rejects a dotless one with Compose's error — and the old template fails the check (timeouts on all six agent commands). `Dockerfile.template` documents removing a base image's uid-1000 user. Phase 2 gains three conditional rules: an existing Makefile gets the sandbox targets through an include with collisions renamed, sandbox targets guard against being run inside the sandbox, and the entry points are driven against real Docker once.
  Reusable reason: The launcher bug hit every project copied from the library, on native Windows, the one platform the launcher exists for — and a fake that answers what the code sends is a gate that cannot fail. The other two are the first two things any adoption into an existing project trips over.
  Requirement: mandatory (launcher fix, validator); conditional (Dockerfile note, Makefile adoption rules).
- 2026-10-19
  Problem: Every developer entry point the library shipped assumed a POSIX shell on a Linux host, so projects scaffolded from it only ran on the author's Fedora machine. `Makefile.template` ran `id -u`/`id -g` in `dev-up` and gated `preflight` on `test -x ~/.opencode/bin/opencode`; on native Windows `make` runs under cmd.exe/PowerShell, so that preflight could not work at all and `make dev-up` failed with an opencode-not-found error. `docker-compose.yml.template` put four host-only bind mounts (gh/opencode config, `~/.gitconfig`) in the base file, where a missing source is a hard failure on Windows and creates a root-owned directory on Linux — so a single absent `~/.config/gh` broke the one command that file existed to support. There was no `.gitattributes`, so a Windows clone with `core.autocrlf=true` served CRLF scripts into the Linux container and bash died with `/bin/bash^M: bad interpreter`. No Python/PowerShell launcher existed, and `README.md.template` had no OS guidance at all.
  Improvement: Harvested the three-layer pattern `ai-document-platform` proved in #760–#766. The base compose now defaults every host-derived variable inline (`${HOST_UID:-1000}`), invokes the entrypoint through `/bin/bash <script>` (a Windows bind mount does not preserve the exec bit), and carries only the workspace mount; the host-only mounts moved to a new `docker-compose.agent.yml.template` overlay, merged only when an ELF-magic check proves a Linux opencode binary exists. `Makefile.template` gained GNU→BSD→`id` stat fallbacks and split the agent gate: `preflight` never fails on a missing agent, while a separate `require-agent` target (depended on only by `dev-opencode`) carries the WSL2/host-run remediation. Added `scripts/dev-up.py.template` (stdlib-only, `os.name == "nt"`, `Path.as_posix()` normalization, GH-token parity with `resolve-gh-token.sh`) plus a `dev-up.ps1` wrapper, `.gitattributes.template` forcing LF, and a CRLF guard above `set -euo pipefail` in `dev-entrypoint.sh.template` that prints the `git rm --cached && git reset --hard` remedy. Documented the OS matrix (Linux/macOS/WSL2/Windows-native) and a Troubleshooting entry in `README.md.template` and `AGENTS.md.template`, and pinned the whole contract with six validator checks.
  Reusable reason: A Linux-only sandbox is the silent-failure twin of a run that never triggered — it works for its author and for nobody else, and every new project rediscovers that `id -u` and `test -x` do not exist on Windows, that a missing bind-mount source is fatal there, and that CRLF breaks a bash shebang. Shipping the guard with the template means a copied project is never handed a Fedora-only setup. Deliberate divergences from the source: no Docker socket mount in the overlay (this library's trusted-agent model excludes it), and topology-neutral paths (`/workspace`, a single `dev` service, no `worker`/infra pair).
  Requirement: mandatory.
- 2026-10-14
  Problem: `PROJECT_CONTEXT.md.template` captured what the project is — identity, stack, architecture, commands — but not **why** decisions were made, where the work currently stands, or what is queued next. Those answers lived only in people's heads or in commit history, so an agent re-litigated settled decisions and could not tell done from not-done; with no recorded build order, it had to guess the sequence for implementation issues.
  Improvement: Added three sections to `PROJECT_CONTEXT.md.template` — **Design Decisions** (settled choices plus rationale, so they are not re-opened), **Status** (done vs. in progress, so finished work is not redone), and **Backlog** (what is next, in build order). Noted in `WORKFLOW_PROMPT.md` that these three sections shape how the agent works rather than mapping to an `AGENTS.md` section, and updated the README template and placeholder tables.
  Reusable reason: Every project accumulates decisions whose rationale is invisible once the people who made them move on, and a fresh context file that records *why* — not just *what* — spares the next session from relitigating them. A recorded build order also keeps issue creation deterministic instead of guessed.
  Requirement: conditional.
- 2026-10-14
  Problem: Three verification gaps the doctrine did not cover. Visual verification was only a `testing.md` section, never a step in the iteration workflow, so an agent could finish a UI-touching change without ever being told to look at it. There was no gate/baseline doctrine, so a newcomer on an inherited red suite "fixed" pre-existing failures inside an unrelated PR — making "is my change correct?" unanswerable from the diff — or adopted a gate that cannot fail (no tests collected, a job that always skips) and read it as green. And a test that truncates or drops tables acts on whatever `DATABASE_URL` points at, so a misconfigured run can wipe a real database.
  Improvement: Made visual verification a step in `workflow.md`'s "4. Test" (conditional on a `visual` subagent, pointing at `testing.md` → "Visual checks") and added it to the dev-mode prompt's test phase. Added a "Gates and baselines" section to `testing.md` — do not fix pre-existing failures inside an unrelated PR, record a known-failing baseline, and treat a gate that cannot fail as unverified rather than passed. Added a "Destructive tests must assert the target database" subsection requiring the suite to assert the connected database's name before it destroys anything. Echoed the doctrine in `WORKFLOW_PROMPT.md` Phase 2 (CI) and Phase 3 (Find list). No validator change: the existing instruction-pair checks keep both tiers in sync.
  Reusable reason: Each gap is silent in the same way — a green signal that proves nothing. A green suite does not mean the page renders, a red suite inherited from someone else is not yours to fix inside your PR, and a test that names no database will happily destroy the one it is pointed at. Making the visual look a workflow step (not a buried section) and asserting the destructive target are cheap rules that prevent expensive, hard-to-notice failures.
  Requirement: mandatory.
- 2026-10-14
  Problem: Session memory was 3-tier (`global.md`, `current.md`, `archive/`). Durable lessons — a footgun that cost time, the command that actually works, a decision's rationale — had no home: they either bloated `global.md`, whose cap is meant for tracked work (issues, milestones, current task, decisions), or were lost when `current.md` was trimmed at session end. The archive is history, not a growing body of reusable lessons, so a lesson that did not fit the cap was simply dropped and rediscovered next session.
  Improvement: Added `lessons.md` as a 4th memory tier — a bounded (≤ ~100 lines) store for durable, cross-session lessons — and a "Bounded offload" rule: when `global.md` approaches its cap, move the durable lessons it accumulated into `lessons.md` and keep only tracked work behind, pruning lessons the codebase or workflow now enforces. Updated `memory.md` and the "Session Memory" section of `AGENTS.md` in both tiers from "3-tier" to "4-tier". `.opencode/memory/` was already gitignored wholesale, so `lessons.md` needed no new ignore entry and no validator change was required.
  Reusable reason: A bounded working-memory file forces a choice between tracked work and durable lessons when it fills, and the lesson — being the less urgent of the two — is what gets deleted; the next session then relearns it. A separate capped tier keeps both small and makes "have I solved this before?" answerable without scanning history.
  Requirement: conditional.
- 2026-10-11
  Problem: The library shipped CI workflows for generic, node, go, python, flutter, and mixed projects, and per-component Makefile stubs for go, node, python, flutter, and generic — but nothing for Rust. A Rust consumer had no `ci.rust.yml.template` and no `makefile.component-rust`, so its CI and `make check` wiring had to be hand-written, and the only Rust path was to copy another language's template and rewrite it. The gap stayed invisible because nothing enumerated the supported stacks, and `check_ci_claims_document_skipped` hardcoded its list of workflow files — so a newly added CI variant would not have been required to carry the "Skipped is not passed" warning at all.
  Improvement: Added `templates/.github/workflows/ci.rust.yml.template` (rustfmt, clippy, test, build — every cargo command `--locked`) and `templates/components/makefile.component-rust`; declared both in the validator; extended `check_ci_template_uses_locked_installs` with a Rust branch requiring `--locked`; and replaced `check_ci_claims_document_skipped`'s hardcoded workflow list with a glob over `templates/.github/workflows/ci*.yml*`. Updated the README template table and the AGENTS.md structure and lockfile-row prose.
  Reusable reason: A new stack belongs in the library the same way Go's does — the next Rust project copies a working CI instead of rewriting one. `--locked` is Rust's lockfile guarantee, the same failure mode `npm ci` and `uv sync --locked` prevent: an unlocked run resolves a dependency set nobody reviewed. Globbing the "skipped is not passed" targets closes the gap for every future CI variant, not just this one.
  Requirement: mandatory.
- 2026-10-10
  Problem: `templates/docker-compose.yml.template` published the dev port as a bare `"<host-port>:<container-port>"`, and both shipped consumers resolved the host side to `8080`. Two dev sandboxes then collide: the second `dev` container cannot program its port mapping and can be left running with no network attachment at all. With no network, Docker falls back to copying the host's `/etc/resolv.conf` into the container — on a systemd-resolved host that is `127.0.0.53`, dead inside the container netns — so every DNS lookup fails and the in-container `opencode` TUI cannot reach the model API, retrying "Unable to connect" forever. Observed on `distributed-task-queue` while `distributed-key-value-store` held `8080`; the container showed `HostConfig.NetworkMode` set but `NetworkSettings.Networks = {}`.
  Improvement: The dev service now publishes `"${HOST_PORT:-<host-port>}:<container-port>"`, so each project can pick a distinct host port without editing the file. Added a validator check that the published host port stays env-overridable (keeping both placeholders), a check-table row in `AGENTS.md`, and a README note on the `HOST_PORT` override.
  Reusable reason: A literal host port is the collision twin of a run that never triggered — the first sandbox is fine and the failure only appears when a second runs, so nothing is there to notice it until an agent cannot reach the API. The guard ships with the template so a copied project is never handed a colliding literal in the first place.
  Requirement: Mandatory.
- 2026-10-10
  Problem: The dev-sandbox image ran the container as `user: "${HOST_UID}:${HOST_GID}"` but baked no account or home for that uid, and the rc hook was wired only into root's shell files. The first consumer shell session greeted the user with `I have no name!@<cid>:/workspace$` and no `[SANDBOX]` badge: compose already passed `HOST_UID`/`HOST_GID` as build args, the Dockerfile never declared them, so they were silently dropped — no passwd entry for the runtime uid and no `/home/<user-name>` for `HOME` to point at. `docker compose exec dev bash` is an interactive *non-login* shell, so it reads only `$HOME/.bashrc` and never `/etc/profile.d/`, which is where the badge script sat. The source repo the template was harvested from (`ai-code-evaluation-platform`) creates `devuser` at build time and appends the rc hook to both root's and devuser's rc files; both details were lost in adaptation.
  Improvement: Dockerfile template now declares `ARG HOST_UID`/`ARG HOST_GID` (after FROM), creates a `devuser` account matching that uid/gid with `--create-home --shell zsh` (conditional so a taken uid fails the build readably instead of producing a broken shell), sets `USER devuser`, adds `safe.directory /workspace`, and appends the rc sourcing hook to `/home/devuser/.{bashrc,zshrc,zprofile}` as well as root's; compose template points `HOME` and the ro mounts at `/home/devuser`; added a validator check that every compose build arg is declared `ARG` in the Dockerfile.
  Reusable reason: Every consumer project sets `user:` to the host uid/gid but gets the account for free only if the Dockerfile consumes the build args — the failure is silent at build time and shows up only in the first interactive shell, so the guard must ship with the template (a copied project is never handed a name the reference never mentions). The non-login invokes the same lesson: a shell that never reads `/etc/profile.d/` needs the hook in its own rc files.
  Requirement: Mandatory.
- 2026-10-10
  Problem: The dev-sandbox `Dockerfile.template` declared its build-time ARGs (`GH_CLI_VERSION`, `TARGETARCH`) before the first `FROM`. An ARG declared before FROM is in scope only for the FROM lines themselves — it expands empty in every instruction after FROM. The first consumer smoke test failed the image build at the gh download step with a 404: `${GH_CLI_VERSION}` was empty, so the URL became `/download//gh__linux_amd64.tar.gz`. No linter or config check caught it because nothing executed the build; the source repo the template was harvested from had the ARGs correctly placed after FROM, and that placement detail was lost in adaptation. The gh pin (v2.101.0) also predated v2.102.0, which fixes four security advisories.
  Improvement: Declared `ARG GH_CLI_VERSION` / `ARG TARGETARCH` after the first FROM with a comment stating why; added a `gh --version` verification to the install layer; bumped the gh pin to v2.102.0 in the Dockerfile and mise templates; removed the obsolete `version: "3.9"` key from the compose template; added a validator check that re-declares every pre-FROM ARG after FROM.
  Reusable reason: A build-time ARG before FROM is the silent-failure twin of a run that never triggered — nothing fails until a real build executes the layer, and on a remote/CI host that is exactly when a debugging session is most expensive. Every project that consumes the template inherits the empty-expansion bug, so the guard ships with the template instead of the fix being rediscovered per project.
  Requirement: Mandatory.
- 2026-10-10
  Problem: The 2026-10-05 compose/devenv entry shipped a container solution but consumers still had no opinionated dev-sandbox story: what runs in the container, how the agent's GitHub credentials reach it, whether it can manage containers itself. Two consumer projects (`ai-document-platform`, `ai-code-evaluation-platform`) had each evolved the same answer independently — docker compose dev service, gh + opencode pre-configured inside, host config mounted read-only, tokens forwarded at runtime, fast reload — and their two implementations differed in exactly the ways the library would otherwise have to reconcile.
  Improvement: Harvested a unified dev-sandbox template set — `WORKFLOW_PROMPT.dev.md.template` (development-mode prompt, 8 phases), `Dockerfile.template`, `docker-compose.yml.template` (topology-neutral, token forwarding, ro gh/opencode/gitconfig mounts, **no docker socket**), `mise.toml.template`, `.dockerignore.template`, and helper scripts (`dev-entrypoint.sh.template`, `open-in-sandbox.sh.template`, `ensure-sandbox-running.sh.template`, `setup-host-tools.sh.template`, `dev-sandbox-rc.sh.template`, `resolve-gh-token.sh` upgraded with a bounded probe and a `gh`-credential-store fallback for the `gh auth login` case where `GH_TOKEN`/`GITHUB_TOKEN` are blank). The "Skipped is not passed" doctrine is echoed in the dev prompt template.
  Reusable reason: Every consumer with a dev environment hits the same four questions — what image, how the token gets in without being baked in, how the agent reads host config, and whether the container can nest docker. A default answer shipped once beats each project reinventing one of four variants.
  Requirement: Conditional.
- 2026-10-09
  Problem: A second AI-agent project (`ai-document-platform`) had evolved six workflow patterns this library lacked: releasing `dev` → `main` with `--delete-branch` (which deletes the integration branch), CI docs/claims that do not distinguish a skipped run from a pass, no visual-QA doctrine, no `github-workflow` command-cookbook skill, a single-file `progress.md` instead of tiered session memory, and no scoped `tester` agent.
  Improvement: Harvested all six — release-merge safety (never `--delete-branch` on a release, merge `main` back into `dev`, verify `dev` survived); "Skipped is not passed" in `AGENTS.md` and every workflow template; a visual-QA section in `testing.md` and a `visual` agent rewrite; the `github-workflow` skill shipped in both tiers; a 3-tier `.opencode/memory/` system replacing `progress.md`, now gitignored in both tiers; and a `tester` agent whose `edit` is scoped to test files. Added four validator checks (release merge, skipped-is-not-passed, skills-in-both-tiers, memory-gitignored) and strengthened the secret guard to resolve agent-level `edit` globs. Deliberate divergences from the source: `visual` stays read-only (no capture tooling) and no project-specific paths, ports, or stack names ship.
  Reusable reason: Every pattern guards a failure that is otherwise silent — a release that deletes the branch everything targets, a green run that executed nothing, a skill advertised but never shipped, or per-machine memory committed to history. Porting them into the canonical library means each new project inherits the fix instead of rediscovering it.
  Requirement: Conditional.
- 2026-10-05
  Problem: This workflow library drew lessons from other AI-agent setups, but did not record its provenance, its deliberate exclusions, or its rationale for diverging. Without provenance, future maintainers cannot judge whether an observed change is a regression against a source of truth or a genuine improvement.
  Improvement: Recorded provenance (ported patterns from `ai-code-evaluation-platform` where applicable: secret-file enforcement + session memory (#22), CI hardening with pinned actions and lockfile enforcement (#26), explicit issue close on dev merge and linking-only Closes (#28); deliberately excluded: Docker/K8s/devspace tooling, `mise.toml`, and the stale `setup-uv@v7` action pin in favour of `v10`). Added an explicit "harvest improvements back to engineering-workflow" step to feed lessons learned back into the canonical templates.
  Reusable reason: Any template library that copies patterns from an existing project must document what it borrows, what it rejects and why, and how it feeds improvements home. That prevents cargo-culting, keeps the canonical source maintainable, and stops the same footgun being solved ten times.
  Requirement: Conditional.
- 2026-10-05
  Problem: The library shipped a Dev Container template, but the template library itself does not run in a container, the devcontainer referenced a docker-compose file that was never shipped, and a GitHub token forwarded into a dev container had no template that supported it.
  Improvement: Replaced the devcontainer template with a topology-neutral Docker Compose template plus Dockerfile and token-resolution script templates, made the compose target set opt-in via the Makefile template, and corrected the runtime-environment claims in the documentation.
  Reusable reason: Consumers run the dev environment either directly or in a container, so the container path must be optional and topology-neutral. Projects that export GH_TOKEN rather than GITHUB_TOKEN fail inside the container with an unauthenticated gh, which looks like a broken CLI rather than a missing environment variable.
  Requirement: Conditional.

- 2026-09-09
  Problem: WORKFLOW_PROMPT.md did not explicitly state that AGENTS.md is the primary source of project-specific rules for agents, and agents may not follow workflow rules if they are only in .opencode/instructions/workflow.md.
  Improvement: Added AGENTS.md purpose guidance to Phase 2 (primary source of rules, ensure all workflow rules are documented). Added validation check in Phase 6 to verify AGENTS.md contains all necessary rules. Updated AGENTS.md template with "Rules for Agents" section.
  Reusable reason: Agents read AGENTS.md to understand project rules. If rules are scattered across multiple files or missing from AGENTS.md, agents may not follow the correct workflow. Centralizing rules in AGENTS.md ensures consistent agent behavior.
  Requirement: Mandatory.

- 2026-09-09
  Problem: Workflow lacked guidance on batch project configuration, template adaptation, milestone linking, PR flexibility, and workflow consistency across repos. Branch-based CI was described as conditional but is now standard.
  Improvement: Added batch inspection guidance to Phase 1. Added template adaptation, milestone linking, PR flexibility, and workflow consistency guidance to Phase 2. Updated branch-based CI from conditional to standard. Added workflow consistency to Phase 3 Find list. Added template vs reference distinction to Phase 4. Added consistency validation to Phase 6.
  Reusable reason: Most projects benefit from consistent workflow application, milestone tracking, and flexible PR scope. Branch-based CI is now the standard approach for cost-effective quality assurance. Workflow consistency across repos prevents agent confusion and ensures uniform practices.
  Requirement: Mandatory.

- 2026-09-09
  Problem: Parallel-agent guidance could be interpreted as requiring parallel execution, and project-specific .gitignore maintenance was not explicitly covered.
  Improvement: Added conditional parallel-agent guidance and explicit inspection and validation rules for .gitignore files.
  Reusable reason: Most repositories benefit from faster independent work and from preventing generated files, credentials, and local artifacts from entering version control.
  Requirement: Conditional.

- 2026-09-09
  Problem: Workflow inspection phase missed supplementary context files, multiple .gitignore files, dependency management, and documentation accuracy checks. Configuration phase lacked linting/formatting and Dev Container post-create guidance.
  Improvement: Added inspection items for context files, multiple .gitignore, Dependabot, CODEOWNERS, and documentation accuracy. Added linting/formatting setup guidance, post-create command verification, and documentation drift checks. Expanded validation checklist.
  Reusable reason: Most projects accumulate documentation drift over time, use multiple .gitignore files in monorepos, and benefit from dependency management. Catching contradictions early prevents agent confusion.
  Requirement: Conditional.

- 2026-09-09
  Problem: Workflow incorrectly referenced .opencode/config.json as a valid config location, ROADMAP.md as a supplementary context file, C++ linting/testing tools, or custom Dockerfiles in Dev Containers.
  Improvement: Changed .opencode/config.json to .opencode/opencode.json in Phase 1, ROADMAP.md to supplementary context, expanded linting examples with C++ tools, and added Dockerfile guidance to Dev Container section.
  Reusable reason: C++ projects are common, .opencode/opencode.json is the correct alternative location, ROADMAP.md is a valuable context file, and custom Dockerfiles are standard in Dev Container setups.
  Requirement: Conditional.

- 2026-09-09
  Problem: Workflow lacked guidance on when to run CI actions, leading to CI running on every PR and increasing costs.
  Improvement: Added branch-based CI guidance recommending CI only on milestone-completion PRs (dev → main) with local testing for feature branches. Added branch strategy inspection to Phase 1.
  Reusable reason: Many projects want to reduce CI costs while maintaining quality. Branch-based CI forces local testing discipline and provides a clear milestone-based release cadence.
  Requirement: Conditional.

- 2026-09-09
  Problem: Workflow had no structured way to capture project identity. AGENTS.md placeholders like "Project Objective" and "Problem" required the agent to infer everything from codebase inspection, which fails for new projects or when the user wants to provide explicit context.
  Improvement: Added PROJECT_CONTEXT.md as a structured input file. Phase 1 checks for it first. Phase 2 uses it to populate AGENTS.md placeholders via a mapping table. Created templates/PROJECT_CONTEXT.md.template with reusable sections. Updated opencode.json.template to load it as an instruction. Updated AGENTS.md.template to reference it as the source.
  Reusable reason: A structured context file eliminates guesswork, makes AGENTS.md configuration deterministic, and works for both new and existing projects. The template is generic and project-agnostic.
  Requirement: Mandatory when PROJECT_CONTEXT.md exists; otherwise falls back to codebase inspection.


