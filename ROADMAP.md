# Engineering Workflow Roadmap

Destination: **v1.0** — a complete, production-ready template library that any project
can adopt in minutes. Every template is tested, every agent definition is tuned, and
the workflow itself follows the dev→main pattern it teaches.

> **v1.0 shipped 2026-10-14** (release PR #83). The section tables below are the
> historical v1.0 plan; several C–F rows name draft branches that were never opened.
> From `v1.1` on, the GitHub Milestones page is the authoritative tracker.

> **Issue-first workflow (always).** Every change starts with an issue:
> open/organize it, confirm it fits the roadmap milestone below, create the
> branch for that issue, build, test, open a PR that closes the issue, and
> merge into `dev`. Never push to `main` directly — `main` only receives
> merges from `dev` via pull request when ready for release. See
> `AGENTS.md` → Development Workflow.

> Note on numbering: GitHub shares **one number sequence for issues and PRs**,
> so `#<n>` may be an issue or a PR. Each row lists both explicitly.

## Definition of Done — "A complete, production-ready template library"

- Every template has working placeholder values that clearly show what to fill in
- opencode.json and templates/opencode.json.template are always in sync
- Agent definitions (build, plan, reviewer) are tuned for this repo's workflow
- AGENTS.md demonstrates a filled-in working example
- WORKFLOW_PROMPT.md documents the 6-phase methodology with real examples
- The repo itself follows the dev→main workflow it teaches
- No orphaned branches, PRs, or issues — every change is linked

## Milestones → Issues → PRs

### A — Foundation and Configuration
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| #1 ✅ | Add PROJECT_CONTEXT.md template | `feat/1-project-context-template` | #2 ✅ |
| #3 ✅ | Restrict plan agent to read-only subagents | `fix/3-plan-agent-restriction` | #4 ✅ |
| #5 ✅ | Add plan agent task restriction to all templates | `fix/5-plan-agent-task-restriction` | #6 ✅ |
| #8 ✅ | Update CI template triggers and linking rules | `fix/8-ci-triggers-linking` | #8 ✅ |
| #10 ✅ | Comprehensive agent configuration and template fixes | `fix/10-comprehensive-agent-config` | #10 ✅ |

### B — Model Configuration and Workflow Adoption
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| #11 ✅ | Configure agent models and adopt dev→main workflow | `feat/11-configure-models-and-workflow` | #37 ✅ |

### C — Template Quality and Consistency
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| — | Audit all templates for placeholder consistency | `fix/12-template-placeholder-audit` | — |
| — | Add dependabot configuration to templates | `feat/13-dependabot-template` | — |
| — | Improve CI template with label-gating and concurrency | `feat/14-ci-template-improvements` | — |

### D — Documentation and Onboarding
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| — | Update README with filled-in examples | `docs/15-readme-examples` | — |
| — | Add quick-start guide for new projects | `docs/16-quick-start-guide` | — |
| — | Document model selection and free tier options | `docs/17-model-selection-guide` | — |

### E — Workflow Refinement
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| — | Add branch enforcement workflow (like crower) | `feat/18-branch-enforcement` | — |
| — | Improve WORKFLOW_PROMPT.md with real examples | `refactor/19-workflow-prompt-examples` | — |
| — | Add comment milestone automation guidance | `feat/20-comment-milestone-automation` | — |

### F — v1.0 Release Polish
| Issue | Title | Branch | PR |
|-------|-------|--------|----|
| #44 | Harvest `ai-document-platform` workflow patterns into templates | `feat/44-harvest-ai-document-platform` | #45 ✅ |
| — | Final template consistency check | `chore/21-final-consistency-check` | — |
| — | Release v1.0: tag, docs, changelog | `chore/22-release-v1.0` | — |

## Progress

| Milestone | Status |
|-----------|--------|
| A — Foundation and Configuration | ✅ done (issues #1, #3, #5, #8, #10) |
| B — Model Configuration and Workflow Adoption | ✅ done (issues #11, #36, PR #37) |
| C — Template Quality and Consistency | ✅ done — delivered under later issues (#40, #46, #48) |
| D — Documentation and Onboarding | ✅ done — delivered under later issues (#44, #48, #75) |
| E — Workflow Refinement | ✅ done — delivered under later issues (#46, #52, #78) |
| F — v1.0 Release Polish | ✅ done — v1.0 released 2026-10-14 (PR #83) |
