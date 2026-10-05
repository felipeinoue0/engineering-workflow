# Engineering Workflow

Reusable AI-agent development workflow for OpenCode. Configure any project with a proven 6-phase methodology, starter templates, and reference agent definitions.

## What's Inside

```
engineering-workflow/
├── WORKFLOW_PROMPT.md      # Core workflow — copy into your project and run with OpenCode
├── AGENTS.md               # Reference agent configuration (demonstrates the pattern)
├── opencode.json           # Working OpenCode config with agents and permissions
├── .opencode/              # Reference agent definitions and instructions
├── templates/              # Starter files for new projects
└── .github/                # GitHub templates for this repo
```

## How to Use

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

## Prerequisites

- [GitHub CLI](https://cli.github.com/) authenticated (`gh auth login`) — or use the Dev Container which auto-configures this
- Git configured
- OpenCode — auto-installed by the Dev Container; for local use, see [opencode.ai/docs](https://opencode.ai/docs)

## 6-Phase Methodology

The workflow follows a structured approach:

| Phase | Purpose |
|-------|---------|
| **1. Inspect** | Understand the project's current state |
| **2. Configure** | Set up or update project-specific configuration |
| **3. Identify** | Find workflow improvements and gaps |
| **4. Improve** | Update the workflow in place with justified changes |
| **5. Record** | Log improvements in the changelog |
| **6. Validate** | Verify correctness and no secrets leaked |

## Templates Available

| Template | Purpose |
|----------|---------|
| `PROJECT_CONTEXT.md.template` | Structured project context — fills AGENTS.md placeholders automatically |
| `AGENTS.md.template` | Starter agent configuration for your project |
| `opencode.json.template` | OpenCode config with agents and permissions |
| `.opencode/agents/*.template` | Agent definitions (build, plan, reviewer) |
| `.opencode/instructions/*.template` | Workflow and testing conventions |
| `.github/workflows/ci.yml.template` | CI pipeline with label-gating |
| `.github/ISSUE_TEMPLATE/*.template` | Bug report and feature request templates |
| `.github/pull_request_template.md.template` | PR template |
| `.devcontainer/devcontainer.json.template` | Dev Container configuration |
| `.gitignore.template` | Comprehensive gitignore |
| `dependabot.yml.template` | Dependabot with dependency grouping |

## Philosophy

- **Conditional over mandatory** — Rules use "when applicable", "if the project provides..."
- **Project-specific values stay out** — The workflow never contains project names, URLs, or credentials
- **Prefer automation** — Scripts and CI over long manual instructions
- **Parallel when beneficial** — Parallel agents for independent tasks, sequential for dependent ones
- **Documentation accuracy** — Verify claims match actual project state

## License

Proprietary. All rights reserved.
