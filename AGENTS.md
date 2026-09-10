# AGENTS.md

> **Source**: Product sections below are populated from `PROJECT_CONTEXT.md`.
> Copy `PROJECT_CONTEXT.md.template` to your project root, fill it in, then run the workflow.

### Product

## Project Objective

<Describe your product here — what it does, who it's for, and why it exists.>

### Problem

<What problem does this product solve?>

### Goal

<What should users be able to do with this product?>

### Main Technology

- Frontend: <framework, language>
- Backend: <language, framework>
- Database: <database>
- ORM: <ORM>
- Storage: <object storage or file system>
- Queue and cache: <message queue, cache layer>
- Background jobs: <job system>
- Authentication: <auth method>
- Vector search: <vector DB or extension, if applicable>
- AI: <LLM API, if applicable>
- Development: Docker and Dev Containers

### Core Architecture

```text
<Frontend>
  ↓
<Backend API>
  ↓
<Database>
  ↓
<Background Worker>
  ↓
<External Services>
```

## Project Structure

<Describe your project layout — monorepo, multi-service, etc.>

```
backend/    # API and business logic
frontend/   # User interface
```

## Development Commands

### Backend

```bash
cd backend
<package-manager> install    # Install dependencies
<run-dev-command>            # Start dev server
<run-migrations>             # Run database migrations
```

### Frontend

```bash
cd frontend
npm install                  # Install dependencies
npm run dev                  # Start dev server
npm run build                # Build for production
npm run lint                 # Lint code
```

### Docker Compose (Full Stack)

```bash
docker compose up -d         # Start all services
docker compose down          # Stop all services
docker compose logs -f       # View logs
```

## Runtime Environment

The AI agent (opencode) runs **inside a Dev Container**, not on a bare machine.

### What the agent CAN do

- Run backend commands (package manager, language runtime)
- Run frontend commands (npm, npx, node)
- Run git and GitHub CLI commands
- Access services at forwarded ports

### What the agent CANNOT do

- Run `docker` or `docker compose` commands (not available inside the container)
- Access the Docker socket
- Modify the host filesystem (only the workspace is writable)

### Service ports (forwarded from host)

- Backend API: `localhost:<port>`
- Frontend Dev: `localhost:<port>`
- Database: `localhost:<port>`
- Cache: `localhost:<port>`

## Environment Variables

Backend reads from `<env-file-path>` (gitignored):
- `DATABASE_URL`: Database connection
- `SECRET_KEY`: JWT signing key (required)
- Other service-specific variables

## Key Conventions

- Linting: <linter name> for <which parts>
- Testing: <test framework> for <which parts>
- CI: GitHub Actions runs lint + build + test on `dev` → `main` PRs only
- Local testing: run `make check` (or equivalent) before pushing feature branches
- Auth: <authentication approach>
- Database: UUID primary keys (if applicable)

## Environment and Secret-File Rules

- The backend environment file is `<env-file-path>`.
- Never access it without explicit permission.
- Never open, read, print, summarize, quote, or send the contents of `.env`, `.env.*`, or any other environment/secret file unless the user explicitly gives permission in the current conversation.
- Never run commands that reveal environment values (e.g., `cat .env`, `printenv`, `env`).
- Never display, repeat, log, store, or include secret values in responses, code changes, or commits.

If the user explicitly permits reading environment configuration:

1. Read only non-secret variables.
2. Do not read or reveal variables whose names contain: `KEY`, `TOKEN`, `SECRET`, `PASSWORD`, `PASS`, `CREDENTIAL`, `AUTH`, `PRIVATE`, `CERT`, `COOKIE`, `WEBHOOK`, `DATABASE_URL`, `CONNECTION_STRING`.
3. Do not reveal the values of ambiguous variables. Ask for permission before reading them.
4. You may read safe configuration variables such as: `NODE_ENV`, `ENVIRONMENT`, `PORT`, `HOST`, `API_URL`, `DEBUG`.
5. If a file contains both safe and secret variables, read only the explicitly approved safe variables.
6. Never include secret values in the final answer. Refer to them only by variable name.
7. Prefer checking whether a variable exists rather than printing its value.

## Development Workflow

### Git Workflow

- Branch from `dev` (not `main`)
- Never push directly to `dev` or `main`
- Branch naming: `<type>/<issue-number>-<slug>` (e.g., `feat/42-skill-timeout`)
- Branch types: `feat/`, `fix/`, `refactor/`, `docs/`, `test/`, `chore/`, `ci/`
- Use conventional commits: `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`, `ci:`
- All testing is local for feature branches — CI only runs on `dev` → `main` PRs
- Do NOT merge pull requests unless explicitly instructed
- Every change is tracked on GitHub: **issue → branch → PR → merge**

### Branch Strategy

```text
main          ← release merges (CI runs here)
  └── dev     ← integration branch (all feature branches merge here)
        ├── feat/42-skill-timeout
        ├── fix/17-voice-error
        └── refactor/31-schema-validation
```

- Feature branches: `feat/<issue>-<slug>` → merge to `dev`
- Release: `dev` → `main` (PR triggers CI)
- Hotfixes: `fix/<issue>-<slug>` → merge to `dev`, cherry-pick to `main` if urgent

### Milestones

- Every issue MUST be assigned to a milestone before work begins
- Milestones represent releases or sprint iterations
- Use `gh issue edit <number> --milestone "<milestone-name>"`
- Track milestone progress on the GitHub Milestones page

### Agents

Agent definitions live in `opencode.json` and `.opencode/agents/`:

- **build** (primary): Full development work with all tools enabled
- **plan** (primary): Analysis and planning without making changes
- **reviewer** (subagent): Reviews code for bugs, security, and regressions

### Skills

- Load relevant skills when working on specific domains (e.g., API design, Docker, GitHub workflow)

### Rules for Agents

All workflow rules that agents must follow are documented in this file. When configuring a project, ensure AGENTS.md contains:

- branch strategy and naming conventions;
- CI strategy (which PRs trigger CI, local testing requirements);
- milestone and issue conventions;
- development commands (test, lint, build, format);
- environment and secret-file rules;
- any project-specific constraints or permissions.
