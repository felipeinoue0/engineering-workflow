# 🧭 Engineering Workflow

**Reusable AI-agent development workflow for opencode, Claude Code and Codex.**

Configure any project with a proven 6-phase methodology, starter templates, and reference agent definitions.

[![License: Proprietary](https://img.shields.io/badge/license-Proprietary-red)](https://github.com/felipeinoue0/engineering-workflow/blob/main/README.md#-license)
[![Validated](https://img.shields.io/badge/validated-%60make%20check%60-22c55e)](https://github.com/felipeinoue0/engineering-workflow)

---

## 🚀 Start in thirty seconds

```bash
# copy templates into your project
cp templates/PROJECT_CONTEXT.md.template ../myproject/PROJECT_CONTEXT.md
# fill it in, then run with OpenCode
```

Tell the agent: "Use the workflow prompt to configure this project".

## 🗺️ How it fits together

```mermaid
flowchart LR
  C["PROJECT_CONTEXT.md"] --> A["AGENTS.md"]
  A --> O["opencode.json"]
  O --> P[".opencode/ (agents, instructions, skills)"]
  P --> T["templates/ copied into project"]
```

## 🎯 Pick your path

| I want to… | Go here |
| --- | --- |
| **adopt the workflow on an existing project** | [README — How to use](https://github.com/felipeinoue0/engineering-workflow#-set-up-a-project) |
| **start a new project from templates** | [README — Templates available](https://github.com/felipeinoue0/engineering-workflow#-reference) |
| **understand the 6-phase methodology** | [README — 6-phase methodology](https://github.com/felipeinoue0/engineering-workflow#️-how-it-works) |
| **configure agents and permissions** | [AGENTS.md](https://github.com/felipeinoue0/engineering-workflow/blob/main/AGENTS.md) |
| **fill placeholders correctly** | [README — Placeholders](https://github.com/felipeinoue0/engineering-workflow#-reference) |

## 📦 What's in the library

| Area | Purpose |
| --- | --- |
| **Templates** | Copyable starter files with `<placeholder>` markers |
| **Agents** | `build`, `plan`, `reviewer` definitions and permissions |
| **Instructions** | Workflow, testing, and memory conventions |
| **Skills** | `github-workflow` command cookbook |
| **CI & gates** | Release-only CI, branch gate, and `make check` validation |

---

📖 [README](https://github.com/felipeinoue0/engineering-workflow) · 🧪 [Issues](https://github.com/felipeinoue0/engineering-workflow/issues) · 🗺️ [Milestones](https://github.com/felipeinoue0/engineering-workflow/milestones) · 🤝 [Contributing](https://github.com/felipeinoue0/engineering-workflow/blob/main/.github/pull_request_template.md)
