#!/usr/bin/env python3
"""Validate this template library's own invariants.

The library tells agents to keep certain things true — reference files carry no
placeholders, templates keep theirs, every agent has a prompt file, the
secret-file guard denies real secrets. Each of those is documented in AGENTS.md
as a rule but was previously only checked by a human reading a diff.

Run it with `make check`. Standard library only, so it works in CI with no
install step.

Every check returns a list of human-readable failure strings; the exit code is
non-zero if any check produced one.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import shlex
import shutil
import socket
import sys
import os
import glob
import hashlib
import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def extract_active_yaml_block(text: str, marker: str) -> str:
    """Extract uncommented YAML under a top-level marker (e.g. 'jobs:')."""
    lines = []
    in_block = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if not stripped or stripped.startswith('#'):
            continue  # skip comments and blank
        if not in_block and stripped.startswith(marker):
            in_block = True
            continue
        if in_block:
            indent = len(line) - len(line.lstrip(' '))
            if indent == 0 and ':' in stripped and not stripped.startswith('-'):
                # next top-level key started
                break
            lines.append(line)
    return "\n".join(lines)


def top_level_block(text: str, key: str) -> str | None:
    """Return the indented body under a top-level YAML key, or None if absent.

    Used for a workflow's `on:` block, where the indented keys (`pull_request`,
    `push`) are what matter. A plain substring search would also match a `push:`
    that appears inside a job step, so the block is bounded structurally: it
    starts at the key's own line and stops at the next line that begins in
    column zero.
    """
    body: list[str] = []
    collecting = False
    for line in text.splitlines():
        if not collecting:
            if re.match(rf"^{re.escape(key)}\s*$", line):
                collecting = True
            continue
        if line and not line[0].isspace():
            break
        body.append(line)
    if not collecting:
        return None
    return "\n".join(body)

# --------------------------------------------------------------------------
# Facts about this repository's layout. Two tiers on purpose:
#
#   REFERENCE files are this repo's working examples. A project-specific
#   placeholder in one of them is a bug, because a copying agent reads it as
#   the value to use — it would resolve `<backend-directory>` to a directory
#   that does not exist here.
#
#   TEMPLATE files are the copyable versions. A project-specific value
#   hardcoded into one of them is a bug, because every project that copies it
#   inherits the wrong value.
# --------------------------------------------------------------------------

# Project-specific placeholders: the values a copying project MUST substitute.
# Kept as an explicit list rather than a general `<...>` match, because a
# general match also catches the CLI positional placeholders in the workflow
# docs (`gh pr merge <number>`), which are universal command syntax rather than
# values specific to a project. Adding a placeholder to the templates means
# adding it here.
PROJECT_PLACEHOLDERS = {
    "<backend-directory>",
    "<backend-directory>",
    "<frontend-directory>",
    "<frontend-directory>",
    "<env-file-path>",
    "<run-migrations>",
    "<run-dev-command>",
    "<database>",
    "<port>",
    "<package-manager>",
    "<entry-point>",
    "<install-command>",
    "<project-name>",
    "<github-repo-url>",
    "<your-github-username>",
    "<reviewer>",
    "<path-pattern>",
    "<build-command>",
    "<lint-command>",
    "<test-command>",
    "<backend-test-command>",
    "<backend-lint-command>",
    "<frontend-test-command>",
    "<frontend-lint-command>",
    "<frontend-build-command>",
}

# Files that must be free of the placeholders above: the agent-facing config
# and prompts. `.opencode/instructions/**` is deliberately NOT listed — those
# files are cross-project convention docs that are legitimately parameterized
# (they describe `<backend-test-command>` for a project that has a backend), and
# their reference/template pair is held in sync by the heading-parity check
# below instead. The globs are explicit rather than `.opencode/**` so the check
# cannot descend into node_modules.
REFERENCE_GLOBS = ["AGENTS.md", "opencode.json", ".opencode/agents/*.md"]

# Placeholders that MUST survive in a given template. Listed per file rather
# than as a blanket "some placeholder must exist", because a few templates are
# legitimately generic (gitignore, plan/reviewer/visual agents). Making the
# expectation explicit means hardcoding a project path is caught, while a
# deliberately generic file is a conscious choice rather than an oversight.
EXPECTED_TEMPLATE_PLACEHOLDERS = {
    "templates/AGENTS.md.template": [
        "<backend-directory>",
        "<frontend-directory>",
        "<env-file-path>",
        "<run-migrations>",
    ],
    "templates/PROJECT_CONTEXT.md.template": ["<project-name>", "<github-repo-url>", "<backend-directory>", "<frontend-directory>"],
    "templates/README.md.template": ["<project-name>", "<github-repo-url>", "<license>", "<license-name>"],
    "templates/README.pt-BR.md.template": ["<project-name>", "<github-repo-url>", "<license>", "<license-name>"],
    "templates/SECURITY.md.template": ["<github-repo-url>"],
    "templates/opencode.json.template": ["<backend-directory>", "<frontend-directory>"],
    "templates/.github/workflows/ci.yml.template": [
        "<backend-directory>",
        "<frontend-directory>",
        "<entry-point>",
    ],
    "templates/.github/pull_request_template.md.template": ["<test-command>", "<lint-command>"],
    "templates/.github/CODEOWNERS.template": ["<your-github-username>"],
    "templates/.github/ISSUE_TEMPLATE/bug_report.md.template": ["<your-github-username>"],
    "templates/.github/ISSUE_TEMPLATE/feature_request.md.template": ["<your-github-username>"],
    "templates/dependabot.yml.template": ["<backend-directory>", "<frontend-directory>"],
    "templates/Makefile.template": ["<backend-directory>", "<frontend-directory>", "<start-marker>", "<host-port>"],
    "templates/docker-compose.yml.template": ["<project-name>", "<host-port>", "<container-port>", "<version>", "<db-user>", "<db-password>", "<db-name>", "<db-host-port>", "<redis-host-port>"],
    "templates/Dockerfile.template": ["<base-image>", "<install-command>", "<sys-packages>"],
    "templates/.opencode/agents/backend.md.template": ["<backend-directory>"],
    "templates/.opencode/agents/frontend.md.template": ["<frontend-directory>"],
    "templates/.opencode/agents/tester.md.template": ["<backend-directory>", "<frontend-directory>"],
    "templates/.opencode/instructions/testing.md.template": ["<backend-test-command>", "<frontend-test-command>"],
    "templates/.opencode/instructions/workflow.md.template": ["<your-github-username>", "<issue-number>"],
    "templates/.agents/skills/github-workflow/SKILL.md.template": ["<your-github-username>", "<issue-number>", "<pr-number>"],
    "templates/.claude/skills/github-workflow/SKILL.md.template": ["<your-github-username>", "<issue-number>", "<pr-number>"],
    "templates/.github/workflows/ci.node.yml.template": ["<component-directory>"],
    "templates/.github/workflows/ci.go.yml.template": ["<component-directory>"],
    "templates/.github/workflows/ci.python.yml.template": ["<component-directory>"],
    "templates/.github/workflows/ci.flutter.yml.template": ["<component-directory>"],
    "templates/.github/workflows/ci.rust.yml.template": ["<component-directory>"],
    "templates/.github/workflows/ci.mixed.yml.template": ["<backend-directory>", "<frontend-directory>"],
    "templates/.github/workflows/release.go.yml.template": ["<component-directory>"],
    "templates/.github/workflows/release.go-gui.yml.template": ["<component-directory>", "<project-name>"],
    "templates/mise.toml.template": ["<stack-tool>", "<stack-version>"],
    "templates/scripts/dev-entrypoint.sh.template": ["<dev-command>", "<dev-description>", "<start-marker>", "<start-file>"],
    "templates/scripts/dev-up.py.template": ["<start-marker>", "<host-port>"],
    "templates/scripts/dev-sandbox-rc.sh.template": ["<project-name>"],
    "templates/WORKFLOW_PROMPT.dev.md.template": ["<type>", "<issue-number>", "<slug>", "<description>", "<pr-number>"],
    "templates/.github/workflows/branch-gate.yml.template": ["<type>", "<issue-number>", "<slug>"],
    "templates/LICENSE.template": ["<year>", "<copyright-holder>"],
    "templates/LICENSE-MIT.template": ["<year>", "<copyright-holder>"],
    "templates/LICENSE-APACHE.template": ["<year>", "<copyright-holder>"],
    "templates/NOTICE.template": ["<project-name>", "<year>", "<copyright-holder>", "<dependency-name>", "<dependency-url>"],
    "templates/CONTRIBUTING.md.template": ["<project-name>", "<github-repo-url>", "<test-command>"],
    "templates/go/cmd/app-gui/main.go.template": ["<app-name>"],
    "templates/docs/wiki/Verifying-claims.md.template": ["<project-name>", "<github-repo-url>", "<claim>", "<issue-number>"],
}

# Templates that are intentionally project-agnostic. Listing them keeps the
# check honest: a new template with no project-specific placeholders has to be
# declared here. `build` is here despite carrying `<number>` — that is a gh CLI
# positional, not a value specific to a project.
GENERIC_TEMPLATES = {
    "templates/.gitignore.template",
    "templates/CLAUDE.md.template",
    "templates/scripts/agents-pin.py.template",
    "templates/scripts/agents-status.sh.template",
    "templates/.claude/settings.json.template",
    "templates/.gitattributes.template",
    "templates/.opencode/.gitignore",
    "templates/.opencode/agents/build.md.template",
    "templates/.opencode/agents/plan.md.template",
    "templates/.opencode/agents/reviewer.md.template",
    "templates/.opencode/agents/visual.md.template",
    "templates/.opencode/instructions/memory.md.template",
    "templates/archetypes/ai.md",
    "templates/archetypes/api-backend.md",
    "templates/archetypes/cli.md",
    "templates/archetypes/game-multiplayer-text.md",
    "templates/archetypes/game-single-player.md",
    "templates/archetypes/mobile.md",
    "templates/archetypes/web-frontend-only.md",
    "templates/archetypes/web-full.md",
    "templates/components/makefile.component-flutter",
    "templates/components/makefile.component-generic",
    "templates/components/makefile.component-go",
    "templates/components/makefile.component-node",
    "templates/components/makefile.component-python",
    "templates/components/makefile.component-rust",
    "templates/scripts/resolve-gh-token.sh",
    "templates/scripts/dev-up.ps1.template",
    "templates/docker-compose.agent.yml.template",
    "templates/.dockerignore.template",
    "templates/scripts/ensure-sandbox-running.sh.template",
    "templates/scripts/open-in-sandbox.sh.template",
    "templates/scripts/setup-host-tools.sh.template",
    "templates/scripts/screenshots.mjs.template",
    "templates/scripts/add_to_path.sh.template",
    "templates/scripts/add_to_path.ps1.template",
    "templates/docs/screenshots/README.md.template",
    "templates/docs/wiki/README.md.template",
    "templates/docs/wiki/Home.md.template",
    "templates/docs/wiki/_Sidebar.md.template",
}

# A placeholder in a reference file: <lowercase-hyphenated>. Deliberately does
# not match <VAR>, which the docs use for a shell variable name.
PLACEHOLDER_RE = re.compile(r"<[a-z][a-z0-9-]*>")

# Markdown headings, for the parity check. Level 3 and below so a mismatch is a
# real structural difference rather than a retitled heading.
HEADING_RE = re.compile(r"^#{1,3} .+$")

# A line that opens or closes a fenced code block.
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")


def structural_lines(path: Path) -> list[str]:
    """Lines outside fenced code blocks.

    A fenced block's contents are literal, not document structure. `testing.md`
    ships shell comments inside a fence --

        ```bash
        # Backend (when applicable)
        <backend-lint-command>
        ```

    -- and `HEADING_RE` happily matched `# Backend (when applicable)` as an H1.
    The parity check only passed because the reference and the template happened
    to contain the same comments; add one comment to a single file and it reports
    a phantom missing section.

    Only fences are stripped. A bare `# ...` line *outside* a fence is a heading
    by CommonMark, so filtering those out would discard the very headings these
    checks compare. That mistake was made here once: stripping `#` lines made
    both the parity and content checks find zero sections and pass vacuously.
    `_require_sections` now fails loudly instead.
    """
    out: list[str] = []
    in_fence = False
    for line in path.read_text().splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append(line)
    return out


def headings_in(path: Path) -> list[str]:
    """Headings of a document, ignoring fenced code blocks."""
    return [h for h in (line.strip() for line in structural_lines(path)) if HEADING_RE.match(h)]


def _require_sections(path: Path, found: int) -> list[str]:
    """A document that yields no sections means the parsing broke, not that it is fine.

    Without this, any regression in sectioning makes the comparison vacuously
    true: zero sections on both sides always match. A check that cannot fail is
    worse than no check, because it is reported as passing.
    """
    if found:
        return []
    return [
        f"{path.relative_to(ROOT)}: found 0 sections -- section parsing is broken, "
        f"so this check would pass on anything. Fix the parser, do not relax the check."
    ]

# Agent config -> the directory holding that agent's prompt file.
AGENT_CONFIGS = {
    "opencode.json": ".opencode/agents",
    "templates/opencode.json.template": "templates/.opencode/agents",
}

# Instruction doc -> its template counterpart, checked for heading parity.
# A reference file that documents a rule its template omits means every project
# that copies the template gets *less* enforcement than this repo applies to
# itself, which inverts the reference/template relationship.
#
# Derived from disk rather than hardcoded: a hand-maintained map silently skips
# a newly added instruction file, which is exactly how a rule ends up documented
# in the reference and shipped nowhere. The reverse direction — an orphaned
# `.template` with no reference — is covered by
# `instruction pairs are derived and complete`.
def discover_instruction_pairs() -> dict[str, str]:
    pairs: dict[str, str] = {}
    for path in sorted(ROOT.glob(".opencode/instructions/*.md")):
        pairs[path.relative_to(ROOT).as_posix()] = (
            f"templates/.opencode/instructions/{path.stem}.md.template"
        )
    for path in sorted(ROOT.glob(".agents/skills/*/SKILL.md")):
        name = path.parent.name
        pairs[path.relative_to(ROOT).as_posix()] = f"templates/.agents/skills/{name}/SKILL.md.template"
    return pairs


INSTRUCTION_PAIRS = discover_instruction_pairs()

# --------------------------------------------------------------------------
# The secret-file guard, resolved the way OpenCode resolves it.
# --------------------------------------------------------------------------

# Commands that must never be allowed to read a real secrets file.
LEAK_COMMANDS = [
    "cat .env",
    "cat .env.production",
    "cat backend/.env",
    "cat backend/.env.local",
    "cat < .env",
    "less .env",
    "head -5 .env",
    "tail -f .env.local",
    "source .env",
    "grep -rn KEY .env",
    "grep -rn KEY backend/.env",
    "grep -rn KEY backend/.envrc",
    "grep -rn KEY .env.local",
    "cat .envrc",
    "cat backend/.envrc",
    "printenv",
    "printenv SECRET",
    "env",
    "env | grep KEY",
    "docker compose config",
    "docker-compose config",
    "docker --debug compose config",
    "docker inspect backend",
    "docker compose exec app env",
    "docker compose run app env",
    # The multi-file bypass: a bash pattern matches the whole command string, so
    # an `.env.example` allow anywhere in a command allowed the `.env` too —
    # and `.gitignore` has `!.env.example`, so `cp .env .env.example` would have
    # committed real secrets to a tracked file.
    "cat .env .env.example",
    "diff .env.example .env",
    "cp .env .env.example",
    "grep -rn KEY .env .env.example",
    "tar czf out.tgz .env .env.example",
    "cat .env | tee .env.example",
]

# Real secrets files: reading or writing these must be denied outright.
SECRET_PATHS = [
    ".env",
    "backend/.env",
    "backend/.env.local",
    "backend/.env.production",
    ".envrc",
    "backend/.envrc",
]

# Placeholder files: reading them is safe and must stay possible. Note there is
# deliberately no `bash` counterpart — see AGENTS.md, "Enforcement and its
# limits", on why one command naming two paths makes that unsafe.
SAFE_READS = [".env.example", "backend/.env.example"]


def load_config(rel: str):
    """Parse a config, returning None if it is unparseable.

    The JSON check reports the parse error. Returning None here keeps the
    checks that depend on the parse from raising a traceback on top of it —
    a check that dies stops the remaining checks from running, hiding whatever
    else is broken in the same commit.
    """
    try:
        return json.loads((ROOT / rel).read_text())
    except (json.JSONDecodeError, OSError):
        return None


def resolve(rules: dict, value: str):
    """Return the action for `value`. Last matching pattern wins."""
    verdict = None
    for pattern, action in rules.items():
        if fnmatch.fnmatch(value, pattern):
            verdict = action
    return verdict


def merged(global_rules: dict, agent_rules: dict) -> dict:
    """Agent rules take precedence over global ones."""
    return {**global_rules, **agent_rules}


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------


def check_json_parses() -> list[str]:
    """Both shipped configs must be strict JSON: no comments, no trailing commas."""
    failures = []
    for rel in AGENT_CONFIGS:
        try:
            json.loads((ROOT / rel).read_text())
        except json.JSONDecodeError as exc:
            failures.append(f"{rel}: not valid JSON — {exc}")
    return failures


def check_reference_files_are_clean() -> list[str]:
    """Reference files are working examples: no project-specific placeholders.

    A `<backend-directory>` left in root `AGENTS.md` is not cosmetic — a
    copying agent reads it as a value and resolves it to a directory that does
    not exist in this repo.
    """
    failures = []
    for pattern in REFERENCE_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            for lineno, line in enumerate(path.read_text().splitlines(), 1):
                for found in PLACEHOLDER_RE.findall(line):
                    if found in PROJECT_PLACEHOLDERS:
                        rel = path.relative_to(ROOT)
                        failures.append(
                            f"{rel}:{lineno}: project placeholder {found} in a reference file — "
                            f"use this repo's actual value"
                        )
    return failures


def check_instruction_templates_have_parity() -> list[str]:
    """A reference instruction file's template must document the same sections.

    Not cosmetic: `workflow.md` here mandates a linking-conventions table, and a
    template that omits it ships *less* enforcement to every project that
    copies it. Comparing headings catches that class of drift mechanically.
    """
    failures = []
    for reference_rel, template_rel in INSTRUCTION_PAIRS.items():
        reference = ROOT / reference_rel
        template = ROOT / template_rel
        if not reference.exists():
            failures.append(f"{reference_rel}: missing")
            continue
        if not template.exists():
            failures.append(f"{template_rel}: missing counterpart for {reference_rel}")
            continue

        ref_headings = headings_in(reference)
        tpl_headings = headings_in(template)
        failures.extend(_require_sections(reference, len(ref_headings)))
        failures.extend(_require_sections(template, len(tpl_headings)))
        if not ref_headings or not tpl_headings:
            continue
        tpl_set = set(tpl_headings)

        for heading in ref_headings:
            if heading not in tpl_set:
                failures.append(f"{template_rel}: missing section {heading!r} present in {reference_rel}")
        ref_set = set(ref_headings)
        for heading in tpl_headings:
            if heading not in ref_set:
                failures.append(f"{template_rel}: has section {heading!r} that {reference_rel} does not")
    return failures


def _substantive_lines_by_section(path: Path) -> dict[str, int]:
    """Count non-blank, non-comment lines under each heading.

    Blank lines and comment lines are excluded so that reformatting or adding
    explanation cannot disguise a section that was gutted. Comments are excluded
    because a section's *prose* is what ships to a copied project; a template
    padded with comments would pass a raw line count while doing nothing.
    """
    counts: dict[str, int] = {}
    current: str | None = None
    for line in structural_lines(path):
        if HEADING_RE.match(line.strip()):
            current = line.strip()
            counts.setdefault(current, 0)
            continue
        if current is None:
            continue
        if not line.strip():
            continue
        counts[current] += 1
    return counts


# A section may be shorter in the template if the template is more concise, but a
# large drop means content was dropped rather than reworded. 90% leaves headroom
# for legitimate tightening while catching a stub (see #29 for measurements).
CONTENT_PARITY_FLOOR = 0.90

# Agents whose output drives a change, and so are the ones that need a plan
# before they start. `build` edits files; `tester` edits test files and its
# result is what gates a merge; `visual` never edits but its verdict is what a
# human acts on, so an unplanned pass produces findings nobody can use. `plan`
# and `reviewer` are excluded: one produces the plan, the other reviews what
# already exists.
PLAN_FIRST_AGENTS = ("build", "visual", "tester")

# A model id as written in a config or in prose: provider-qualified, and
# specific enough that a prose mention can be checked against the config.
#
# The lookbehind matters: without it this also matches `opencode/progress.md`
# inside a path like `.opencode/progress.md`, which is a filename, not a model.
MODEL_ID_RE = re.compile(r"(?<![./A-Za-z0-9_-])opencode/[A-Za-z0-9._-]+")


def check_instruction_templates_keep_content() -> list[str]:
    """A shared heading must ship comparable content, not just the heading.

    `check_instruction_templates_have_parity` compares headings only, so it
    cannot tell a fully documented section from a one-line stub sharing the same
    heading. That gap is not hypothetical: in #28 a substantive workflow rule was
    added to the reference and the parity check passed identically whether or
    not it had been ported to the template.

    Deliberately NOT applied to `AGENTS.md` / `templates/AGENTS.md.template`.
    Those two describe *different repositories* — root documents this template
    library's layout and validator, the template documents a consuming project's
    layout and test commands. Measured section sizes at the time of writing:

        ## Project Structure        36 -> 4    (11%)
        ## Development Commands       1 -> 0    (0%)
        ### Run All Checks           15 -> 7    (47%)

    A blanket ratio check would fire on exactly the sections that *should*
    differ, which trains people to ignore the check. The instruction files are
    the genuine reference/template pair: the same workflow, differing only in
    placeholder substitutions.
    """
    failures = []
    for reference_rel, template_rel in INSTRUCTION_PAIRS.items():
        reference = ROOT / reference_rel
        template = ROOT / template_rel
        if not reference.exists() or not template.exists():
            continue  # existence is the parity check's job

        ref_counts = _substantive_lines_by_section(reference)
        tpl_counts = _substantive_lines_by_section(template)
        failures.extend(_require_sections(reference, len(ref_counts)))
        failures.extend(_require_sections(template, len(tpl_counts)))
        if not ref_counts or not tpl_counts:
            continue

        for heading, ref_lines in ref_counts.items():
            if ref_lines == 0:
                continue
            tpl_lines = tpl_counts.get(heading)
            if tpl_lines is None:
                continue  # missing heading is the parity check's job
            if tpl_lines < ref_lines * CONTENT_PARITY_FLOOR:
                failures.append(
                    f"{template_rel}: section {heading!r} has {tpl_lines} substantive "
                    f"lines vs {ref_lines} in {reference_rel} "
                    f"({tpl_lines / ref_lines:.0%}, floor {CONTENT_PARITY_FLOOR:.0%}) — "
                    f"ships a stub where the reference documents the rule"
                )
    return failures


def _norm_label(label: str) -> str:
    """Normalise a check label for comparison: case, backticks, punctuation.

    `AGENTS.md` writes ``.opencode/.gitignore`` is not self-ignored` while the
    validator's CHECKS list holds the raw name; both must compare equal.
    """
    lowered = label.lower().replace("`", "")
    return re.sub(r"[^a-z0-9]+", " ", lowered).strip()


def check_agents_md_documents_every_check() -> list[str]:
    """The table explaining the validator must list every check the validator runs.

    `AGENTS.md` promises a table of what `make check` asserts. It was written in
    #23 with 8 rows; #25 added three checks and left the table at 8. For three
    commits the file that exists to explain the validator did not describe the
    validator, and nothing noticed.

    A one-time edit fixes today's staleness and leaves tomorrow's just as
    likely. The defect is that the documentation could drift unchecked, so the
    fix is the check.
    """
    agents_md = ROOT / "AGENTS.md"
    if not agents_md.exists():
        return ["AGENTS.md: missing"]

    rows: list[str] = []
    in_table = False
    for line in agents_md.read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith("| Check |"):
            in_table = True
            continue
        if not in_table:
            continue
        if not stripped.startswith("|"):
            break  # left the table
        if set(stripped) <= set("|-: "):
            continue  # separator row
        cell = stripped.split("|")[1].strip()
        if cell:
            rows.append(cell)

    if not rows:
        return ["AGENTS.md: no `| Check |` table found — the documented check list is unreadable"]

    documented = {_norm_label(r) for r in rows}
    implemented = {_norm_label(name) for name, _ in CHECKS}

    failures = []
    for missing in sorted(implemented - documented):
        failures.append(
            f"AGENTS.md: check table does not document {missing!r} — "
            f"`make check` runs it, but the table that explains it omits it"
        )
    for extra in sorted(documented - implemented):
        failures.append(
            f"AGENTS.md: check table documents {extra!r}, which the validator does not run — "
            f"a check was renamed or removed without updating the table"
        )
    return failures


def check_instruction_templates_share_placeholders() -> list[str]:
    """Reference and template must name each placeholder identically.

    `workflow.md` is both the working example for this repo and the source of
    `workflow.md.template`, so the two should differ only in project-specific
    values -- not in what they call a placeholder. They diverged three ways
    (#31): `<assignee>` against `<your-github-username>` for one concept,
    `<milestone>` against `<milestone-name>` for another, and bare `<number>`
    used for both `gh issue edit` and `gh pr merge`.

    Comparing the *set* of tokens rather than their counts is deliberate: the
    template may legitimately use a token one more time, for a template-only
    hint. Two different tokens for the same job is the defect, not an extra
    mention of a correctly-named one.

    Scoped to the instruction-file pair. `AGENTS.md` and its template
    legitimately differ here -- one holds real values (`felipeinoue0`), the other
    holds placeholders (`<your-github-username>`) -- which is the same
    asymmetry that makes section-size parity inapplicable to that pair (#29).
    Requiring them to match would force a project placeholder into a reference
    file, which `reference files have no project placeholders` forbids.
    """
    failures = []
    for reference_rel, template_rel in INSTRUCTION_PAIRS.items():
        reference = ROOT / reference_rel
        template = ROOT / template_rel
        if not reference.exists() or not template.exists():
            continue  # existence is the parity check's job

        ref_tokens = set(PLACEHOLDER_RE.findall(reference.read_text()))
        tpl_tokens = set(PLACEHOLDER_RE.findall(template.read_text()))

        for only_ref in sorted(ref_tokens - tpl_tokens):
            failures.append(
                f"{reference_rel} uses placeholder {only_ref}, which {template_rel} does not -- "
                f"a copied project would never see the name the reference uses"
            )
        for only_tpl in sorted(tpl_tokens - ref_tokens):
            failures.append(
                f"{template_rel} uses placeholder {only_tpl}, which {reference_rel} does not -- "
                f"the reference is meant to be a working example of what the template ships"
            )
    return failures


# A backticked ALL-CAPS identifier reads as a configuration constant an agent is
# told to go and find -- "set `ASSIGNEE` in your project's AGENTS.md".
CONFIG_POINTER_RE = re.compile(r"`([A-Z][A-Z0-9_]{2,})`")

# Where such a constant is expected to be defined.
CONFIG_DEFINITION_SITES = ["AGENTS.md", "templates/AGENTS.md.template"]


def markdown_list_items(text: str) -> list[tuple[int, str]]:
    """Return (line number, item text) for every markdown list item.

    A list item can wrap over several physical lines, so the item's text is
    joined before it is inspected: a rule that spans two lines is still one
    rule, and a check that looked at one physical line would miss half of it.
    """
    items: list[tuple[int, str]] = []
    start = 0
    current: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if re.match(r"^\s*[-*]\s+", line):
            if current:
                items.append((start, " ".join(current)))
            start = lineno
            current = [line.strip().lstrip("-*").strip()]
        elif current and line.strip() and not line.lstrip().startswith("#"):
            current.append(line.strip())
        elif current:
            items.append((start, " ".join(current)))
            current = []
    if current:
        items.append((start, " ".join(current)))
    return items


def check_agent_prompts_agree_with_the_testing_instruction() -> list[str]:
    """A shipped agent prompt must not forbid what the testing instruction requires.

    `testing.md` draws one line: a third-party production API is never called
    from a test, while a *local* service the project starts itself is how an
    integration suite gets its dependencies, and the instruction says to start
    it. An agent prompt that says "do NOT call real external services from
    tests" forbids both, so the agent reading it has two defensible readings
    and no way to choose — mock the local Postgres, or treat "start them
    before running the full suite" as forbidden.

    The check is deliberately narrow, because a check that compared two prose
    files semantically would be a check nobody could keep green: where a
    prompt tells the agent to mock a service, it has to say which side of the
    line it means.
    """
    failures: list[str] = []

    # A prompt that talks about mocking, or about a service/API that is real,
    # is a prompt that draws a line. It has to say which side of the line it
    # means.
    ambiguous = ("external service", "real service", "live service")
    triggers = ambiguous + ("mock", "real api", "live api")

    def scan_prompts(pattern: str) -> None:
        for path in sorted(glob.glob(str(ROOT / pattern))):
            rel = os.path.relpath(path, ROOT)
            for lineno, item in markdown_list_items(Path(path).read_text()):
                lowered = item.lower()
                if not any(trigger in lowered for trigger in triggers):
                    continue
                if any(term in lowered for term in ambiguous):
                    # "External service" swallows the local one, so naming
                    # only the production side still forbids both.
                    ok = "production" in lowered and "local service" in lowered
                else:
                    ok = "production" in lowered or "local service" in lowered
                if ok:
                    continue
                failures.append(
                    f"{rel}:{lineno}: tells the agent to mock a service without saying which — "
                    f"`testing.md` forbids a third-party production API and requires a LOCAL "
                    f"service the project starts itself to be started for an integration suite; "
                    f"a rule that forbids both leaves the agent with two readings"
                )

    scan_prompts(".opencode/agents/*.md")
    scan_prompts("templates/.opencode/agents/*.md.template")

    # The instruction the prompts point at has to carry the line as well, in
    # the same two terms.
    for rel in (
        ".opencode/instructions/testing.md",
        "templates/.opencode/instructions/testing.md.template",
    ):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        lowered = path.read_text().lower()
        for term in ("production api", "local service"):
            if term not in lowered:
                failures.append(
                    f"{rel}: does not name `{term}` — the agent prompts point at this file for "
                    f"the rule, and a rule that names only one side of the line cannot be "
                    f"agreed with"
                )
    return failures


def check_instruction_config_pointers_resolve() -> list[str]:
    """A constant the instructions tell an agent to look up must actually be defined.

    `workflow.md` said "see `ASSIGNEE` in your project's AGENTS.md". Neither
    AGENTS.md defined it, so the instruction pointed at nothing and an agent
    following it had to guess (#31).

    Any ALL-CAPS backticked token in the instruction files is treated as such a
    pointer, so a future constant gets the same guard without editing this check.
    The token must appear in both AGENTS.md files: the root one, which carries
    real values, and the template, which carries placeholders. Requiring both is
    the point -- a pointer that resolves here and not in a copied project still
    ships broken.
    """
    pointers = set()
    for reference_rel, template_rel in INSTRUCTION_PAIRS.items():
        for rel in (reference_rel, template_rel):
            path = ROOT / rel
            if not path.exists():
                continue
            pointers.update(CONFIG_POINTER_RE.findall(path.read_text()))

    failures = []
    for pointer in sorted(pointers):
        for site in CONFIG_DEFINITION_SITES:
            path = ROOT / site
            if not path.exists():
                failures.append(f"{site}: missing, so `{pointer}` cannot be resolved")
                continue
            if pointer not in path.read_text():
                failures.append(
                    f"{site}: does not define `{pointer}`, which the instruction files tell "
                    f"agents to read from it -- the instruction points at nothing"
                )
    return failures


def check_templates_keep_placeholders() -> list[str]:
    """Templates are copyable: they must keep their project-specific markers."""
    failures = []
    for rel, expected in EXPECTED_TEMPLATE_PLACEHOLDERS.items():
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        text = path.read_text()
        for placeholder in expected:
            if placeholder not in text:
                failures.append(f"{rel}: expected placeholder {placeholder} is missing")

    declared = set(EXPECTED_TEMPLATE_PLACEHOLDERS) | GENERIC_TEMPLATES
    for path in sorted(ROOT.glob("templates/**/*.template")):
        # as_posix, not str: on Windows `relative_to` yields `templates\x.template`,
        # which never matches a declared `templates/x.template` key. CI runs on
        # Linux, so the mismatch only ever surfaced for a developer on Windows.
        rel = path.relative_to(ROOT).as_posix()
        if rel not in declared:
            failures.append(
                f"{rel}: not declared. Add it to EXPECTED_TEMPLATE_PLACEHOLDERS if it is "
                f"parameterized, or to GENERIC_TEMPLATES if it is intentionally project-agnostic."
            )
    return failures


def check_agents_have_prompt_files() -> list[str]:
    """Every agent in a config has a matching prompt file, and no inline prompt.

    Agent instructions live in exactly one place — the markdown file. A `prompt`
    key in the JSON means two sources that drift apart with nothing saying which wins.
    """
    failures = []
    for config_rel, agents_dir in AGENT_CONFIGS.items():
        config = load_config(config_rel)
        if config is None:
            return None  # skipped: the JSON check already reported this
        suffix = ".md.template" if config_rel.endswith(".template") else ".md"
        for name, agent in config.get("agent", {}).items():
            if "prompt" in agent:
                failures.append(f"{config_rel}: agent '{name}' has an inline prompt; keep it in the markdown file")
            prompt_file = ROOT / agents_dir / f"{name}{suffix}"
            if not prompt_file.exists():
                failures.append(f"{config_rel}: agent '{name}' has no prompt file at {prompt_file.relative_to(ROOT)}")
    return failures


def check_secret_guard() -> list[str]:
    """The secret-file guard must deny real secrets for every agent, both configs.

    This is a backstop, not a sandbox — AGENTS.md documents the gaps it cannot
    cover. What it must never do is *allow* something, which is what this asserts.
    """
    failures = []
    for config_rel in AGENT_CONFIGS:
        config = load_config(config_rel)
        if config is None:
            return None  # skipped: the JSON check already reported this
        top = config.get("permission", {})

        for namespace in ("read", "edit"):
            rules = top.get(namespace, {})
            if not rules:
                failures.append(f"{config_rel}: no top-level `{namespace}` guard")
                continue
            for target in SECRET_PATHS:
                if resolve(rules, target) != "deny":
                    failures.append(f"{config_rel}: permission.{namespace} does not deny {target}")
            for target in SAFE_READS:
                if resolve(rules, target) != "allow":
                    verdict = resolve(rules, target)
                    failures.append(f"{config_rel}: permission.{namespace} resolves {verdict!r} for {target}, want 'allow'")

        # An agent that narrows `edit` to a set of globs must not re-open a
        # secrets file. The agent map is merged over the top-level one, so an
        # allow listed after the top-level deny *overrides* it — the same
        # last-match-wins hazard the bash map has.
        edit_top = top.get("edit", {})
        for name, agent in config.get("agent", {}).items():
            agent_edit = agent.get("permission", {}).get("edit")
            if not isinstance(agent_edit, dict) or not agent_edit:
                continue  # no agent-level edit rules; the top-level guard stands
            rules = merged(edit_top, agent_edit)
            for target in SECRET_PATHS:
                if resolve(rules, target) == "allow":
                    failures.append(
                        f"{config_rel}: agent '{name}' edit allows secret {target!r} — "
                        f"its globs override the top-level deny"
                    )
            for target in SAFE_READS:
                if resolve(rules, target) != "allow":
                    failures.append(
                        f"{config_rel}: agent '{name}' edit resolves "
                        f"{resolve(rules, target)!r} for {target}, want 'allow'"
                    )
            keys = list(rules)
            for allow_pat, allow_val in agent_edit.items():
                if allow_val != "allow":
                    continue
                for target in SECRET_PATHS:
                    if not fnmatch.fnmatch(target, allow_pat):
                        continue  # cannot reach a secrets file; nothing to defend
                    later_deny = any(
                        pat != allow_pat
                        and val == "deny"
                        and keys.index(pat) > keys.index(allow_pat)
                        and fnmatch.fnmatch(target, pat)
                        for pat, val in rules.items()
                    )
                    if not later_deny:
                        failures.append(
                            f"{config_rel}: agent '{name}': broad edit allow {allow_pat!r} "
                            f"is the last match for {target!r} — nothing denies it afterwards"
                        )

        bash_top = top.get("bash", {})
        agents = config.get("agent", {})
        if not agents:
            failures.append(f"{config_rel}: no agents defined")
        for name, agent in agents.items():
            agent_rules = agent.get("permission", {}).get("bash", {})
            rules = merged(bash_top, agent_rules)

            for command in LEAK_COMMANDS:
                if resolve(rules, command) == "allow":
                    failures.append(f"{config_rel}: agent '{name}' ALLOWS leak command {command!r}")

            # Ordering invariant. Last-match-wins means a broad allow that can
            # match a leak command must be followed by a deny that also matches
            # it. Checking behaviourally avoids demanding an impossible ordering,
            # since the env denies live in the top-level block and evaluate early.
            keys = list(rules)
            for allow_pat, allow_val in agent_rules.items():
                if allow_val != "allow":
                    continue
                for command in LEAK_COMMANDS:
                    if not fnmatch.fnmatch(command, allow_pat):
                        continue  # cannot reach a secrets file; nothing to defend
                    later_deny = any(
                        pat != allow_pat
                        and val == "deny"
                        and keys.index(pat) > keys.index(allow_pat)
                        and fnmatch.fnmatch(command, pat)
                        for pat, val in rules.items()
                    )
                    if not later_deny:
                        failures.append(
                            f"{config_rel}: agent '{name}': broad allow {allow_pat!r} is the last match "
                            f"for {command!r} — nothing denies it afterwards"
                        )
    return failures


def check_opencode_gitignore_not_self_ignored() -> list[str]:
    """`.opencode/.gitignore` must not list `.gitignore` — that silently un-ships it.

    Git has no way to re-include a file from an ignored directory, so ignoring
    `.gitignore` there means the rule is dropped the moment someone clones.
    Regression guard for the bug that shipped in the first release.
    """
    failures = []
    for rel in [".opencode/.gitignore", "templates/.opencode/.gitignore"]:
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        for lineno, line in enumerate(path.read_text().splitlines(), 1):
            stripped = line.strip()
            if stripped in (".gitignore", "/.gitignore"):
                failures.append(f"{rel}:{lineno}: lists {stripped!r}, which un-ships this file")
    return failures


def check_dependabot_targets_dev() -> list[str]:
    """Dependabot's default target branch is the repo's *default* branch, not `dev`.

    This repo uses a two-tier model where `main` is release-only. Without
    `target-branch: "dev"`, Dependabot opens release PRs straight onto `main`,
    bypassing the integration branch entirely.

    Only the shipped template carries a Dependabot config — this repo does not
    run Dependabot against itself. The file is required, not optional: a check
    that silently skips a missing file reports "ok" when the thing it protects
    is gone.
    """
    failures = []
    rel = "templates/dependabot.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()
    # Split on the ecosystem key and inspect the github-actions block: it needs
    # its own target-branch because each ecosystem entry is configured separately.
    blocks = re.split(r"\n\s*- package-ecosystem:", text)
    checked = False
    for block in blocks:
        if '"github-actions"' not in block:
            continue
        checked = True
        if 'target-branch: "dev"' not in block:
            failures.append(f'{rel}: github-actions ecosystem is missing target-branch: "dev"')
    if not checked:
        failures.append(f"{rel}: no github-actions ecosystem block found")
    return failures


def check_ci_template_paths_match_working_directory() -> list[str]:
    failures = []
    for rel in sorted(glob.glob("templates/.github/workflows/ci*.yml*")):
        path = ROOT / rel
        text = path.read_text()
        active = extract_active_yaml_block(text, "jobs:")
        wd_list = re.findall(r"working-directory:\s*(.+)", active)
        wd_list = [w.strip().strip("'").strip('"') for w in wd_list]
        paths_list = []
        for m in re.finditer(r"paths:\s*\n((?:[ \t]*- .+\n?)*)", text, re.MULTILINE):
            for line in m.group(1).splitlines():
                line = line.strip()
                if line.startswith("-"):
                    paths_list.append(line.lstrip("-").strip().strip("'").strip('"'))
        non_working_dir_entries = {".github/workflows"}
        for p in paths_list:
            if p in non_working_dir_entries:
                continue
            if not any(p == w or p.startswith(w.rstrip("/") + "/") or w.rstrip("/") + "/**" == p for w in wd_list):
                failures.append(f"{rel}: paths entry {p!r} has no corresponding working-directory in an active job")
    return failures


# An install command that resolves dependencies without the lockfile. The
# unlocked form re-resolves and REWRITES the lockfile on the runner, so the
# run tests a dependency set nobody reviewed -- and the run still passes.
# `uv sync --locked` and `npm ci` are the locked forms and are not matched;
# `uv sync` and `npm install` are the unlocked ones.
UNLOCKED_INSTALL_RE = re.compile(
    r"(?<![\w-])(?:uv\s+sync|npm\s+install|pip\s+install|yarn\s+install|pnpm\s+install)"
    r"(?!\s+--(?:locked|frozen))"
)


def check_ci_template_uses_locked_installs() -> list[str]:
    """Every shipped workflow must install from lockfiles.

    A CI run that resolves an unlocked dependency set tests a set nobody
    reviewed. A *release* run is worse: the artifact it publishes is the one
    users download, so an unlocked install ships unreviewed dependencies to
    the public. Release workflows are therefore held to the same rule as CI
    ones, and the ecosystem is read from the filename rather than from an
    exact name, so a `release.<ecosystem>.yml.template` is covered by the same
    rule as its `ci.` sibling.

    The rule has two halves, and the second is the one a presence check
    misses: a step may not *fall back* to the unlocked form.
    `uv sync --locked || uv sync` contains the locked command, so it
    satisfies a presence check and still re-resolves and rewrites the lockfile
    when the two have drifted -- the exact case the locked form exists to fail
    on. The component fragments are held to the same rule: a local
    `make check` that re-resolves dependencies tests a set nobody reviewed
    either.
    """
    failures = []
    for rel in sorted(glob.glob("templates/.github/workflows/*.yml*")):
        path = ROOT / rel
        text = path.read_text()
        active = extract_active_yaml_block(text, "jobs:")
        name = Path(rel).name
        has_npm_ci = "npm ci" in active
        has_uv_locked = "uv sync --locked" in active
        has_pip_sync_locked = "pip-sync --require-hashes" in active or "uv pip sync --locked" in active or "pip-compile --generate-hashes" in active
        has_flutter_pub = "flutter pub get" in active
        if "node" in name or "mixed" in name:
            if not has_npm_ci:
                failures.append(f"{rel}: uses npm but missing `npm ci` (should use locked installs)")
        if "python" in name or "mixed" in name:
            if not (has_uv_locked or has_pip_sync_locked):
                failures.append(f"{rel}: uses python but missing locked installs (uv sync --locked or equivalent)")
        if "flutter" in name:
            if not has_flutter_pub:
                failures.append(f"{rel}: uses flutter but missing `flutter pub get`")
        if "rust" in name:
            if "--locked" not in active:
                failures.append(
                    f"{rel}: uses cargo but no `--locked` — Cargo.lock is the lockfile, "
                    f"and an unlocked run resolves a dependency set nobody reviewed"
                )
        if "go" in name:
            # `go build` resolves modules through `go.sum`, which is the lockfile.
            # `go get` mutates that lockfile on the runner, so the published
            # binary is built from a dependency set that was never committed.
            if re.search(r"(?m)^\s*(?:run:\s*)?go get\b", active):
                failures.append(
                    f"{rel}: runs `go get` — it rewrites go.mod/go.sum on the runner, so the "
                    f"published binary is built from a dependency set nobody committed"
                )
        for line in active.splitlines():
            match = UNLOCKED_INSTALL_RE.search(line)
            if match:
                failures.append(
                    f"{rel}: installs unlocked (`{match.group(0)}`) — the unlocked form "
                    f"re-resolves and rewrites the lockfile on the runner, so the run passes "
                    f"against a dependency set nobody reviewed; use the locked form and let a "
                    f"drifted lockfile fail"
                )

    # The component fragments install too, and a local gate that re-resolves
    # dependencies is the same defect in a different place.
    for path in sorted(glob.glob("templates/components/makefile.component-*")):
        rel = os.path.relpath(path, ROOT)
        recipe = makefile_recipe(Path(path).read_text(), "check")
        if recipe is None:
            continue
        for line in recipe.splitlines():
            match = UNLOCKED_INSTALL_RE.search(line)
            if match:
                failures.append(
                    f"{rel}: installs unlocked (`{match.group(0)}`) — the unlocked form "
                    f"re-resolves and rewrites the lockfile, so the local gate passes against "
                    f"a dependency set nobody reviewed; use the locked form"
                )
    return failures


def check_ci_template_optional_blocks_are_valid() -> list[str]:
    """The CI template's commented-out blocks must stay valid when uncommented.

    `services:` and the Playwright job ship commented out, because enabling
    them unconditionally would break projects that do not need them. The cost is
    that nobody executes those lines — so they rot. A service block that lost a
    key, or an e2e job with a step indentation slip, stays invisible until the
    one person who needs it uncomments it and hits a parse error at 3am.

    So uncomment them here and parse. This needs no YAML library: the check
    extracts the block and asserts its structure textually, which is enough to
    catch the rot (a dropped `options:` health check, a mangled key).
    """
    failures = []
    rel = "templates/.github/workflows/ci.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()

    def block_after(marker: str) -> list[str]:
        """Collect the comment lines that follow an indented `# marker:`."""
        lines = text.splitlines()
        out: list[str] = []
        collecting = False
        for line in lines:
            stripped = line.strip()
            if stripped == marker:
                collecting = True
                continue
            if collecting:
                if not stripped:
                    out.append("")
                    continue
                if stripped.startswith("#"):
                    out.append(stripped.lstrip("#").lstrip())
                    continue
                break
        return out

    services = block_after("# services:")
    if not services:
        failures.append(f"{rel}: no commented `# services:` block found")
    else:
        body = "\n".join(services)
        for key in ("postgres:", "redis:", "image:", "ports:", "options:"):
            if key not in body:
                failures.append(f"{rel}: commented services block is missing {key!r}")
        # A service without a health check races the test suite. That is the
        # single most common cause of "passes locally, flakes in CI".
        if body.count("--health-cmd") < 2:
            failures.append(
                f"{rel}: commented services block has fewer than 2 --health-cmd entries — "
                f"a service without one races the suite that uses it"
            )
        # A `ports:` key with no mapping under it is not a service. Compare the
        # key count to the port count so an emptied block is caught.
        if body.count("ports:") != len(re.findall(r"-\s*\d+:\d+", body)):
            failures.append(
                f"{rel}: commented services block has a `ports:` entry with no port mapping — "
                f"the service would never be reachable from the test job"
            )

    e2e = block_after("# frontend-e2e:")
    if not e2e:
        failures.append(f"{rel}: no commented `# frontend-e2e:` job found")
        return failures

    body = "\n".join(e2e)
    for needle in ("uses: actions/checkout@", "run: npm ci", "working-directory: <frontend-directory>"):
        if needle not in body:
            failures.append(f"{rel}: commented e2e job is missing {needle!r}")

    # Match against the `run:` lines specifically. An earlier version of this
    # check searched the whole block and matched the word `--with-deps` in its
    # own explanatory comment, so dropping the flag from the actual command
    # passed. A check that cannot fail is worse than none.
    run_lines = [line.strip() for line in e2e if line.strip().startswith("run:")]
    runs = "\n".join(run_lines)

    install = next((line for line in run_lines if "playwright install" in line), None)
    if install is None:
        failures.append(f"{rel}: commented e2e job never installs a browser")
    elif "--with-deps" not in install:
        failures.append(
            f"{rel}: commented e2e job installs browsers without --with-deps — "
            f"the download succeeds and every test then fails to launch"
        )

    if "npm run test:e2e" not in runs:
        failures.append(f"{rel}: commented e2e job never runs the suite (`npm run test:e2e`)")

    # Every step that executes a command needs a working-directory. Checking the
    # job as a substring missed this: the job has three such steps, so deleting
    # one leaves the text present and the check passes while that step silently
    # runs from the repo root -- where there is no package.json, or worse, the
    # wrong one.
    #
    # block_after() strips the comment prefix and the leading whitespace, so
    # step keys sit at column 0 and `with:` sub-keys sit beside them. Anchoring
    # at column 0 is therefore what separates a step key from a sub-key -- an
    # earlier version anchored on the YAML indentation and never matched
    # anything, which is worse than having no check at all.
    steps = re.split(r"^- (?:name|uses):", "\n".join(e2e), flags=re.MULTILINE)[1:]
    for step in steps:
        has_run = re.search(r"^run:", step, re.MULTILINE)
        has_wd = re.search(r"^working-directory:", step, re.MULTILINE)
        if has_run and not has_wd:
            name = re.search(r"name:\s*(.+)", step)
            label = name.group(1).strip() if name else "unnamed step"
            failures.append(
                f"{rel}: commented e2e step {label!r} runs a command with no working-directory — "
                f"it would execute from the repo root"
            )
    return failures




def check_no_devcontainer_artifacts() -> list[str]:
    failures: list[str] = []
    devcontainer_path = Path("templates/.devcontainer")
    if devcontainer_path.exists():
        failures.append("templates/.devcontainer/ still exists — delete it")
    for root, _, files in os.walk("templates"):
        for fn in files:
            try:
                p = os.path.join(root, fn)
                if os.path.isfile(p) and not fn.endswith((".png", ".jpg", ".jpeg", ".svg", ".ico")):
                    with open(p, encoding="utf-8", errors="ignore") as fh:
                        if "devcontainer" in fh.read().lower():
                            failures.append(f"{p} still references devcontainer")
                            break
            except Exception:
                pass
    return failures


def check_compose_forwards_both_tokens() -> list[str]:
    failures: list[str] = []
    p = Path("templates/docker-compose.yml.template")
    if not p.exists():
        failures.append("templates/docker-compose.yml.template missing")
        return failures
    text = p.read_text()
    if "GH_TOKEN=${GH_TOKEN:-}" not in text:
        failures.append("compose template missing GH_TOKEN forwarding")
    if "GITHUB_TOKEN=${GITHUB_TOKEN:-}" not in text:
        failures.append("compose template missing GITHUB_TOKEN forwarding")
    return failures


def check_compose_optional_blocks_are_valid() -> list[str]:
    """The compose template's commented-out infra must stay valid when uncommented.

    Postgres and Redis ship commented out, because enabling them unconditionally
    would break the projects that need neither -- and most do not. The cost is
    that nobody executes those lines, so they rot: an image tag that stops
    existing, a health check dropped, a nested key left one space short of its
    parent. It surfaces only for the one person who needs the service, at the
    moment they uncomment it.

    Same reasoning as the CI template's optional blocks, so the same textual
    approach: extract each commented block and assert its structure. No YAML
    library is needed, and none is available -- CI installs nothing.
    """
    failures: list[str] = []
    rel = "templates/docker-compose.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()

    def block_after(marker: str) -> list[str]:
        """Collect the comment lines that follow a `# marker:` line."""
        out: list[str] = []
        collecting = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped == marker:
                collecting = True
                continue
            if not collecting:
                continue
            if not stripped:
                out.append("")
                continue
            if stripped.startswith("#"):
                out.append(stripped)
                continue
            break
        return out

    for name in ("db", "redis"):
        block = block_after(f"# {name}:")
        if not block:
            failures.append(f"{rel}: no commented `#{name}:` service block found")
            continue
        body = "\n".join(block)
        if "image:" not in body:
            failures.append(f"{rel}: commented {name} service has no `image:`")
        # A dependency with no health check races whatever waits on it: compose
        # reports the container as started before the database accepts queries,
        # and the first migration fails for a reason that looks like a bug.
        if "healthcheck:" not in body:
            failures.append(
                f"{rel}: commented {name} service has no `healthcheck:` — "
                f"a dependency without one races the container that depends on it"
            )
        for key in ("test:", "interval:", "timeout:", "retries:"):
            if key not in body:
                failures.append(f"{rel}: commented {name} healthcheck is missing {key!r}")
        if "ports:" not in body:
            failures.append(f"{rel}: commented {name} service has no `ports:` entry")

    # The named volume the db service mounts has to be declared, or the service
    # starts on an anonymous volume and the data is gone with the container.
    # The top-level `volumes:` block is live (the agents' state volumes), so
    # pgdata ships there as a commented entry, ready to uncomment.
    volumes = _top_level_block(text, "volumes")
    if volumes is None:
        failures.append(f"{rel}: no top-level `volumes:` block found")
    elif not any(re.fullmatch(r"#\s*pgdata:", line.strip()) for line in volumes):
        failures.append(
            f"{rel}: the volumes block does not carry a commented `pgdata:` — "
            f"the db service mounts it, and an undeclared named volume is dropped"
        )
    return failures


def _top_level_block(text: str, key: str) -> list[str] | None:
    """The lines under a top-level YAML key, up to the next top-level key."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.rstrip() == f"{key}:"), None)
    if start is None:
        return None
    block: list[str] = []
    for line in lines[start + 1:]:
        if line and not line[0].isspace() and not line.startswith("#"):
            break
        block.append(line)
    return block


def check_dockerfile_args_in_scope() -> list[str]:
    """A Dockerfile ARG must be declared where the instruction that uses it lives.

    An ARG declared before the first FROM is in scope *only* for the FROM lines
    themselves — every instruction after FROM expands it empty. The dev-sandbox
    template shipped `ARG GH_CLI_VERSION` before FROM, so `${GH_CLI_VERSION}` in
    the RUN step was nothing, the gh download URL became
    `/download//gh__linux_amd64.tar.gz`, and the build 404'd at a step no static
    lint or CI run executes (#57). `TARGETARCH` survived only because the RUN
    falls back to `uname`; `GH_CLI_VERSION` had no fallback.

    The fix is a one-line re-declaration after FROM, so this asserts that every
    ARG named before the first FROM is named again after it — making the
    empty-expansion footgun visible at `make check` time instead of at first
    build on a docker-capable host.
    """
    failures: list[str] = []
    rel = "templates/Dockerfile.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    lines = path.read_text().splitlines()
    from_idx = next(
        (i for i, line in enumerate(lines) if line.lstrip().upper().startswith("FROM ")),
        None,
    )
    if from_idx is None:
        return [f"{rel}: no FROM line — cannot determine where ARGs are in scope"]

    before = "\n".join(lines[:from_idx])
    after = "\n".join(lines[from_idx + 1:])
    for match in re.finditer(r"^ARG\s+([A-Za-z_][A-Za-z0-9_]*)", before, re.M):
        name = match.group(1)
        if not re.search(rf"^ARG\s+{name}\b", after, re.M):
            failures.append(
                f"{rel}: ARG {name} is declared only before FROM — it expands empty "
                f"in every instruction after FROM; re-declare it after FROM (with its default)"
            )
    return failures


def check_compose_build_args_reach_dockerfile() -> list[str]:
    """Every build arg the compose template passes must be declared in the Dockerfile.

    The compose template passes HOST_UID/HOST_GID as build args so the image can
    bake a passwd entry and home matching the host user — a `user:` override on
    a uid with no account makes interactive shells greet the user with
    "I have no name!" with no rc files loaded (#59). The arg travelling in one
    file and being ignored in the other fails *nothing* at build time; the
    defect surfaces only in the first interactive shell on a docker-capable
    host, which no CI here runs. So the compose `args:` block is parsed and each
    key must be declared `ARG <name>` in the Dockerfile template.
    """
    failures: list[str] = []
    compose_rel = "templates/docker-compose.yml.template"
    dockerfile_rel = "templates/Dockerfile.template"
    compose_path = ROOT / compose_rel
    dockerfile_path = ROOT / dockerfile_rel
    if not compose_path.exists() or not dockerfile_path.exists():
        return [f"{compose_rel} or {dockerfile_rel}: missing"]

    compose_lines = compose_path.read_text().splitlines()
    args_keys: list[str] = []
    for idx, line in enumerate(compose_lines):
        stripped = line.lstrip()
        if not stripped.startswith("args:"):
            continue
        indent = len(line) - len(stripped)
        for sibling in compose_lines[idx + 1:]:
            sibling_indent = len(sibling) - len(sibling.lstrip())
            if not sibling.strip() or sibling_indent <= indent:
                break
            args_keys.append(sibling.split(":", 1)[0].strip())
        break

    if not args_keys:
        return [f"{compose_rel}: no build `args:` block found — the Dockerfile "
                f"cannot receive anything matches its expectations"]

    dockerfile = dockerfile_path.read_text()
    for name in args_keys:
        if not re.search(rf"^ARG\s+{name}\b", dockerfile, re.M):
            failures.append(
                f"{compose_rel} passes build arg {name!r} but {dockerfile_rel} never "
                f"declares it — the value is silently dropped and the image bakes "
                f"no account for the runtime user"
            )
    return failures


def check_compose_template_host_port_is_overridable() -> list[str]:
    """The compose template's published host port must be overridable per project.

    Two dev sandboxes that both publish the same host port cannot run at once:
    the second container fails to program its port mapping, and can be left
    running with *no network attachment at all*. With no network, Docker falls
    back to copying the host's `/etc/resolv.conf` into the container — on a host
    using systemd-resolved that is `127.0.0.53`, which is dead inside the
    container netns — so every DNS lookup fails and the in-container agent
    cannot reach the model API (the opencode TUI retries "Unable to connect"
    forever).

    A literal host port in the template is copied verbatim into every project,
    so the collision is baked in with nothing to notice it: the first sandbox
    starts fine, and the failure only appears when a second one runs. The
    template must therefore map the host side through an env override that falls
    back to the `<host-port>` placeholder a copying project substitutes, e.g.
    `${HOST_PORT:-<host-port>}:<container-port>`, so each project can pick a
    distinct port.
    """
    rel = "templates/docker-compose.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]
    text = path.read_text()
    pattern = re.compile(r"\$\{[A-Z][A-Z0-9_]*:-<host-port>\}\s*:\s*<container-port>")
    if not pattern.search(text):
        return [
            f"{rel}: the dev service's published host port is not overridable — "
            f"expected `${{HOST_PORT:-<host-port>}}:<container-port>`. A hardcoded "
            f"host port collides when two dev sandboxes run, and the second "
            f"container can be left with no network, killing DNS inside it."
        ]
    return []


def check_no_literal_github_token_in_shipped_files() -> list[str]:
    failures: list[str] = []
    for root, _, files in os.walk("templates"):
        for fn in files:
            try:
                p = os.path.join(root, fn)
                if os.path.isfile(p) and fn.endswith((".yml", ".yaml", ".json", ".sh", ".md", ".env", ".template", ".txt")):
                    with open(p, encoding="utf-8", errors="ignore") as fh:
                        t = fh.read()
                        if re.search(r'GH_TOKEN\s*=\s*[A-Za-z0-9_\-]{30,}', t):
                            failures.append(f"{p} contains literal GH_TOKEN value")
                        if re.search(r'GITHUB_TOKEN\s*=\s*[A-Za-z0-9_\-]{30,}', t):
                            failures.append(f"{p} contains literal GITHUB_TOKEN value")
            except Exception:
                pass
    return failures



def _assigned_models(config_path: Path) -> dict[str, str]:
    """Map agent name -> model id for every agent that names a model."""
    config = json.loads(config_path.read_text())
    out: dict[str, str] = {}
    for name, cfg in config.get("agent", {}).items():
        model = cfg.get("model")
        if model:
            out[name] = model
    return out


def check_documented_models_are_assigned() -> list[str]:
    """A model id written in prose must be one the paired config actually assigns.

    `AGENTS.md` restates the model ids so a reader learns what runs on what
    without opening the JSON. That restatement is a copy, and an unverified copy
    is worse than none: an id that no config assigns reads as authoritative and
    spawns nothing, and it fails at spawn rather than at config load, so the
    error surfaces as an agent that will not start.

    Both files are checked against their own config, so a consumer copying
    `templates/` gets the same guarantee for the example ids it ships.
    """
    failures: list[str] = []
    for doc_rel, config_rel in (
        ("AGENTS.md", "opencode.json"),
        ("templates/AGENTS.md.template", "templates/opencode.json.template"),
    ):
        doc = ROOT / doc_rel
        config_path = ROOT / config_rel
        if not doc.exists() or not config_path.exists():
            failures.append(f"{doc_rel} or {config_rel}: missing")
            continue

        assigned = set(_assigned_models(config_path).values())
        named = set(MODEL_ID_RE.findall(doc.read_text()))

        if not named:
            failures.append(
                f"{doc_rel}: names no model ids, so the prose cannot be checked "
                f"against {config_rel} — either document the assignment or drop the claim"
            )
            continue

        for model in sorted(named - assigned):
            failures.append(
                f"{doc_rel}: names model {model!r}, which {config_rel} assigns to no agent — "
                f"the prose documents an id that does nothing"
            )
    return failures


def check_reference_and_template_agree_on_models() -> list[str]:
    """Root and template configs must assign the same model to the same agent.

    This library's whole pattern is that `templates/` mirrors the root reference
    files. Every other mirrored artefact is checked for drift -- instruction
    sections, their content, their placeholders -- but the model assignments are
    the one mirrored fact with nothing comparing them. A consumer copies the
    template believing it is the configuration this repo validated, and gets a
    different model for the same agent with no indication.

    Only agents defined in both are compared: the template legitimately ships
    extra agents (`visual`, `backend`, `frontend`) that this repo does not run.
    """
    failures: list[str] = []
    reference = _assigned_models(ROOT / "opencode.json")
    template = _assigned_models(ROOT / "templates/opencode.json.template")

    for agent in sorted(set(reference) & set(template)):
        if reference[agent] != template[agent]:
            failures.append(
                f"agent {agent!r}: reference assigns {reference[agent]!r} but "
                f"templates/opencode.json.template assigns {template[agent]!r} — "
                f"the template is the configuration consumers copy, so it must "
                f"match the reference this repo validates"
            )
    return failures


def check_plan_first_rule_reaches_writing_agents() -> list[str]:
    """The plan-before-building rule must be stated in the agents that build.

    `plan.md` forbids spawning `build`, which keeps a read-only agent read-only.
    That is the enforcement in one direction only: nothing tells `build` that a
    plan is a precondition for editing, so a vague request goes straight to
    open files. The rule lives only in a convention section an agent may not
    read, which is not the same as the rule being in front of the agent that
    would break it.

    Presence is what is checkable -- nothing at runtime can prove an agent read
    a plan -- so this asserts the rule is stated in the prompts, and the table
    says that plainly rather than implying behaviour is guaranteed.
    """
    failures: list[str] = []
    for agent in PLAN_FIRST_AGENTS:
        for rel in (
            f".opencode/agents/{agent}.md",
            f"templates/.opencode/agents/{agent}.md.template",
        ):
            path = ROOT / rel
            if not path.exists():
                # Not every writing agent ships in both tiers -- `visual` is
                # template-only. A configured agent that is *missing* its prompt
                # is a different defect, and `check_agents_have_prompt_files`
                # already fails on it.
                continue
            if "## Plan first" not in path.read_text():
                failures.append(
                    f"{rel}: no `## Plan first` section — this agent changes files "
                    f"and the prompt never tells it that a plan comes first"
                )
    return failures


def check_release_merge_preserves_dev() -> list[str]:
    """A release merge must neither delete `dev` nor push to it.

    `gh pr merge --delete-branch` on a release PR deletes the integration branch
    from the remote — breaking anything that targets it (Dependabot with
    `target-branch: dev`, any automation that fetches `origin/dev`, every future
    PR's base). And a squash merge leaves `dev` and `main` diverged, which is
    what used to justify a `main` → `dev` back-merge: a direct push that
    bypasses branch protection. The release now merges with a merge commit, so
    `dev` is an ancestor and there is nothing to bring back. A direct push to
    `dev` in the instructions is the defect this check exists to catch.
    """
    failures: list[str] = []
    for rel in (
        ".opencode/instructions/workflow.md",
        "templates/.opencode/instructions/workflow.md.template",
    ):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        text = path.read_text()
        if "Never add `--delete-branch` to a release merge" not in text:
            failures.append(
                f"{rel}: no warning against `--delete-branch` on a release merge — "
                f"the habit deletes the integration branch"
            )
        if "gh pr merge <pr-number> --merge" not in text:
            failures.append(
                f"{rel}: the release merge is not a merge commit — a squash leaves "
                f"`dev` and `main` diverged and invites the back-merge bypass"
            )
        if "git push origin dev" in text:
            failures.append(
                f"{rel}: instructs a direct push to `dev` — that bypasses branch "
                f"protection, and a step that needs a bypass is a bug in the step"
            )
        if "No back-merge" not in text:
            failures.append(
                f"{rel}: no statement that a back-merge is unnecessary — without it, "
                f"the reader reintroduces the push"
            )
        if "git ls-remote --heads origin dev" not in text:
            failures.append(f"{rel}: no check that the dev branch survived the release")
    return failures


def check_ci_claims_document_skipped() -> list[str]:
    """Every shipped CI reference must say that a skipped run is not a pass.

    A triggered run whose jobs were all gated out, or a `paths:` filter the
    change never touches, verifies nothing yet reads as green. That trap is only
    avoidable while the guidance is present, so it is stated in `AGENTS.md` and
    its template and echoed in each workflow template a consumer copies.
    """
    failures: list[str] = []
    # The workflow templates are globbed, not listed. A hardcoded list is exactly
    # how a *new* CI variant escapes the rule that it must carry the warning --
    # nobody executes a list, so it rots. The fixed documents stay named.
    targets = [
        "AGENTS.md",
        "templates/AGENTS.md.template",
        "templates/WORKFLOW_PROMPT.dev.md.template",
    ] + [str(p.relative_to(ROOT)) for p in sorted(ROOT.glob("templates/.github/workflows/*.yml*"))]
    for rel in targets:
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        if "Skipped is not passed" not in path.read_text():
            failures.append(
                f"{rel}: does not state that a skipped run is not a passed run"
            )
    return failures


def check_skills_ship_in_both_tiers() -> list[str]:
    """A skill in one tier must have its counterpart in the other.

    `AGENTS.md` names a `github-workflow` skill as available. The reference under
    `.agents/skills/` is this repo's working example; the `.template` is what a
    consumer copies. Either alone is a defect: reference-only means the skill is
    advertised but never shipped, template-only means a copyable file nothing
    here validates. The reverse direction is checked too, so a stray template
    cannot ship without a reference.
    """
    failures: list[str] = []
    reference = {p.parent.name for p in ROOT.glob(".agents/skills/*/SKILL.md")}
    template = {p.parent.name for p in ROOT.glob("templates/.agents/skills/*/SKILL.md.template")}
    if not reference and not template:
        return [
            "no skills found under .agents/skills/ or templates/.agents/skills/ — "
            "skill discovery is broken, so this check would pass on anything"
        ]
    for name in sorted(reference - template):
        failures.append(
            f".agents/skills/{name}/SKILL.md: no template at "
            f"templates/.agents/skills/{name}/SKILL.md.template — the skill is "
            f"advertised but never shipped to a copied project"
        )
    for name in sorted(template - reference):
        failures.append(
            f"templates/.agents/skills/{name}/SKILL.md.template: no reference at "
            f".agents/skills/{name}/SKILL.md — a copyable skill nothing here validates"
        )
    return failures


def check_skills_reach_every_agent() -> list[str]:
    """Every skill must sit where each agent looks for it, as identical copies.

    The agents read skills from different folders: Codex from `.agents/skills/`,
    Claude Code from `.claude/skills/`, and opencode from `.claude/skills/` as
    well as its own. `.agents/skills/` is the canonical copy and
    `.claude/skills/` a byte-identical mirror, in both tiers. A skill missing
    from one folder is a skill one agent never loads; two copies that differ
    give two agents different instructions under the same name. Copies, not
    symlinks: a symlink is a plain text file on a Windows checkout.
    """
    failures: list[str] = []
    for canonical, mirror in ((".agents/skills", ".claude/skills"),
                              ("templates/.agents/skills", "templates/.claude/skills")):
        source = {p.relative_to(ROOT / canonical).as_posix(): p
                  for p in (ROOT / canonical).rglob("*") if p.is_file()}
        copy = {p.relative_to(ROOT / mirror).as_posix(): p
                for p in (ROOT / mirror).rglob("*") if p.is_file()}
        if not source:
            failures.append(f"{canonical}/: no skills — skill discovery is broken, so this check would pass on anything")
            continue
        for rel in sorted(source.keys() - copy.keys()):
            failures.append(f"{mirror}/{rel}: missing — Claude Code and opencode never load the skill in {canonical}/{rel}")
        for rel in sorted(copy.keys() - source.keys()):
            failures.append(f"{mirror}/{rel}: no canonical copy at {canonical}/{rel} — Codex never loads it")
        for rel in sorted(source.keys() & copy.keys()):
            if source[rel].read_bytes() != copy[rel].read_bytes():
                failures.append(
                    f"{mirror}/{rel}: differs from {canonical}/{rel} — edit the canonical copy and "
                    f"copy it over, or two agents follow different instructions under one name"
                )
        if (ROOT / canonical).is_symlink() or (ROOT / mirror).is_symlink():
            failures.append(f"{mirror}: a symlink — it is a plain text file on a Windows checkout; ship a copy")
    stale = sorted(p.as_posix() for p in ROOT.glob("**/.opencode/skills/*") if "node_modules" not in p.parts)
    for path in stale:
        failures.append(f"{path}: skills moved to .agents/skills (mirrored in .claude/skills) — a skill here is opencode-only")
    return failures


def check_memory_directory_is_gitignored() -> list[str]:
    """`.opencode/memory/` is local-only and must be ignored in both tiers.

    It holds per-machine session state with no place in version control. Root
    forgetting the rule commits this repo's session notes; a template forgetting
    it means every copied project commits its own. Guard both.
    """
    failures: list[str] = []
    for rel in (".gitignore", "templates/.gitignore.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        if ".opencode/memory/" not in path.read_text():
            failures.append(f"{rel}: does not ignore `.opencode/memory/`")
    return failures


AGENT_NAMES = ("opencode", "claude", "codex")
AGENT_VERSION_ARGS = ("OPENCODE_VERSION", "CLAUDE_CODE_VERSION", "CODEX_VERSION")


def check_agents_have_an_upgrade_path() -> list[str]:
    """Every agent must have a scripted, visible way to see and change its version.

    The sandbox installs the agents in the image at pinned versions, so an
    upgrade is a bump of a Dockerfile ARG plus `make dev-build`. That only works
    while the pins are real versions: an unpinned (`latest`) ARG makes the
    version whatever the layer cache happened to hold, and two developers on one
    project silently run different agents. `make agents-version` is how a
    developer sees what the sandbox runs, so it must exist and be listed by
    `make help`.

    This repository runs its agents on the host (it has no sandbox), so its own
    Makefile carries `agents-upgrade` too — each agent's own self-update command.
    """
    failures: list[str] = []
    for rel, targets in (
        ("Makefile", ("agents-version", "agents-upgrade")),
        ("templates/Makefile.template", ("agents-version",)),
    ):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        text = path.read_text()
        for target in targets:
            if not re.search(rf"^{target}:", text, re.M):
                failures.append(f"{rel}: no `{target}:` target — the agents' versions have no scripted path")
            elif not re.search(rf"^{target}:.*## ", text, re.M):
                failures.append(f"{rel}: `{target}` has no `##` help comment, so `make help` hides it")

    rel = "templates/Dockerfile.template"
    path = ROOT / rel
    if not path.exists():
        return failures + [f"{rel}: missing"]
    text = path.read_text()
    for arg in AGENT_VERSION_ARGS:
        match = re.search(rf"^ARG {arg}=(\S+)\s*$", text, re.M)
        if not match:
            failures.append(f"{rel}: no `ARG {arg}=<version>` — the agent's version is not pinned")
        elif not re.fullmatch(r"v?\d+\.\d+\.\d+", match.group(1)):
            failures.append(
                f"{rel}: `{arg}={match.group(1)}` is not a version — an unpinned agent is "
                f"whatever the layer cache held, so two developers run different agents"
            )
        elif "${" + arg + "}" not in text:
            failures.append(f"{rel}: `{arg}` is declared but no installer uses it")
    return failures


def _strip_ansi(text: str) -> str:
    """Remove ANSI SGR escape sequences (the help recipe colours its output)."""
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def check_make_help_lists_target_names() -> list[str]:
    """`make help` must still name the targets in a project that includes a file.

    The shipped help recipe greps `$(MAKEFILE_LIST)`. That variable holds every
    makefile make has read, and grep prefixes each matching line with the file
    it came from — so a project whose Makefile includes another file
    (`-include .env .env.local` is the ordinary way to load local config) prints
    the file name where the target name should be, for every target. eznit's
    help output listed no target names at all; the projects that do not include
    another file never saw it, which is why it shipped.

    The check runs the shipped recipe instead of reading it: a source-level
    assertion would be satisfied by a comment that mentions the right
    function, and the whole point is what the user sees.
    """
    if shutil.which("make") is None:
        return None  # nothing to run the recipe with; the caller reports a skip

    failures: list[str] = []
    for rel in ("Makefile", "templates/Makefile.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue

        # Placeholders are not valid make syntax in every position, and this
        # check is about the help recipe, not about the template's variables.
        body = re.sub(r"<[a-zA-Z0-9_-]+>", "placeholder", path.read_text())

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            # An included file is what breaks the bare $(MAKEFILE_LIST).
            (work / "extra.mk").write_text("dummy:\n\t@true\n")
            (work / "Makefile").write_text(body + "\n-include extra.mk\n")
            try:
                proc = subprocess.run(
                    ["make", "-s", "help"],
                    cwd=work,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
            except (OSError, subprocess.SubprocessError) as exc:
                failures.append(f"{rel}: could not run `make help`: {exc}")
                continue

        if proc.returncode != 0:
            failures.append(
                f"{rel}: `make help` failed in a makefile that includes another file "
                f"(exit {proc.returncode}): {proc.stderr.strip()[:200]}"
            )
            continue

        listed = [
            line.split()[0]
            for line in _strip_ansi(proc.stdout).splitlines()
            if line.split()
        ]
        if "agents-version" not in listed:
            failures.append(
                f"{rel}: `make help` does not list the target names — the first column holds "
                f"{sorted(set(listed))[:4]!r} (expected `agents-version` among them). "
                f"An included file makes $(MAKEFILE_LIST) hold more than one makefile, "
                f"and grep then prefixes each match with the file it came from"
            )
    return failures


def check_launcher_starts_a_configurable_service_list() -> list[str]:
    """The dev-up launcher must start the services the project names, in one place.

    The shipped launcher passed a single hardcoded service name to every
    `compose up` call — and those calls live in four different functions (the
    foreground start, the background start, and the two reconcile paths). A
    project whose compose file also carries its application stack (the
    database, the migration job) has to edit all four; miss one and the
    background path brings up half the stack, and the failure surfaces as a
    connection error rather than as a missing service.

    The check drives the launcher with a fake `docker` and reads the services
    it asks for, so it asserts what the launcher does rather than how it is
    written.
    """
    if os.name == "nt" or not hasattr(os, "getuid"):
        return None  # the launcher is POSIX-only in this respect
    if os.getuid() == 0:
        return None  # the launcher refuses to run as root, so it cannot be driven as root

    launcher = ROOT / "templates/scripts/dev-up.py.template"
    if not launcher.exists():
        return ["templates/scripts/dev-up.py.template: missing"]

    source = launcher.read_text()

    # (a) Every `up` call reads the list. Reading the source here is the point:
    #     the four call sites are the property, and a call site that still names
    #     a single service is exactly the defect.
    up_calls = re.findall(r"run_compose\([^)]*\"up\"[^)]*\)", source, re.S)
    if not up_calls:
        return ["templates/scripts/dev-up.py.template: no `compose up` call found — the check cannot see what it starts"]
    for call in up_calls:
        if "DEV_SERVICES" not in call:
            return [
                "templates/scripts/dev-up.py.template: a `compose up` call does not use the "
                f"service list — {call.strip()[:120]!r}. A project with more than one service "
                "would have to edit every call site, and a missed one starts half the stack"
            ]
        if re.search(r"\bDEV_SERVICE\b(?!S)", call):
            return [
                "templates/scripts/dev-up.py.template: a `compose up` call names the single "
                f"service instead of the list — {call.strip()[:120]!r}"
            ]

    # (b) The list is real: name a second service and the launcher asks for it.
    patched, count = re.subn(
        r"^DEV_SERVICES\s*=\s*\[.*\]\s*$",
        'DEV_SERVICES = ["dev", "db"]',
        source,
        flags=re.M,
    )
    if count != 1:
        return [
            "templates/scripts/dev-up.py.template: expected exactly one `DEV_SERVICES = [...]` "
            "line — a project names the services it starts in one place"
        ]

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "scripts" / "dev-up.py").write_text(patched)

        bindir = work / "bin"
        bindir.mkdir()
        record = work / "docker-argv.txt"
        fake_docker = bindir / "docker"
        fake_docker.write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$*" >> "{record}"\n'
            "exit 0\n"
        )
        fake_docker.chmod(0o755)

        env = {"PATH": str(bindir), "HOME": str(work)}
        try:
            proc = subprocess.run(
                [sys.executable, "scripts/dev-up.py", "dev-up"],
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return [f"templates/scripts/dev-up.py.template: could not run the launcher: {exc}"]

        if proc.returncode != 0:
            return [
                "templates/scripts/dev-up.py.template: the launcher failed against a fake "
                f"docker (exit {proc.returncode}): {proc.stderr.strip()[:200]}"
            ]
        if not record.exists():
            return ["templates/scripts/dev-up.py.template: the launcher never invoked docker"]

        started: set[str] = set()
        for line in record.read_text().splitlines():
            argv = shlex.split(line)
            if "up" not in argv:
                continue
            rest = argv[argv.index("up") + 1:]
            started.update(a for a in rest if not a.startswith("-"))

    if "db" not in started:
        return [
            "templates/scripts/dev-up.py.template: the launcher did not start the services it "
            f"names — it asked compose for {sorted(started)!r}, expected `db` among them. "
            "A project that adds a service to the list must have it started"
        ]
    return []


def _dockerignore_excludes(patterns: list[str], path: str) -> bool:
    """Apply dockerignore patterns to a path. The last matching pattern wins.

    A pattern naming a directory excludes everything under it, a leading `!`
    re-includes, and a bare name matches at any depth — the rules Docker
    applies. The shipped patterns are simple, so this is a small matcher
    rather than a full implementation.
    """
    excluded = False
    for raw in patterns:
        pattern = raw.strip()
        if not pattern or pattern.startswith("#"):
            continue
        negated = pattern.startswith("!")
        if negated:
            pattern = pattern[1:]
        pattern = pattern.rstrip("/")
        if not pattern:
            continue
        matched = (
            fnmatch.fnmatch(path, pattern)
            or fnmatch.fnmatch(path, pattern + "/*")
            or path.startswith(pattern + "/")
            or fnmatch.fnmatch(os.path.basename(path), pattern)
        )
        if matched:
            excluded = not negated
    return excluded


def check_dockerignore_keeps_credentials_out() -> list[str]:
    """The build context must not carry the project's local credentials.

    The workspace is bind-mounted at runtime, so the sandbox never needs the
    local configuration — but the whole workspace is handed to the Docker
    daemon as the build context, and a project that adds one line
    (`COPY . .`) puts a `.env` into an image layer, where deleting the file
    afterwards does not remove it: a layer is immutable. The shipped
    `.gitignore` already excludes the same files; the build context excluded
    neither.

    The check applies the shipped patterns instead of grepping for a literal,
    so a pattern that excludes nothing (a typo, a leading slash) cannot pass.
    """
    path = ROOT / "templates/.dockerignore.template"
    if not path.exists():
        return ["templates/.dockerignore.template: missing"]

    patterns = path.read_text().splitlines()
    failures: list[str] = []

    for candidate in (".env", ".env.local", ".envrc"):
        if not _dockerignore_excludes(patterns, candidate):
            failures.append(
                f"templates/.dockerignore.template: `{candidate}` is not excluded from the build "
                "context — a local credential handed to the Docker daemon is a credential in "
                "the builder's cache, and one `COPY . .` puts it in an image layer for good"
            )

    # The two shipped ignore lists must agree about what is local. The
    # template cannot know a project's own secret layout, but it can promise
    # that the conventional names are handled the same way in both.
    gitignore = ROOT / "templates/.gitignore.template"
    if gitignore.exists():
        git_patterns = gitignore.read_text().splitlines()
        for candidate in (".env", ".envrc"):
            if _dockerignore_excludes(git_patterns, candidate) and not _dockerignore_excludes(
                patterns, candidate
            ):
                failures.append(
                    f"templates/.dockerignore.template: `{candidate}` is excluded from version "
                    "control but not from the build context — the two shipped ignore lists "
                    "disagree about what is local"
                )

    for source in ("main.go", "src/app.ts", "Makefile", "scripts/dev-entrypoint.sh"):
        if _dockerignore_excludes(patterns, source):
            failures.append(
                f"templates/.dockerignore.template: `{source}` is excluded from the build "
                "context — the ignore list must not swallow the source"
            )
    return failures


def check_screenshot_harness_ships() -> list[str]:
    """Every project must be able to regenerate its README screenshots.

    Of the four projects built from these templates, two shipped a screenshot
    tour whose capture recipe lived only in gitignored session memory and /tmp
    scripts — lost the moment the sandbox reset. The harness must therefore ship
    in the template, wired to a Make target, and keep its fail-loud guard (a
    blank or error-state capture is never a usable image). A gutted harness that
    silently writes empty PNGs is worse than none, because the failure is
    invisible.
    """
    failures: list[str] = []

    harness = ROOT / "templates/scripts/screenshots.mjs.template"
    if not harness.exists():
        failures.append("templates/scripts/screenshots.mjs.template: missing")
    else:
        text = harness.read_text()
        if "SCREENSHOTS_DIR" not in text:
            failures.append("templates/scripts/screenshots.mjs.template: no SCREENSHOTS_DIR override")
        if "REFUSED to write" not in text:
            failures.append(
                "templates/scripts/screenshots.mjs.template: no fail-loud guard — "
                "a harness that writes blank/error-state captures silently is worse than none"
            )

    docs = ROOT / "templates/docs/screenshots/README.md.template"
    if not docs.exists():
        failures.append("templates/docs/screenshots/README.md.template: missing regeneration guide")

    makefile = ROOT / "templates/Makefile.template"
    if not makefile.exists():
        failures.append("templates/Makefile.template: missing")
    elif not re.search(r"^screenshots:.*## ", makefile.read_text(), re.M):
        failures.append(
            "templates/Makefile.template: no `screenshots` target with a `##` help comment — "
            "the harness ships but nothing runs it"
        )
    return failures


def check_documented_archetypes_match_shipped() -> list[str]:
    """The archetype list in README.md and AGENTS.md must match the shipped files.

    The list had drifted to "(web-full, api-only, minimal)" while the directory
    held eight differently-named files — one name that does not exist and three
    that do, omitted. Nothing compared the two, so the drift was silent. The same
    comparison keeps GENERIC_TEMPLATES honest: a stale path there declares an
    archetype that is not shipped and skips one that is.
    """
    failures: list[str] = []
    shipped = sorted(p.stem for p in (ROOT / "templates/archetypes").glob("*.md"))
    if not shipped:
        return ["templates/archetypes/: no archetype files found"]

    for doc in ("README.md", "AGENTS.md"):
        path = ROOT / doc
        if not path.exists():
            failures.append(f"{doc}: missing")
            continue
        match = re.search(r"archetypes[^\n(]*\(([^)]*)\)", path.read_text())
        if not match:
            failures.append(f"{doc}: no `archetypes (...)` list to check — the shipped set is undocumented")
            continue
        listed = sorted(part.strip() for part in match.group(1).split(",") if part.strip())
        if listed != shipped:
            missing = sorted(set(shipped) - set(listed))
            extra = sorted(set(listed) - set(shipped))
            failures.append(
                f"{doc}: archetype list does not match templates/archetypes/ "
                f"(missing: {missing or 'none'}; not shipped: {extra or 'none'})"
            )

    declared = {p for p in GENERIC_TEMPLATES if "/archetypes/" in p}
    expected = {f"templates/archetypes/{name}.md" for name in shipped}
    if declared != expected:
        failures.append(
            f"GENERIC_TEMPLATES: archetype entries do not match the shipped files "
            f"(missing: {sorted(expected - declared) or 'none'}; stale: {sorted(declared - expected) or 'none'})"
        )
    return failures


README_REQUIRED_SECTIONS = [
    "About",
    "How to use",
    "Screenshots",
    "Architecture",
    "Repository",
    "How to develop",
    "Tech stack",
    "License",
]


def _slugify_heading(text: str) -> str:
    """Approximate GitHub's heading anchor slug: lowercase, drop punctuation,
    spaces to hyphens. GitHub does not strip leading emoji/punctuation."""
    lowered = text.lower()
    kept = re.sub(r"[^\w\s-]", "", lowered, flags=re.UNICODE)
    return re.sub(r"\s+", "-", kept).strip("-")


def check_readme_template_is_reader_first() -> list[str]:
    """The README template must exist, lead with the reader, and keep a valid TOC.

    The four completed projects drifted: section names differed, one shipped a
    TOC that did not match its headings (dead anchors), one had no repository
    link at all, and only two had a literal end-user "How to use". A template is
    the cheapest place to fix all four at once — but only if the shape it ships
    is checkable. HTML-commented optional sections are ignored so a project can
    keep or drop them without tripping the check.
    """
    path = ROOT / "templates/README.md.template"
    if not path.exists():
        return ["templates/README.md.template: missing"]

    text = re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.DOTALL)

    headings: list[str] = []
    toc_targets: list[str] = []
    in_fence = False
    in_toc = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            title = heading.group(1)
            headings.append(title)
            in_toc = title.strip().lower() == "table of contents"
            continue
        if in_toc:
            link = re.match(r"\s*-\s*\[[^\]]+\]\(#([a-z0-9-]+)\)", line)
            if link:
                toc_targets.append(link.group(1))

    failures: list[str] = []
    for section in README_REQUIRED_SECTIONS:
        if section not in headings:
            failures.append(
                f"templates/README.md.template: missing `## {section}` — the reader-first "
                f"structure every project should start from"
            )

    heading_slugs = {_slugify_heading(h) for h in headings}
    for target in toc_targets:
        if target not in heading_slugs:
            failures.append(
                f"templates/README.md.template: Table of contents links to #{target}, "
                f"which is not a heading — a dead anchor"
            )
    for section in README_REQUIRED_SECTIONS:
        if _slugify_heading(section) not in toc_targets:
            failures.append(f"templates/README.md.template: `## {section}` is missing from the Table of contents")

    heading_norms = [_slugify_heading(h) for h in headings]
    try:
        use_idx = heading_norms.index(_slugify_heading("How to use"))
        dev_idx = heading_norms.index(_slugify_heading("How to develop"))
        if use_idx > dev_idx:
            failures.append(
                "templates/README.md.template: `How to develop` precedes `How to use` — "
                "the README must read for the user before the developer"
            )
    except ValueError:
        pass

    if "<github-repo-url>" not in path.read_text():
        failures.append("templates/README.md.template: no `<github-repo-url>` placeholder — the repository link is mandatory")
    return failures


def nested_block(text: str, key: str) -> str | None:
    """Return the body under an indented YAML key, or None if absent.

    Used to read a workflow's `push:` block from inside its `on:` block. The
    body ends at the first line indented no deeper than the key itself, so a
    sibling trigger (`workflow_dispatch:`) is not swallowed.
    """
    body: list[str] = []
    collecting = False
    base_indent = 0
    for line in text.splitlines():
        if not collecting:
            match = re.match(rf"^(\s+){re.escape(key)}\s*:?\s*$", line)
            if match:
                collecting = True
                base_indent = len(match.group(1))
            continue
        if line.strip() and (len(line) - len(line.lstrip(" "))) <= base_indent:
            break
        body.append(line)
    if not collecting:
        return None
    return "\n".join(body)


def check_shipped_workflows_trigger_by_class() -> list[str]:
    """Shipped workflows trigger by class: CI on release PRs, release on tags only.

    This repo's model is release-only: feature branches are gated by local
    `make check`, and the CI workflows run on a `dev` → `main` PR. A template
    that also triggers on `push:` looks identical in a diff and quietly spends
    CI minutes on every branch of every project that copies it — the run is
    real, so nothing reads as broken.

    A *release* workflow is the one legitimate exception: it must fire when a
    `v*` tag is pushed, because that is what publishes the binaries. A *branch
    gate* is the other: it checks a pull request's branches, so it fires on
    pull requests and nowhere else. Three classes therefore have three
    different rules, decided by filename:

      - `ci*.yml*`       → `pull_request:` targeting `main`, plus `workflow_dispatch:`,
                           and **never** any `push:` trigger.
      - `release*.yml*`  → `push:` scoped to `tags:` (`v*`), plus `workflow_dispatch:`,
                           and **never** a branch push or a `pull_request:` trigger.
      - `branch-gate*`   → `pull_request:` targeting `dev` and `main`, **never** a
                           `push:` trigger, and **never** `workflow_dispatch:` —
                           a manual run has no pull request, so it has no head or
                           base branch to check and the job fails for a reason
                           that has nothing to do with the author's work.

    The class is read from the filename, so a workflow cannot opt itself into
    the looser rule by being renamed — and a release workflow that grew a
    `branches:` filter under `push:` would publish on every commit, which is
    the exact failure the CI rule exists to prevent.

    The `on:` block is read structurally, because a substring search would also
    match a `push:` inside a job step.
    """
    failures: list[str] = []
    files = sorted(glob.glob("templates/.github/workflows/*.yml*"))
    if not files:
        return ["templates/.github/workflows/: no workflow templates found — this check would pass on anything"]
    for rel in files:
        name = Path(rel).name
        is_release = name.startswith("release")
        is_gate = name.startswith("branch-gate")
        on_block = top_level_block((ROOT / rel).read_text(), "on:")
        if on_block is None:
            failures.append(f"{rel}: no top-level `on:` trigger block")
            continue

        has_push = bool(re.search(r"(?m)^\s+push:", on_block))
        has_pull_request = bool(re.search(r"(?m)^\s+pull_request:", on_block))
        has_dispatch = bool(re.search(r"(?m)^\s+workflow_dispatch:", on_block))

        if is_release:
            if not has_push:
                failures.append(
                    f"{rel}: no `push:` trigger — a release workflow must fire on the `v*` tag "
                    f"that publishes the binaries"
                )
            else:
                push_block = nested_block(on_block, "push:") or ""
                if not re.search(r"(?m)^\s+tags:", push_block):
                    failures.append(
                        f"{rel}: `push:` has no `tags:` filter — a release workflow that also "
                        f"fires on branch pushes publishes on every commit"
                    )
                if re.search(r"(?m)^\s+branches:", push_block):
                    failures.append(
                        f"{rel}: `push:` has a `branches:` filter — the release workflow must "
                        f"fire on tags only, never on a branch push"
                    )
                if not re.search(r"v\*", push_block):
                    failures.append(
                        f"{rel}: `push: tags:` does not match a `v*` pattern — the tag that "
                        f"publishes a release has to be the one the release process creates"
                    )
            if has_pull_request:
                failures.append(
                    f"{rel}: has a `pull_request:` trigger — a release workflow publishes "
                    f"binaries, and a PR is not a publish event"
                )
        elif is_gate:
            if has_push:
                failures.append(
                    f"{rel}: triggers on `push:` — the gate checks a pull request's head "
                    f"branch against its base branch, and a push has no base branch"
                )
            if not has_pull_request:
                failures.append(
                    f"{rel}: no `pull_request:` trigger — the gate exists to check a pull "
                    f"request's head branch"
                )
            else:
                for branch in ("dev", "main"):
                    if not re.search(rf"(?m)^\s+branches:.*\b{branch}\b", on_block):
                        failures.append(
                            f"{rel}: `pull_request:` does not target `{branch}` — the gate "
                            f"would never see a pull request to it"
                        )
            if has_dispatch:
                failures.append(
                    f"{rel}: has a `workflow_dispatch:` trigger — a manual run has no pull "
                    f"request, so there is no head or base branch to check, and the job "
                    f"fails for a reason that has nothing to do with the author's work"
                )
        else:
            if has_push:
                failures.append(
                    f"{rel}: triggers on `push:` — CI is release-only here, so a push trigger "
                    f"runs it on every feature branch instead of only on the PR to main"
                )
            if not has_pull_request:
                failures.append(f"{rel}: no `pull_request:` trigger — CI must run on the release PR to `main`")
            elif not re.search(r"(?m)^\s+branches:\s*\[?\s*main\b", on_block):
                failures.append(
                    f"{rel}: `pull_request:` does not target `branches: [main]` — "
                    f"CI would run on feature PRs too"
                )

        if not has_dispatch and not is_gate:
            failures.append(
                f"{rel}: no `workflow_dispatch:` trigger — the run could not be started by hand"
            )
    return failures


def check_shipped_workflows_declare_permissions() -> list[str]:
    """Every shipped workflow must declare a top-level `permissions:` block.

    Without one, a job runs with the repository's default token permissions,
    which are broader than these jobs need: a step that runs dependency or
    third-party code inherits write access nothing asked for. GitHub does not
    require the declaration, so nothing fails when it is dropped.
    """
    failures: list[str] = []
    files = sorted(glob.glob("templates/.github/workflows/*.yml*"))
    if not files:
        return ["templates/.github/workflows/: no workflow templates found — this check would pass on anything"]
    for rel in files:
        if not re.search(r"(?m)^permissions:", (ROOT / rel).read_text()):
            failures.append(
                f"{rel}: no top-level `permissions:` block — the workflow inherits the default "
                f"token instead of declaring the least privilege its jobs need"
            )
    return failures


def check_env_files_are_gitignored() -> list[str]:
    """Secrets files must be ignored in both tiers, and the example re-included.

    A committed `.env` is the one mistake git does not let you take back: the
    value stays in history after the file is deleted. The example file must stay
    re-included — without `!.env.example`, the `.env.*` rule would ignore it too,
    and the placeholder a project is meant to start from would silently stop
    being tracked.
    """
    failures: list[str] = []
    for rel in (".gitignore", "templates/.gitignore.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        lines = {line.strip() for line in path.read_text().splitlines()}
        for pattern in (".env", ".env.*", ".envrc"):
            if pattern not in lines:
                failures.append(f"{rel}: does not ignore `{pattern}` — a real secret file would be committed")
        if "!.env.example" not in lines:
            failures.append(
                f"{rel}: does not re-include `!.env.example` — the `.env.*` rule would ignore the "
                f"placeholder file a project is meant to copy"
            )
    return failures


def check_instruction_pairs_are_complete() -> list[str]:
    """Every reference instruction must pair, and no template may be orphaned.

    `INSTRUCTION_PAIRS` is derived from disk, so the reference → template
    direction is covered automatically and a missing counterpart is reported by
    the parity check. This check covers the other direction: a `.template` with
    no reference is a copyable file nothing here validates, and it would ship
    unchanged to every project that copies it. It fails loud when no instruction
    files exist at all, so a broken glob cannot make it pass on anything.
    """
    failures: list[str] = []
    if not INSTRUCTION_PAIRS:
        return [
            "no instruction or skill files found under .opencode/ — discovery is broken, "
            "so the parity checks would pass on anything"
        ]
    for path in sorted(ROOT.glob("templates/.opencode/instructions/*.md.template")):
        name = path.name[: -len(".md.template")]
        reference = f".opencode/instructions/{name}.md"
        if not (ROOT / reference).exists():
            failures.append(
                f"{path.relative_to(ROOT).as_posix()}: no reference at {reference} — "
                f"a copyable instruction nothing here validates"
            )
    return failures


# Directory names that only ever hold generated output, and file suffixes that
# are compiled/packaging by-products rather than source.
ARTIFACT_DIRS = {
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "dist",
    "dist-ssr",
}
ARTIFACT_SUFFIXES = (".pyc", ".pyo")


def check_no_tracked_build_artifacts() -> list[str]:
    """Generated build output must not be committed.

    This repo shipped exactly this bug once (#34): `scripts/__pycache__` was
    tracked, so bytecode made it into every clone and nothing failed. Ignore
    rules stop the ordinary case but not `git add -f`, so this inspects the
    tracked file list directly. It needs `git`; when that is unavailable the
    check reports `skip` (returns None) rather than pretending to have run — a
    scan that did not execute must not read as a pass.
    """
    try:
        result = subprocess.run(
            ["git", "ls-files"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None

    failures: list[str] = []
    for rel in result.stdout.splitlines():
        if not rel:
            continue
        parts = rel.split("/")
        bad_dir = next(
            (p for p in parts[:-1] if p in ARTIFACT_DIRS or p.endswith(".egg-info")),
            None,
        )
        bad_suffix = next((s for s in ARTIFACT_SUFFIXES if parts[-1].endswith(s)), None)
        if bad_dir or bad_suffix:
            reason = f"`{bad_dir}/`" if bad_dir else f"`{bad_suffix}`"
            failures.append(
                f"{rel}: tracked build artifact ({reason}) — generated output belongs in a "
                f"`.gitignore`, not the repository; `git add -f` is what defeats the ignore rule"
            )
    return failures


# --------------------------------------------------------------------------
# Cross-platform dev sandbox (#91)
#
# The templates shipped a POSIX-only developer experience: `make dev-up` ran
# `id -u` and gated on `test -x ~/.opencode/bin/opencode`, which fails on native
# Windows (and `make` there does not run under a POSIX shell at all), and the
# host-only bind mounts lived in the base compose file, where a missing source
# is fatal on Windows. The result was a sandbox that only ran on the author's
# Linux host. The checks below pin the three-layer fix so it cannot silently
# regress: the pattern was ported from ai-document-platform (#760-#766).
# --------------------------------------------------------------------------

AGENT_MOUNT_MARKERS = ("docker.sock", ".opencode", ".config/gh", ".gitconfig")

# Host paths that hold an agent's binary, config or login. None of them is
# mounted into the sandbox: the agents are installed in the image and keep their
# logins in named volumes.
HOST_AGENT_PATHS = (
    ".opencode", ".config/opencode", ".local/share/opencode",
    ".claude", ".codex", ".local/bin/claude", ".local/share/claude",
)

# Each agent's state directory inside the sandbox — the named volumes that keep
# its login across container re-creates.
AGENT_STATE_DIRS = {
    "opencode": "/home/devuser/.local/share/opencode",
    "claude": "/home/devuser/.claude",
    "codex": "/home/devuser/.codex",
}

# Credential variables an agent would read from the environment. The sandbox
# never passes one through compose: each agent asks for its login itself.
AGENT_KEY_VARIABLES = (
    "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "CODEX_API_KEY",
    "OPENCODE_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN",
)

CRLF_GUARD_TAG = "# crlf-guard"
ENTRYPOINT_PROTECTED_LINE = "set -euo pipefail"

# The runtime user's home inside the sandbox. Everything under it that the
# container has to write to has to be owned by that user.
RUNTIME_HOME = "/home/devuser"

# A bind mount of a host path into a *system* path is the host's business: the
# runtime user only executes what lands there (the agent binary), and the
# content belongs to the host. The directory that holds it is the base image's,
# and that is correct.
SYSTEM_MOUNT_PREFIXES = ("/usr/local/", "/usr/bin/", "/opt/")


def _dev_service_block(text: str) -> list[str]:
    """The lines of the `dev:` service in a compose file.

    Scoped, because a compose file holds more than one service and each has
    its own image: the `db` service mounts into the Postgres image's paths, and
    the dev image has no business containing them.
    """
    lines = text.splitlines()
    out: list[str] = []
    collecting = False
    base_indent = 0
    for line in lines:
        stripped = line.strip()
        if not collecting:
            if stripped == "dev:":
                collecting = True
                base_indent = len(line) - len(line.lstrip())
            continue
        if stripped:
            indent = len(line) - len(line.lstrip())
            is_comment = stripped.startswith("#")
            # A service header ends the dev service — commented ones too. The
            # optional `db:`/`redis:` blocks below the dev service belong to
            # their own images, and their mount points are not the dev image's
            # business.
            is_service_header = bool(
                re.fullmatch(r"#\s*[A-Za-z0-9_-]+:\s*", stripped)
            )
            if is_service_header and indent <= base_indent:
                break
            if not is_comment and indent <= base_indent:
                break
        out.append(line)
    return out


def _mount_entries(text: str) -> list[tuple[str, str]]:
    """Every `(source, destination)` mount in a compose file's dev service.

    The commented optional blocks count: nobody executes a commented line, so a
    mount that only exists there is a mount nobody has ever seen work.
    """
    entries: list[tuple[str, str]] = []
    for line in _dev_service_block(text):
        candidate = line.strip()
        if candidate.startswith("#"):
            candidate = candidate.lstrip("#").strip()
        if not candidate.startswith("-"):
            continue
        item = candidate[1:].strip().strip('"').strip("'")
        if not item or " " in item:
            continue
        # The destination is the path after the last colon that starts with "/".
        match = re.search(r":(/[^:\s]+)(?::[a-zA-Z]+)*\s*$", item)
        if not match:
            continue
        destination = match.group(1)
        source = item[: match.start()].strip()
        if not source:
            continue
        entries.append((source, destination))
    return entries


def _dockerfile_created_dirs(text: str) -> set[str]:
    """Every path the Dockerfile creates with `mkdir -p`."""
    # Join the line continuations first: the block is written across lines.
    joined = re.sub(r"\\\n\s*", " ", text)
    created: set[str] = set()
    for match in re.finditer(r"mkdir\s+(?:-\w+\s+)*(-p\s+)?([^\n;&|]+)", joined):
        args = match.group(2).split()
        for arg in args:
            if arg.startswith("/"):
                created.add(arg.rstrip("/"))
    return created


def _dockerfile_owned_dirs(text: str) -> set[str]:
    """Every path the Dockerfile chowns to the runtime user."""
    joined = re.sub(r"\\\n\s*", " ", text)
    owned: set[str] = set()
    for match in re.finditer(r"chown\s+(?:-[A-Za-z]+\s+)*([0-9${}\w:-]+)\s+([^\n;&|]+)", joined):
        uid = match.group(1)
        if "HOST_UID" not in uid:
            continue
        for arg in match.group(2).split():
            if arg.startswith("/"):
                owned.add(arg.rstrip("/"))
    return owned


def _is_owned_by_runtime_user(path: str, owned: set[str]) -> bool:
    """True when `path`, or a directory holding it, is chowned to the runtime user."""
    candidates = {path}
    parts = path.strip("/").split("/")
    for index in range(1, len(parts) + 1):
        candidates.add("/" + "/".join(parts[:index]))
    return bool(candidates & owned)


def check_mount_points_belong_to_the_runtime_user() -> list[str]:
    """Every mount destination must exist in the image, owned by the runtime user.

    Docker creates the destination of a bind mount or a volume when the image
    does not already contain it, and it creates that path as **root**. The
    container then runs as `${HOST_UID}`, so it cannot write what Docker just
    made for it.

    The failures are silent in the way that matters most. The container reports
    `Up`, the entrypoint prints its "sleeping indefinitely" banner, and the
    error only appears when the agent or the build touches the directory:

      - the agent dies on its first run with
        `Error: EACCES: permission denied, mkdir '/home/devuser/.cache/opencode'`;
      - the build fails with `mkdir /go/pkg/mod/cache: permission denied` —
        the gate cannot run, so nothing is verified.

    Both were live in the three sandboxes that adopted this library: they
    shipped with the sandbox never run on a host with Docker.

    The rule this pins: a **named volume** must have its path in the image (the
    volume inherits the image's ownership, and a path the image lacks becomes a
    root-owned volume), and a **bind mount inside the runtime user's home** must
    have its parent directory in the image (a parent Docker has to create is a
    root-owned parent, which makes the whole subtree unwritable).
    """
    failures: list[str] = []
    dockerfile_rel = "templates/Dockerfile.template"
    dockerfile = ROOT / dockerfile_rel
    if not dockerfile.exists():
        return [f"{dockerfile_rel}: missing"]

    created = _dockerfile_created_dirs(dockerfile.read_text())
    owned = _dockerfile_owned_dirs(dockerfile.read_text())

    for rel in ("templates/docker-compose.yml.template", "templates/docker-compose.agent.yml.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        for source, destination in _mount_entries(path.read_text()):
            if destination == "/workspace" or destination.startswith("/workspace/"):
                # The repository itself, or a path inside it (the `.env` mask):
                # the host owns those files, and the image must not pretend
                # otherwise. The entry points create such targets on the host.
                continue
            is_named_volume = "/" not in source and "$" not in source
            if not is_named_volume and destination.startswith(SYSTEM_MOUNT_PREFIXES):
                # A host file mounted into a system path: the runtime user only
                # executes it, and the base image owns the directory.
                continue

            if is_named_volume:
                required = destination
                why = (
                    "the volume inherits the image's ownership, and a path the "
                    "image lacks becomes a root-owned volume"
                )
            else:
                required = destination.rsplit("/", 1)[0] or "/"
                why = (
                    "the parent directory is created by Docker as root when the "
                    "image does not contain it, which makes the whole subtree "
                    "unwritable for the runtime user"
                )

            if required not in created:
                failures.append(
                    f"{dockerfile_rel}: does not create `{required}` — {why}. "
                    f"(`{rel}` mounts `{destination}`)"
                )
                continue
            if not _is_owned_by_runtime_user(required, owned):
                failures.append(
                    f"{dockerfile_rel}: does not chown `{required}` to "
                    "$HOST_UID:$HOST_GID — the runtime user is not the "
                    f"owner, so it cannot write there. (`{rel}` mounts "
                    f"`{destination}`)"
                )
    return failures


def check_base_compose_runs_on_any_os() -> list[str]:
    """`docker compose up` must work on this file alone, on every OS.

    Three properties make that true, and each is cheap to lose:

      * every host-derived variable has an inline default, so nothing must be
        exported before `docker compose up`;
      * the entrypoint is invoked through `/bin/bash`, because a Windows
        checkout does not preserve the executable bit through a bind mount;
      * no host-only mount is present, because Compose treats a missing
        bind-mount source as fatal on Windows.
    """
    failures: list[str] = []
    rel = "templates/docker-compose.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()

    # Scoped to the build args and the user line. A whole-file substring search
    # would be satisfied by an unrelated occurrence elsewhere — the `environment`
    # block repeats `HOST_UID=${HOST_UID:-1000}` — so removing the build-arg
    # default would slip through while the file still "contains" the string.
    build_args = "\n".join(
        line for line in text.splitlines()
        if "HOST_UID:" in line or "HOST_GID:" in line
    )
    for var in ("HOST_UID: ${HOST_UID:-1000}", "HOST_GID: ${HOST_GID:-1000}"):
        if var not in build_args:
            failures.append(
                f"{rel}: build args do not default {var.split(':')[0]} inline — "
                f"`docker compose up` would require the user to export it first, "
                f"so it fails on a fresh clone"
            )

    if 'user: "${HOST_UID:-1000}:${HOST_GID:-1000}"' not in text:
        failures.append(
            f"{rel}: dev service does not default its user to host identity "
            f'(`user: "${{HOST_UID:-1000}}:${{HOST_GID:-1000}}"`)'
        )

    if not re.search(r'command:\s*\[\s*"/bin/bash"', text):
        failures.append(
            f"{rel}: entrypoint is not invoked through /bin/bash — a Windows "
            f"checkout loses the executable bit through the bind mount"
        )

    for marker in AGENT_MOUNT_MARKERS:
        if any(
            marker in line and not line.lstrip().startswith("#")
            for line in text.splitlines()
        ):
            failures.append(
                f"{rel}: contains host-only agent mount marker `{marker}` — a "
                f"missing bind-mount source is fatal on Windows; it belongs in "
                f"docker-compose.agent.yml.template"
            )
    return failures


def check_agent_overlay_carries_host_mounts() -> list[str]:
    """The host-only mounts must exist in the overlay — and no agent may come from the host.

    Splitting them out of the base file only works if the overlay actually
    supplies every one: the base file is what a bare `docker compose up` reads,
    and the overlay is what the developer entry points merge. A mount that
    vanishes from both is an agent that silently starts without credentials.

    The overlay must NOT bring an agent in from the host. A host binary mounted
    into the Linux container only executes when the host is Linux, which is what
    made the agent unavailable on macOS and Windows; and a host agent config or
    login mounted in shares the host's credentials with every project. The agents
    are installed in the image and keep their logins in volumes instead.
    """
    failures: list[str] = []
    rel = "templates/docker-compose.agent.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing — the in-container agent has no mount source"]

    text = path.read_text()
    for marker in (".config/gh", ".gitconfig"):
        if marker not in text:
            failures.append(f"{rel}: does not mount `{marker}`")
    for source, destination in _mount_entries(text):
        if destination.startswith(SYSTEM_MOUNT_PREFIXES) or any(
            agent_path in source for agent_path in HOST_AGENT_PATHS
        ):
            failures.append(
                f"{rel}: mounts `{source}` from the host — the agents and their logins "
                f"live in the image and in volumes, so they run on every host OS and "
                f"never share the host's credentials"
            )
    return failures


def check_cross_platform_launcher_ships() -> list[str]:
    """Native Windows needs a launcher that is not the Makefile.

    `make` on Windows runs under cmd.exe/PowerShell, so the POSIX Makefile
    cannot serve it. The Python launcher must reproduce the same targets and
    merge the same compose files; which agents it offers is checked by
    `check_every_agent_has_a_plain_and_auto_target`.
    """
    failures: list[str] = []
    launcher = ROOT / "templates/scripts/dev-up.py.template"
    wrapper = ROOT / "templates/scripts/dev-up.ps1.template"

    if not launcher.exists():
        failures.append("templates/scripts/dev-up.py.template: missing")
    else:
        text = launcher.read_text()
        for token in ("docker-compose.agent.yml", "HOST_UID", "host_uid"):
            if token not in text:
                failures.append(f"templates/scripts/dev-up.py.template: missing `{token}`")

    if not wrapper.exists():
        failures.append("templates/scripts/dev-up.ps1.template: missing")
    elif "dev-up.py" not in wrapper.read_text():
        failures.append("templates/scripts/dev-up.ps1.template: does not reference dev-up.py")
    return failures


def check_line_endings_are_pinned() -> list[str]:
    """LF everywhere, plus a guard that survives a stale CRLF checkout.

    `.gitattributes` only applies when git *writes* a file, so a working tree
    materialised before it existed keeps CRLF while `git status` stays clean.
    The bind-mounted scripts are parsed by bash inside the Linux container, so
    the entrypoint needs its own detection on top of the attribute — and that
    guard must precede the `set -euo pipefail` it protects, be marked line by
    line with the tag, and be preceded by nothing but comments (a blank line in
    a CRLF copy is a bare `\\r` command that prints noise before the guard runs).
    """
    failures: list[str] = []

    for rel in (".gitattributes", "templates/.gitattributes.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing — line endings are unpinned")
        elif "text=auto eol=lf" not in path.read_text():
            failures.append(f"{rel}: does not force LF (`* text=auto eol=lf`)")

    rel = "templates/scripts/dev-entrypoint.sh.template"
    path = ROOT / rel
    if not path.exists():
        return failures + [f"{rel}: missing"]

    lines = path.read_text().splitlines()
    tagged = [i for i, line in enumerate(lines) if CRLF_GUARD_TAG in line]
    if not tagged:
        failures.append(f"{rel}: no CRLF self-detection guard (tagged `{CRLF_GUARD_TAG}`)")
        return failures

    protected = next(
        (i for i, line in enumerate(lines) if line.strip() == ENTRYPOINT_PROTECTED_LINE),
        None,
    )
    if protected is None:
        failures.append(f"{rel}: `{ENTRYPOINT_PROTECTED_LINE}` is gone, so the guard protects nothing")
    elif tagged[0] > protected:
        failures.append(
            f"{rel}: the CRLF guard sits after `{ENTRYPOINT_PROTECTED_LINE}` — bash "
            f"fails to parse the file before the guard can run"
        )

    for i, line in enumerate(lines[: tagged[0]]):
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            failures.append(
                f"{rel}:{i + 1}: `{stripped}` precedes the guard — only comments may, "
                f"because a CRLF copy of a command line is unparseable"
            )
            break

    for i in range(tagged[0], tagged[-1] + 1):
        if CRLF_GUARD_TAG not in lines[i]:
            failures.append(
                f"{rel}:{i + 1}: untagged line inside the guard block — the trailing "
                f"`\\r` must land inside a `{CRLF_GUARD_TAG}` comment"
            )
            break

    guard = "\n".join(lines[tagged[0]: tagged[-1] + 1])
    if "exit 1" not in guard:
        failures.append(
            f"{rel}: the CRLF guard does not exit non-zero — a checkout with CRLF "
            f"endings would fall through to the `set -euo pipefail` it detects"
        )
    if "git reset --hard" not in guard:
        failures.append(
            f"{rel}: the CRLF guard prints no repair command — it reports the "
            f"failure without naming the remedy README.md documents"
        )
    if "README.md" not in guard:
        failures.append(f"{rel}: the CRLF guard does not point at README.md for the remedy")
    return failures


def check_sandbox_rc_title_needs_a_terminal() -> list[str]:
    """The sandbox rc must not write the terminal title when stdout is not a tty.

    The rc is sourced by interactive *and* login shells — the Dockerfile copies
    it to `/etc/profile.d/` — so `bash -lc`/`zsh -lc` run its non-interactive
    branch. Writing the OSC title sequence there puts escape bytes on stdout,
    where anything capturing the command's output reads them as the start of the
    first line. A title with no terminal attached is meaningless, so the write is
    guarded by `[ -t 1 ]`.

    That guard is one line in two shell dialects (zsh and bash each define
    `__sandbox_set_title`), nothing else would notice it going missing, and it
    did go missing until a project built from the library hit it.
    """
    rel = "templates/scripts/dev-sandbox-rc.sh.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    lines = path.read_text().splitlines()
    starts = [
        i for i, line in enumerate(lines)
        if line.strip().startswith("__sandbox_set_title() {")
    ]
    if len(starts) < 2:
        return [
            f"{rel}: found {len(starts)} `__sandbox_set_title` definition(s) — "
            f"the file must carry one for zsh and one for bash, or one of the "
            f"two shells gets no prompt at all"
        ]

    failures: list[str] = []
    for start in starts:
        body = lines[start + 1: start + 6]
        if not any("[ -t 1 ]" in line for line in body):
            failures.append(
                f"{rel}:{start + 1}: `__sandbox_set_title` writes the title "
                f"without a `[ -t 1 ]` guard — a non-interactive shell then puts "
                f"the OSC escape into the caller's stdout"
            )
    return failures


def check_agent_gate_does_not_block_startup() -> list[str]:
    """Starting the app must never require the in-container agent.

    The regression this guards: a `test -x` on the opencode binary in the
    preflight every startup depended on, which made `make dev-up` fail on any
    host without a Linux binary — i.e. Windows and macOS. The agents now live in
    the image, so nothing on the start path may name one.
    """
    failures: list[str] = []
    rel = "templates/Makefile.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    lines = path.read_text().splitlines()

    def rule_for(target: str) -> str | None:
        """Return the recipe text of a target, joined for substring checks."""
        start = next(
            (i for i, line in enumerate(lines)
             if re.match(rf"^{re.escape(target)}\s*:", line)),
            None,
        )
        if start is None:
            return None
        recipe: list[str] = []
        for line in lines[start + 1:]:
            if line.startswith("\t"):
                recipe.append(line)
            elif line.strip() and not line.startswith("#"):
                break
        return "\n".join(recipe)

    dev_up_header = next(
        (line for line in lines if re.match(r"^dev-up\s*:", line)), None
    )
    if dev_up_header is None:
        failures.append(f"{rel}: no `dev-up` target — the sandbox cannot be started")
    elif re.search(r"\b(require-agent|dev-agent)\b", dev_up_header):
        failures.append(
            f"{rel}: `dev-up` depends on an agent target — starting the app must not "
            f"require an agent"
        )

    preflight = rule_for("preflight")
    if preflight is None:
        failures.append(f"{rel}: no `preflight` target")
    elif "test -x" in preflight:
        failures.append(
            f"{rel}: `preflight` contains `test -x` — that is the gate that made "
            f"`make dev-up` fail on hosts without a Linux opencode binary"
        )

    return failures


def check_agent_logins_persist() -> list[str]:
    """Each agent's login must outlive the container, without a host mount or a variable.

    Every agent asks for its login on first run and writes it to its own state
    directory. `dev-up` re-creates the container, so a state directory in the
    container's writable layer loses the login on every start: the developer
    pastes the API key again each time, and nothing reports it as a defect.

    The rule this pins: each state directory is a **named volume** on the dev
    service, declared at the top level. Claude Code keeps its `.claude.json`
    beside the home directory unless `CLAUDE_CONFIG_DIR` points it into
    `~/.claude`, so the image must set it — or half its login is lost. And no
    compose file passes an agent API key: the login belongs to the agent, inside
    Docker, not to a variable the host has to hold.
    """
    failures: list[str] = []
    rel = "templates/docker-compose.yml.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]
    text = path.read_text()
    mounts = {dest: src for src, dest in _mount_entries(text)}
    declared = _top_level_block(text, "volumes") or []
    declared_names = {
        line.strip().rstrip(":") for line in declared if re.match(r"^  [A-Za-z0-9_-]+:\s*$", line)
    }
    for agent, directory in AGENT_STATE_DIRS.items():
        source = mounts.get(directory)
        if source is None:
            failures.append(
                f"{rel}: the dev service does not mount a volume at `{directory}` — "
                f"{agent} writes its login there, and `dev-up` re-creates the container"
            )
        elif "/" in source or "$" in source:
            failures.append(
                f"{rel}: `{directory}` is a bind mount from `{source}` — {agent}'s login "
                f"belongs in a named volume, isolated from the host"
            )
        elif source not in declared_names:
            failures.append(
                f"{rel}: volume `{source}` ({agent}) is not declared under the top-level `volumes:`"
            )

    dockerfile_rel = "templates/Dockerfile.template"
    dockerfile = ROOT / dockerfile_rel
    if not dockerfile.exists():
        failures.append(f"{dockerfile_rel}: missing")
    elif not re.search(r"CLAUDE_CONFIG_DIR=/home/devuser/\.claude\b", dockerfile.read_text()):
        failures.append(
            f"{dockerfile_rel}: does not set `CLAUDE_CONFIG_DIR=/home/devuser/.claude` — "
            f"Claude Code then keeps `~/.claude.json` outside the volume and loses the login"
        )

    for compose_rel in (
        "templates/docker-compose.yml.template",
        "templates/docker-compose.agent.yml.template",
    ):
        compose = ROOT / compose_rel
        if not compose.exists():
            continue
        for lineno, line in enumerate(compose.read_text().splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            for name in AGENT_KEY_VARIABLES:
                if name in line:
                    failures.append(
                        f"{compose_rel}:{lineno}: passes `{name}` — an agent signs in "
                        f"itself and keeps the login in its volume"
                    )
    return failures


def check_every_agent_has_a_plain_and_auto_target() -> list[str]:
    """opencode, Claude Code and Codex each start from the Makefile and the launcher, plain and auto.

    A project picks its agent, not the library: an agent that only one entry
    point offers is unavailable to half the hosts (the Makefile serves POSIX
    hosts, the launcher native Windows). Each agent also needs its auto mode
    there, and auto must actually differ from plain.

    The launcher is driven against a fake `docker`, so the check reads the
    command it really runs inside the container.
    """
    failures: list[str] = []
    rel = "templates/Makefile.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]
    text = path.read_text()
    for agent in AGENT_NAMES:
        upper = agent.upper()
        plain = re.search(rf"^{upper}_CMD\s*\?=\s*(.+)$", text, re.M)
        auto = re.search(rf"^{upper}_AUTO_CMD\s*\?=\s*(.+)$", text, re.M)
        if not plain or not auto:
            failures.append(f"{rel}: no `{upper}_CMD` / `{upper}_AUTO_CMD` — {agent} has no command line")
        elif plain.group(1).strip() == auto.group(1).strip():
            failures.append(f"{rel}: `{upper}_AUTO_CMD` is the same as `{upper}_CMD` — auto mode does nothing")
        elif not auto.group(1).strip().startswith(agent):
            failures.append(f"{rel}: `{upper}_AUTO_CMD` does not run `{agent}`")
        for target, var in ((f"dev-{agent}", f"{upper}_CMD"), (f"dev-{agent}-auto", f"{upper}_AUTO_CMD")):
            if not re.search(rf"^{re.escape(target)}:\s*AGENT_CMD\s*=\s*\$\({var}\)", text, re.M):
                failures.append(f"{rel}: `{target}` does not run `$({var})`")
            if not re.search(rf"^{re.escape(target)}:\s*dev-agent\b", text, re.M):
                failures.append(f"{rel}: `{target}` does not go through `dev-agent`")
        for alias, target in ((agent, f"dev-{agent}"), (f"{agent}-auto", f"dev-{agent}-auto")):
            if not re.search(rf"^{re.escape(alias)}:\s*{re.escape(target)}\s*$", text, re.M):
                failures.append(f"{rel}: no `{alias}: {target}` shortcut")

    if os.name == "nt" or not hasattr(os, "getuid") or os.getuid() == 0:
        return failures
    launcher = ROOT / "templates/scripts/dev-up.py.template"
    if not launcher.exists():
        return failures + ["templates/scripts/dev-up.py.template: missing"]

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "scripts" / "dev-up.py").write_text(launcher.read_text())
        bindir = work / "bin"
        bindir.mkdir()
        record = work / "docker-argv.txt"
        fake_docker = bindir / "docker"
        # Behaves like Compose: a `--format` field is a Go template, so `{{.State}}`
        # answers "running" (and `{{.Health}}` nothing), and a field without the
        # dot is rejected with Compose's own error. The fake used to answer the
        # dotless `{{State}}` the launcher sent, so the check passed a launcher
        # whose every state lookup failed against real Docker — `doctor` always
        # said "not running" and every agent start waited the full 180 s (#155).
        fake_docker.write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$*" >> "{record}"\n'
            'case "$*" in\n'
            '  *"{{"[A-Za-z]*) echo "template parsing error: function not defined" >&2; exit 1 ;;\n'
            '  *"{{.State}}"*) echo running ;;\n'
            "esac\n"
            "exit 0\n"
        )
        fake_docker.chmod(0o755)
        commands: dict[str, str] = {}
        for agent in AGENT_NAMES:
            for command in (agent, f"{agent}-auto"):
                if record.exists():
                    record.unlink()
                try:
                    proc = subprocess.run(
                        [sys.executable, "scripts/dev-up.py", command],
                        cwd=work,
                        env={"PATH": str(bindir), "HOME": str(work)},
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                except (OSError, subprocess.SubprocessError) as exc:
                    failures.append(f"templates/scripts/dev-up.py.template: `{command}` could not run: {exc}")
                    continue
                lines = record.read_text().splitlines() if record.exists() else []
                execs = [line for line in lines if " exec " in f" {line} "]
                if proc.returncode != 0 or not execs:
                    failures.append(
                        f"templates/scripts/dev-up.py.template: `{command}` did not exec an agent "
                        f"(exit {proc.returncode}): {proc.stderr.strip()[:160]}"
                    )
                    continue
                # The recorded line is the argv joined by spaces; the agent's
                # command is whatever follows the last `; exec `.
                commands[command] = execs[-1].rsplit("; exec ", 1)[-1].strip()
                if not commands[command].startswith(agent):
                    failures.append(
                        f"templates/scripts/dev-up.py.template: `{command}` runs "
                        f"{commands[command]!r}, not {agent}"
                    )
            if agent in commands and commands.get(agent) == commands.get(f"{agent}-auto"):
                failures.append(
                    f"templates/scripts/dev-up.py.template: `{agent}-auto` runs the same command "
                    f"as `{agent}` — auto mode does nothing"
                )
    return failures


def check_claude_code_reads_the_shared_rules() -> list[str]:
    """Claude Code must load the same rules as every other agent, and the same secret guard.

    opencode loads `AGENTS.md` and the instruction files through `opencode.json`;
    Codex reads `AGENTS.md`. Claude Code reads `CLAUDE.md` and nothing else, so a
    `CLAUDE.md` that does not import them runs Claude on no rules at all — and an
    instruction file added later reaches every agent except Claude, silently.

    `.claude/settings.json` is Claude's equivalent of the `opencode.json` deny
    list. In Claude Code a deny always beats an allow, so `.env.example` cannot
    be carved out the way `opencode.json` does; the secret files are denied for
    Read and Edit, and the environment-dumping commands for Bash.
    """
    failures: list[str] = []
    tiers = (
        ("CLAUDE.md", ".claude/settings.json",
         [p.name for p in sorted(ROOT.glob(".opencode/instructions/*.md"))]),
        ("templates/CLAUDE.md.template", "templates/.claude/settings.json.template",
         [p.name[: -len(".template")] for p in sorted(ROOT.glob("templates/.opencode/instructions/*.md.template"))]),
    )
    for claude_rel, settings_rel, instructions in tiers:
        claude = ROOT / claude_rel
        if not claude.exists():
            failures.append(f"{claude_rel}: missing — Claude Code runs on no project rules")
        else:
            imports = set(re.findall(r"^@(\S+)\s*$", claude.read_text(), re.M))
            expected = {"AGENTS.md"} | {f".opencode/instructions/{name}" for name in instructions}
            for missing in sorted(expected - imports):
                failures.append(f"{claude_rel}: does not import `@{missing}` — Claude Code never reads it")

        settings = ROOT / settings_rel
        if not settings.exists():
            failures.append(f"{settings_rel}: missing — Claude Code has no secret-file guard")
            continue
        try:
            deny = json.loads(settings.read_text()).get("permissions", {}).get("deny", [])
        except json.JSONDecodeError as exc:
            failures.append(f"{settings_rel}: not valid JSON — {exc}")
            continue
        for tool in ("Read", "Edit"):
            for name in (".env", ".env.*", ".envrc"):
                if f"{tool}(**/{name})" not in deny:
                    failures.append(f"{settings_rel}: does not deny `{tool}(**/{name})`")
        for command in ("printenv", "printenv *", "env", "env *",
                        "docker compose config", "docker compose config *", "docker inspect *"):
            if f"Bash({command})" not in deny:
                failures.append(f"{settings_rel}: does not deny `Bash({command})`")
    return failures


def check_agents_upgrade_in_one_command() -> list[str]:
    """Upgrading an agent in the sandbox must be one command, and the pin helper must be safe.

    An upgrade is: look up the vendor's latest release, rewrite the Dockerfile
    pin, rebuild, re-create the sandbox. Done by hand, nobody does it, and the
    pins rot. Each agent needs `make <agent>-upgrade` (plus `agents-upgrade`
    for all), and the launcher the same, or native Windows has no path.

    The helper is driven against a scratch Dockerfile: pinning one agent must
    change that agent's ARG and nothing else, and a non-version (`latest`)
    must be refused — a pin that is not a version is the unpinned image this
    whole scheme exists to avoid.
    """
    failures: list[str] = []
    rel = "templates/Makefile.template"
    text = (ROOT / rel).read_text() if (ROOT / rel).exists() else ""
    upgrade = makefile_recipe(text, "agents-upgrade") or ""
    if not re.search(r"^agents-upgrade:.*## ", text, re.M):
        failures.append(f"{rel}: no documented `agents-upgrade` target")
    for needle, why in (
        ("agents-pin.py bump", "it does not rewrite the pins"),
        ("dev-build", "it does not rebuild the image"),
        ("--force-recreate", "a running sandbox keeps the old image"),
    ):
        if needle not in upgrade:
            failures.append(f"{rel}: `agents-upgrade` lacks `{needle}` — {why}")
    for agent in AGENT_NAMES:
        if not re.search(rf"^{agent}-upgrade:\s*AGENTS_TO_UPGRADE\s*=\s*{agent}\s*$", text, re.M):
            failures.append(f"{rel}: `{agent}-upgrade` does not set AGENTS_TO_UPGRADE = {agent}")
        if not re.search(rf"^{agent}-upgrade:\s*agents-upgrade\b.*## ", text, re.M):
            failures.append(f"{rel}: `{agent}-upgrade` does not run `agents-upgrade` (with a `##` help)")

    launcher_rel = "templates/scripts/dev-up.py.template"
    launcher = (ROOT / launcher_rel).read_text() if (ROOT / launcher_rel).exists() else ""
    if 'command == "agents-upgrade"' not in launcher or 'endswith("-upgrade")' not in launcher:
        failures.append(f"{launcher_rel}: no `agents-upgrade` / `<agent>-upgrade` commands — native Windows cannot upgrade")

    helper_rel = "templates/scripts/agents-pin.py.template"
    helper = ROOT / helper_rel
    dockerfile = ROOT / "templates/Dockerfile.template"
    if not helper.exists():
        return failures + [f"{helper_rel}: missing"]
    helper_text = helper.read_text()
    for agent, arg in zip(AGENT_NAMES, AGENT_VERSION_ARGS):
        if f'"{agent}": ("{arg}"' not in helper_text:
            failures.append(f"{helper_rel}: does not map `{agent}` to `{arg}`")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "scripts" / "agents-pin.py").write_text(helper_text)
        (work / "Dockerfile").write_text(dockerfile.read_text())
        before = (work / "Dockerfile").read_text()

        def run(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, "scripts/agents-pin.py", *args],
                cwd=work, capture_output=True, text=True, timeout=60,
            )

        proc = run("bump", "claude", "--version", "9.8.7")
        after = (work / "Dockerfile").read_text()
        changed = [
            (a, b) for a, b in zip(before.splitlines(), after.splitlines()) if a != b
        ]
        if proc.returncode != 0:
            failures.append(f"{helper_rel}: `bump claude --version 9.8.7` failed: {proc.stderr.strip()[:160]}")
        elif changed != [(next(l for l in before.splitlines() if l.startswith("ARG CLAUDE_CODE_VERSION=")),
                          "ARG CLAUDE_CODE_VERSION=9.8.7")]:
            failures.append(f"{helper_rel}: pinning claude changed {changed!r} — exactly its ARG must change")
        refused = run("bump", "claude", "--version", "latest")
        if refused.returncode == 0 or "CLAUDE_CODE_VERSION=latest" in (work / "Dockerfile").read_text():
            failures.append(f"{helper_rel}: accepted `--version latest` — a pin must be a version")
    return failures


def check_stale_dev_image_is_refused() -> list[str]:
    """The entry points must refuse a dev image built from other files than the ones on disk.

    `dev-up` does not rebuild (on purpose), so an edited Dockerfile — an agent pin
    bump, a toolchain bump — keeps running the OLD image, and the failure shows up
    later as something else: eznit's API died inside the log stream with
    `go.mod requires go >= X` (#322 there). The image carries a label with a hash
    of its inputs; `dev-build` sets it and `dev-up` and the agent targets compare it.

    Three things keep that honest: IMAGE_INPUTS must name every file the
    Dockerfile COPYs (a missing one is an edit the label cannot see), the
    Makefile and the launcher must compute the SAME hash (or each entry point
    calls the other's image stale), and the start targets must run the check.
    """
    failures: list[str] = []
    dockerfile_rel = "templates/Dockerfile.template"
    makefile_rel = "templates/Makefile.template"
    launcher_rel = "templates/scripts/dev-up.py.template"
    dockerfile = (ROOT / dockerfile_rel).read_text()
    makefile = (ROOT / makefile_rel).read_text()
    launcher = (ROOT / launcher_rel).read_text()

    if not re.search(r"^ARG DEV_IMAGE_INPUTS=", dockerfile, re.M) or \
            'LABEL dev.image-inputs="${DEV_IMAGE_INPUTS}"' not in dockerfile:
        failures.append(f"{dockerfile_rel}: no `ARG DEV_IMAGE_INPUTS` + `LABEL dev.image-inputs` — the image cannot say what it was built from")
    build = makefile_recipe(makefile, "dev-build") or ""
    if "--build-arg DEV_IMAGE_INPUTS=$(IMAGE_INPUTS_HASH)" not in build:
        failures.append(f"{makefile_rel}: `dev-build` does not pass DEV_IMAGE_INPUTS — every image reads as stale")
    for target in ("dev-up", "dev-agent", "dev-shell"):
        header = next((l for l in makefile.splitlines() if re.match(rf"^{target}:", l)), "")
        if "check-image" not in header:
            failures.append(f"{makefile_rel}: `{target}` does not depend on `check-image` — a stale image starts silently")
    for name in ("cmd_dev_up", "cmd_agent", "cmd_shell"):
        body = _python_function_body(launcher, name) or ""
        if "check_image()" not in body:
            failures.append(f"{launcher_rel}: `{name}` does not call check_image()")

    inputs_match = re.search(r"^IMAGE_INPUTS \?= (.+)$", makefile, re.M)
    inputs = inputs_match.group(1).split() if inputs_match else []
    copied = re.findall(r"^COPY\s+(?:--\S+\s+)*(\S+)\s+\S+", dockerfile, re.M)
    for source in ["Dockerfile", *copied]:
        if source not in inputs:
            failures.append(f"{makefile_rel}: IMAGE_INPUTS does not list `{source}` — an edit to it leaves the image looking current")
    launcher_inputs = re.search(r"^IMAGE_INPUTS = \[(.*)\]$", launcher, re.M)
    if not launcher_inputs or re.findall(r'"([^"]+)"', launcher_inputs.group(1)) != inputs:
        failures.append(f"{launcher_rel}: IMAGE_INPUTS differs from the Makefile's — the two entry points disagree on what is current")

    if os.name == "nt" or shutil.which("make") is None:
        return failures
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "Makefile").write_text(makefile)
        (work / "scripts" / "dev-up.py").write_text(launcher)
        (work / "Dockerfile").write_text(dockerfile)
        (work / "scripts" / "dev-sandbox-rc.sh").write_text("# rc\n")
        (work / "docker-compose.yml").write_text("name: parity\n")
        made = subprocess.run(["make", "-s", "image-inputs-hash"], cwd=work, capture_output=True, text=True, timeout=60)
        py = subprocess.run([sys.executable, "scripts/dev-up.py", "image-inputs-hash"], cwd=work,
                            capture_output=True, text=True, timeout=60)
        expected = hashlib.sha256(dockerfile.encode() + b"# rc\n").hexdigest()[:16]
        got = (made.stdout.strip(), py.stdout.strip())
        if got != (expected, expected):
            failures.append(
                f"image-inputs hash: make printed {got[0]!r}, the launcher {got[1]!r}, expected "
                f"{expected!r} — the entry points must agree, or each calls the other's image stale"
            )
    return failures


def check_doctor_ships() -> list[str]:
    """`doctor` must exist in both entry points and report logins without printing them.

    A developer should see in one command whether Docker runs, the image is
    current, the sandbox is up and each agent is signed in. The login check uses
    each agent's own status command by exit code; the shipped status script must
    never print a credential store (no `cat`, no `auth export`).
    """
    failures: list[str] = []
    makefile = (ROOT / "templates/Makefile.template").read_text()
    if not re.search(r"^doctor:.*## ", makefile, re.M):
        failures.append("templates/Makefile.template: no documented `doctor` target")
    elif "agents-status.sh" not in (makefile_recipe(makefile, "doctor") or ""):
        failures.append("templates/Makefile.template: `doctor` does not check the agents' logins")
    if '"doctor": cmd_doctor' not in (ROOT / "templates/scripts/dev-up.py.template").read_text():
        failures.append("templates/scripts/dev-up.py.template: no `doctor` command")
    status_rel = "templates/scripts/agents-status.sh.template"
    status = ROOT / status_rel
    if not status.exists():
        return failures + [f"{status_rel}: missing"]
    text = status.read_text()
    for agent, probe in (("claude", "claude auth status >/dev/null"), ("codex", "codex login status >/dev/null")):
        if probe not in text:
            failures.append(f"{status_rel}: does not check the {agent} login with `{probe}` (exit code only)")
    for leak in (re.compile(r"\bcat\b"), re.compile(r"auth export"), re.compile(r"auth list")):
        if any(leak.search(line) for line in text.splitlines() if not line.lstrip().startswith("#")):
            failures.append(f"{status_rel}: runs `{leak.pattern}` — the status script must never print a credential")
    return failures


def check_go_fragment_has_race_and_vuln() -> list[str]:
    """The Go fragment must carry a race gate and a pinned vulnerability scan, both fail-loud.

    cthrone grew `race` and eznit grew `vuln` on their own; a copied Go project
    started without either. Both live outside `check` (the race detector needs a
    C compiler, the scan needs the network), so each must refuse loudly when it
    cannot run — a gate that skips reads as green. The scanner is pinned: a
    `@latest` scanner is a different tool on every run, so its result cannot be
    reproduced.
    """
    failures: list[str] = []
    rel = "templates/components/makefile.component-go"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]
    text = path.read_text()
    race = makefile_recipe(text, "race") or ""
    vuln = makefile_recipe(text, "vuln") or ""
    if not re.search(r"^race:.*## ", text, re.M) or "go test -race" not in race:
        failures.append(f"{rel}: no documented `race` target running `go test -race`")
    elif "exit 1" not in race:
        failures.append(f"{rel}: `race` does not exit 1 when it cannot run — a skipped race gate reads as green")
    if not re.search(r"^vuln:.*## ", text, re.M) or "govulncheck@$(GOVULNCHECK_VERSION)" not in vuln:
        failures.append(f"{rel}: no documented `vuln` target running govulncheck at $(GOVULNCHECK_VERSION)")
    elif "exit 1" not in vuln:
        failures.append(f"{rel}: `vuln` does not exit 1 when go is missing")
    pin = re.search(r"^GOVULNCHECK_VERSION \?= (\S+)$", text, re.M)
    if not pin or not re.fullmatch(r"v\d+\.\d+\.\d+", pin.group(1)):
        failures.append(f"{rel}: GOVULNCHECK_VERSION is not pinned to a vX.Y.Z version")
    return failures


def check_setup_and_port_preflight_behave() -> list[str]:
    """`make setup` must never overwrite `.env`, and `preflight` must refuse a taken port.

    Both run for real, in a scratch directory, because the property is
    behaviour: `setup` run twice must keep a filled-in `.env` (a second copy is
    how the secrets are replaced by placeholders) and create it owner-only; and
    a host port bound by another process must stop the start with the port's
    number and the HOST_PORT override, before Compose fails half-way with a
    networking error that names neither.
    """
    if os.name == "nt" or shutil.which("make") is None or shutil.which("bash") is None:
        return []
    failures: list[str] = []
    makefile = (ROOT / "templates/Makefile.template").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "Makefile").write_text(makefile)
        (work / ".env.example").write_text("API_KEY=<placeholder>\n")

        def make(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                ["make", "-s", *args], cwd=work, capture_output=True, text=True, timeout=60,
                env={**os.environ, "HOST_HOME": str(work), "HOME": str(work)},
            )

        first = make("setup")
        env_file = work / ".env"
        if first.returncode != 0 or not env_file.exists():
            failures.append(f"templates/Makefile.template: `make setup` did not create .env: {first.stderr.strip()[:160]}")
        else:
            if env_file.stat().st_mode & 0o077:
                failures.append("templates/Makefile.template: `make setup` created .env readable by others — it holds secrets (want 600)")
            env_file.write_text("API_KEY=real-value\n")
            make("setup")
            if env_file.read_text() != "API_KEY=real-value\n":
                failures.append("templates/Makefile.template: a second `make setup` overwrote a filled-in .env")

        # A fake docker: `ps` reports no running sandbox, so the probe applies.
        bindir = work / "bin"
        bindir.mkdir()
        (bindir / "docker").write_text("#!/bin/sh\nexit 0\n")
        (bindir / "docker").chmod(0o755)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as held:
            held.bind(("127.0.0.1", 0))
            held.listen(1)
            port = held.getsockname()[1]
            proc = subprocess.run(
                ["make", "-s", "check-port", f"HOST_PORT={port}"], cwd=work, capture_output=True,
                text=True, timeout=60,
                env={**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"},
            )
        if proc.returncode == 0:
            failures.append(f"templates/Makefile.template: `check-port` passed while port {port} was taken")
        elif str(port) not in proc.stderr or "HOST_PORT=" not in proc.stderr:
            failures.append("templates/Makefile.template: `check-port` refused without naming the port and the HOST_PORT override")
        free = subprocess.run(
            ["make", "-s", "check-port", "HOST_PORT="], cwd=work, capture_output=True, text=True, timeout=60,
            env={**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"},
        )
        if free.returncode != 0:
            failures.append("templates/Makefile.template: `check-port` fails with an empty HOST_PORT — a sandbox that publishes no port must start")
        header = next((l for l in makefile.splitlines() if l.startswith("preflight:")), "")
        if "check-port" not in header:
            failures.append("templates/Makefile.template: `preflight` does not run `check-port`")
    return failures


def check_sandbox_hides_the_secrets_file() -> list[str]:
    """No agent in the sandbox can read `.env` — Codex included.

    Codex has no file deny list, and deny lists only match path and command
    strings anyway, so `make codex-auto` could read every key in `.env`. The
    guard that holds for every agent in every mode is that the secret is not in
    the container: an empty tracked file is mounted read-only over `.env`.

    Driven for real where it is behaviour:
      - `check-secrets` passes on `./.env` and `*.env.example`, and refuses each
        file the mask cannot cover (`.env.local`, `.envrc`, a nested `.env`);
      - the launcher's `secret_files()` agrees with it;
      - `make setup` fills the empty placeholder the entry points create, and
        still never overwrites a filled-in `.env`.
    """
    failures: list[str] = []
    compose_rel = "templates/docker-compose.yml.template"
    compose = (ROOT / compose_rel).read_text()
    if not re.search(r"(?m)^\s*- \./scripts/masked-env:/workspace/\.env:ro\s*$", compose):
        failures.append(f"{compose_rel}: `.env` is not masked (`- ./scripts/masked-env:/workspace/.env:ro`)")
    mask = ROOT / "templates/scripts/masked-env"
    if not mask.exists():
        failures.append("templates/scripts/masked-env: missing — the mask has no source")
    elif mask.stat().st_size:
        failures.append("templates/scripts/masked-env: not empty — it is mounted over `.env` for every agent")

    makefile = (ROOT / "templates/Makefile.template").read_text()
    header = next((l for l in makefile.splitlines() if l.startswith("preflight:")), "")
    if "check-secrets" not in header:
        failures.append("templates/Makefile.template: `preflight` does not run `check-secrets`")
    prepare = re.search(r"(?ms)^prepare-agent-mounts:\n(.*?)(?:\n\n|\Z)", makefile)
    if not prepare or "[ -e .env ] || touch .env" not in prepare.group(1):
        failures.append("templates/Makefile.template: `prepare-agent-mounts` does not create the `.env` mount target — Docker would create it on the host as root")

    launcher_rel = "templates/scripts/dev-up.py.template"
    launcher = (ROOT / launcher_rel).read_text()
    preflight = re.search(r"(?ms)^def preflight\(\).*?(?=^def )", launcher)
    if not preflight or "secret_files()" not in preflight.group(0):
        failures.append(f"{launcher_rel}: `preflight` does not refuse unmasked secret files")
    if '(REPO_ROOT / ".env").touch(exist_ok=True)' not in launcher:
        failures.append(f"{launcher_rel}: does not create the `.env` mount target")

    if os.name == "nt" or shutil.which("make") is None:
        return failures
    allowed = (".env", ".env.example", "app/.env.example")
    exposed = (".env.local", ".envrc", "app/.env")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "Makefile").write_text(makefile)
        (work / "scripts").mkdir()
        (work / "scripts" / "dev-up.py").write_text(launcher)
        spec = importlib.util.spec_from_file_location("dev_up_check", work / "scripts" / "dev-up.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def check_secrets() -> int:
            return subprocess.run(["make", "-s", "check-secrets"], cwd=work, capture_output=True,
                                  text=True, timeout=60).returncode

        for name in allowed:
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_text("")
        if check_secrets() != 0:
            failures.append("templates/Makefile.template: `check-secrets` refuses `./.env` or a `.env.example`")
        if module.secret_files():
            failures.append(f"{launcher_rel}: `secret_files()` reports `./.env` or a `.env.example`")
        for name in exposed:
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("")
            if check_secrets() == 0:
                failures.append(f"templates/Makefile.template: `check-secrets` passed with `{name}` in the checkout — it would be readable in the sandbox")
            if name not in module.secret_files():
                failures.append(f"{launcher_rel}: `secret_files()` misses `{name}`")
            path.unlink()

        (work / ".env").write_text("")
        (work / ".env.example").write_text("API_KEY=<placeholder>\n")
        subprocess.run(["make", "-s", "setup"], cwd=work, capture_output=True, text=True, timeout=60)
        if (work / ".env").read_text() != "API_KEY=<placeholder>\n":
            failures.append("templates/Makefile.template: `make setup` leaves the empty `.env` placeholder unfilled")
    return failures


def check_wiki_push_mirrors_the_source() -> list[str]:
    """`make wiki-push` must publish docs/wiki as a mirror, and explain a missing wiki.

    The wiki used to be synced by hand: clone, copy, commit, push. It drifted,
    because a hand step is skipped. Both Makefiles publish it now, and the
    behaviour is what matters, so it runs against local bare repositories:

      - the pages arrive, `README.md` (which documents the source) does not;
      - a page that exists only in the wiki is removed — the folder is the source;
      - a second run with nothing new succeeds without an empty commit;
      - a wiki that does not exist yet fails with the one fix GitHub allows
        (save the first page in the web UI), not with a raw clone error.
    """
    if os.name == "nt" or shutil.which("make") is None or shutil.which("git") is None:
        return []
    failures: list[str] = []
    for rel in ("Makefile", "templates/Makefile.template"):
        makefile = ROOT / rel
        if not re.search(r"^wiki-push:.*## ", makefile.read_text(), re.M):
            failures.append(f"{rel}: no documented `wiki-push` target")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = {
                **os.environ, "HOME": str(work), "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "check", "GIT_AUTHOR_EMAIL": "check@example.invalid",
                "GIT_COMMITTER_NAME": "check", "GIT_COMMITTER_EMAIL": "check@example.invalid",
            }

            def git(*args: str, cwd: Path = work) -> subprocess.CompletedProcess[str]:
                return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=60)

            wiki = work / "wiki.git"
            git("init", "--quiet", "--bare", str(wiki))
            seed = work / "seed"
            git("clone", "--quiet", str(wiki), str(seed))
            (seed / "Old.md").write_text("only in the wiki\n")
            git("add", "-A", cwd=seed)
            git("commit", "--quiet", "-m", "first page", cwd=seed)
            git("push", "--quiet", "origin", "HEAD", cwd=seed)

            project = work / "project"
            (project / "docs" / "wiki").mkdir(parents=True)
            (project / "Makefile").write_text(makefile.read_text())
            for page in ("Home.md", "_Sidebar.md", "README.md"):
                (project / "docs" / "wiki" / page).write_text(f"# {page}\n")

            def push(repo: Path) -> subprocess.CompletedProcess[str]:
                return subprocess.run(["make", "-s", "wiki-push", f"WIKI_REPO={repo}"], cwd=project,
                                      env=env, capture_output=True, text=True, timeout=120)

            first = push(wiki)
            pages = set(git("--git-dir", str(wiki), "ls-tree", "--name-only", "HEAD").stdout.split())
            if first.returncode != 0:
                failures.append(f"{rel}: `wiki-push` failed against a bare repository: {first.stderr.strip()[:200]}")
            elif pages != {"Home.md", "_Sidebar.md"}:
                failures.append(
                    f"{rel}: `wiki-push` left the wiki with {sorted(pages)} — expected the pages "
                    f"(no README.md, no page that exists only in the wiki)"
                )
            else:
                head = git("--git-dir", str(wiki), "rev-parse", "HEAD").stdout
                again = push(wiki)
                if again.returncode != 0 or git("--git-dir", str(wiki), "rev-parse", "HEAD").stdout != head:
                    failures.append(f"{rel}: a second `wiki-push` with nothing new failed or made a commit")
            missing = push(work / "no-such-wiki.git")
            if missing.returncode == 0 or "first page" not in missing.stderr:
                failures.append(
                    f"{rel}: `wiki-push` to a wiki that does not exist did not fail with the "
                    f"first-page instruction"
                )
    return failures


def _python_function_body(source: str, name: str) -> str | None:
    """Return the indented body of a top-level `def name(...)` in *source*.

    Used to assert what a launcher function does without running it: a check
    that greps the whole file would match a comment or another function.
    """
    lines = source.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if re.match(rf"^def {re.escape(name)}\s*\(", line)),
        None,
    )
    if start is None:
        return None
    body: list[str] = []
    for line in lines[start + 1:]:
        if line.strip() and not line.startswith((" ", "\t")):
            break
        body.append(line)
    return "\n".join(body)


def check_dev_up_does_not_rebuild() -> list[str]:
    """`dev-up` starts the loop; `dev-build` is the only path that rebuilds.

    The shipped templates ran `dev-up` with `--build`, so every start resolved
    the base-image metadata and printed a full step list even on a cache hit —
    seconds per run, which is what made `dev-up` behave like a rebuild command
    (eznit #103). The reference project fixed it by separating the two: `up`
    without `--build` (Compose still builds an image that does not exist, so a
    cold checkout is unaffected) and an explicit `dev-build`.

    Three further defects shipped alongside it, all silent:

    - no `dev-restart` at all, so a project either hand-rolls it or, with a
      catch-all absent, gets a make error that names the wrong problem;
    - `dev-down` ran a bare `docker compose` while `dev-up` used the agent
      overlay, so the two could disagree about which file set the sandbox was;
    - the entrypoint's start marker was never created, so a sandbox started
      through the demo path stayed asleep on the next `dev-up` (eznit #104 is
      the missing-target variant: a goal that matches no rule must fail, not
      exit 0).

    The check asserts the recipe text, because the property is about which
    command runs — not about the launcher's output.
    """
    failures: list[str] = []
    rel = "templates/Makefile.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]
    text = path.read_text()

    dev_up = makefile_recipe(text, "dev-up")
    if dev_up is None:
        failures.append(f"{rel}: no `dev-up` recipe — the sandbox cannot be started")
    else:
        if re.search(r"--build\b", dev_up):
            failures.append(
                f"{rel}: `dev-up` still passes `--build` — every start rebuilds (or at "
                f"least re-resolves the base image) instead of starting"
            )
        if "DEV_START_MARKER" not in dev_up:
            failures.append(
                f"{rel}: `dev-up` does not touch the entrypoint's start marker — a sandbox "
                f"started through the demo path stays asleep"
            )

    dev_down = makefile_recipe(text, "dev-down")
    if dev_down is None:
        failures.append(f"{rel}: no `dev-down` recipe")
    elif "COMPOSE_UP" not in dev_down:
        failures.append(
            f"{rel}: `dev-down` does not use `$(COMPOSE_UP)` — it tears down a different "
            f"file set than `dev-up` started"
        )

    dev_restart = makefile_recipe(text, "dev-restart")
    if dev_restart is None:
        failures.append(
            f"{rel}: no `dev-restart` target — a project adds one, or a catch-all lets the "
            f"typo pass as success"
        )
    else:
        if "--build" in dev_restart:
            failures.append(f"{rel}: `dev-restart` rebuilds — restarts must not")
        for target in ("dev-down", "dev-up"):
            if not re.search(rf"\$\(MAKE\)[^\n]*\b{target}\b", dev_restart):
                failures.append(
                    f"{rel}: `dev-restart` does not run `{target}` through `$(MAKE)` — the "
                    f"two halves drift from the real targets"
                )

    catch_all = makefile_recipe(text, "%")
    if catch_all is None:
        failures.append(
            f"{rel}: no `%:` catch-all — an unknown goal makes make's own error, and a "
            f"target that silently does nothing is the failure mode this guards"
        )
    elif not re.search(r"exit\s+1\b", catch_all):
        failures.append(f"{rel}: the `%:` catch-all does not exit non-zero — a typo reads as success")

    launcher = ROOT / "templates/scripts/dev-up.py.template"
    if not launcher.exists():
        failures.append("templates/scripts/dev-up.py.template: missing")
    else:
        source = launcher.read_text()
        for name in ("cmd_dev_up", "cmd_dev_restart"):
            body = _python_function_body(source, name)
            if body is None:
                failures.append(f"templates/scripts/dev-up.py.template: no `{name}` — the Windows launcher has no equivalent")
            elif "--build" in body:
                failures.append(
                    f"templates/scripts/dev-up.py.template: `{name}` passes --build — the "
                    f"Makefile stopped rebuilding on start, and the launcher must match"
                )
        if not re.search(r'"dev-build"\s*:\s*cmd_dev_build', source):
            failures.append(
                "templates/scripts/dev-up.py.template: no `dev-build` command — the rebuild "
                "path exists for make but not for native Windows"
            )
        if "Build/start" in source:
            failures.append(
                "templates/scripts/dev-up.py.template: help text still says `Build/start` — "
                "`dev-up` starts, it does not rebuild"
            )
    return failures


def check_readme_documents_platforms() -> list[str]:
    """The README template must tell a reader which OS commands to use.

    Without it, a Windows or macOS user follows the POSIX quick start, hits a
    `make` error, and has no documented alternative — the failure that made
    every project scaffolded here Linux-only in practice.
    """
    failures: list[str] = []
    rel = "templates/README.md.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()
    for needed, why in (
        ("WSL2", "no WSL2 guidance for Windows users"),
        ("dev-up.py", "no native-Windows launcher command"),
        ("docker compose up", "no OS-independent demo path"),
        ("git reset --hard", "no CRLF remedy for a stale checkout"),
    ):
        if needed not in text:
            failures.append(f"{rel}: {why} (`{needed}` absent)")

    if "- [Troubleshooting](#troubleshooting)" not in text:
        failures.append(f"{rel}: TOC has no Troubleshooting link")
    return failures

RELEASE_WORKFLOW = "templates/.github/workflows/release.go.yml.template"

# The platforms a release must ship. Listed here so the workflow file and this
# check cannot drift apart silently: a platform dropped from the matrix is a
# user with no download, and the release page does not say so.
RELEASE_PLATFORMS = {
    ("windows", "amd64"),
    ("windows", "arm64"),
    ("linux", "amd64"),
    ("linux", "arm64"),
    ("darwin", "amd64"),
    ("darwin", "arm64"),
}


def check_release_workflow_publishes_tagged_builds() -> list[str]:
    """The shipped release workflow must build every platform, checksum, and publish.

    Three ways this can be broken, none of them visible in a green run:

    - a platform missing from the matrix — the release simply does not offer a
      download for it, and nothing says so;
    - no checksums — a user is asked to trust an archive they cannot verify;
    - an upload that tolerates an empty result — a build that produced nothing
      reports success, and the release ships a hole.

    The matrix is read from the file and compared with the expected set, so
    dropping a platform fails the check instead of quietly shrinking the
    release.
    """
    path = ROOT / RELEASE_WORKFLOW
    if not path.exists():
        return [f"{RELEASE_WORKFLOW}: missing — no release workflow ships, so a tag publishes nothing"]

    text = path.read_text()
    failures: list[str] = []

    # Only the active job steps count. A comment that mentions `sha256sum`
    # proves nothing: the step it describes can be deleted, and the workflow
    # would then publish archives nobody can verify while the comment still
    # says it does.
    active = extract_active_yaml_block(text, "jobs:")

    matrix = {
        (goos, goarch)
        for _, goos, goarch in re.findall(
            r"-\s*platform:\s*(\S+)\s*\n\s*goos:\s*(\S+)\s*\n\s*goarch:\s*(\S+)", text
        )
    }
    if not matrix:
        failures.append(
            f"{RELEASE_WORKFLOW}: no platform matrix found — the release must build every "
            f"supported platform, not one of them"
        )
    else:
        for goos, goarch in sorted(RELEASE_PLATFORMS - matrix):
            failures.append(
                f"{RELEASE_WORKFLOW}: the matrix does not build {goos}/{goarch} — a user on "
                f"that platform has no download"
            )

    if "sha256sum" not in active or "checksums.txt" not in active:
        failures.append(
            f"{RELEASE_WORKFLOW}: no checksum step — a release without `checksums.txt` asks "
            f"the user to trust an archive they cannot verify"
        )
    if "gh release create" not in active:
        failures.append(
            f"{RELEASE_WORKFLOW}: no `gh release create` — the run builds archives but never "
            f"publishes them, so the release page stays empty"
        )
    if "contents: write" not in active:
        failures.append(
            f"{RELEASE_WORKFLOW}: no `contents: write` permission — the job cannot create the "
            f"release it is supposed to publish"
        )
    if "if-no-files-found: error" not in text:
        failures.append(
            f"{RELEASE_WORKFLOW}: the artifact upload tolerates an empty result — a build that "
            f"produced no archive would report success and publish a hole"
        )
    if "Skipped is not passed" not in text:
        failures.append(
            f"{RELEASE_WORKFLOW}: does not state that a skipped run is not a passed run — a "
            f"release that did not run published nothing"
        )
    return failures


def check_go_component_ships_a_release_pipeline() -> list[str]:
    """The Go component fragment must build every platform, package it, and checksum it.

    The release workflow calls `make release-bin`; a fragment without that
    target makes the workflow fail on the first run, in a project that copied
    the template and never looked at it. The platform list is compared with
    the workflow's matrix, so the two cannot disagree about what a release
    contains.
    """
    path = ROOT / "templates/components/makefile.component-go"
    if not path.exists():
        return ["templates/components/makefile.component-go: missing"]

    text = path.read_text()
    failures: list[str] = []

    for target in ("release:", "release-bin:", "checksums:"):
        if target not in text:
            failures.append(
                f"templates/components/makefile.component-go: no `{target[:-1]}` target — the "
                f"release workflow and `make release` call it"
            )

    platforms = set()
    match = re.search(r"^PLATFORMS \?= (.+)$", text, re.MULTILINE)
    if not match:
        failures.append(
            "templates/components/makefile.component-go: no `PLATFORMS` list — the fragment "
            "does not say which platforms a release contains"
        )
    else:
        for entry in match.group(1).split():
            if "/" in entry:
                goos, goarch = entry.split("/", 1)
                platforms.add((goos, goarch))

    for goos, goarch in sorted(RELEASE_PLATFORMS - platforms):
        failures.append(
            f"templates/components/makefile.component-go: PLATFORMS does not include "
            f"{goos}/{goarch} — the release workflow builds it, and the fragment must package it"
        )

    if "CGO_ENABLED=0" not in text:
        failures.append(
            "templates/components/makefile.component-go: no `CGO_ENABLED=0` — a cgo binary built "
            "for one platform does not run on another, so the cross-build is not cross"
        )
    if "-X" not in text or "VERSION_PKG" not in text:
        failures.append(
            "templates/components/makefile.component-go: no version injection — the binary would "
            "report a placeholder version instead of the release it belongs to"
        )
    if "sha256sum" not in text and "shasum" not in text:
        failures.append(
            "templates/components/makefile.component-go: no checksum step — a local release would "
            "ship archives the user cannot verify"
        )
    return failures


def check_go_component_archives_one_folder() -> list[str]:
    """Each archive must extract into a single top-level folder.

    A flat archive (`zip -j`, `tar ... -C stage .`) scatters the binary, the
    installer and the licenses into whatever directory the user ran the command
    in -- usually `~/Downloads`. The shipped `add_to_path` installers then add
    that directory to `PATH` instead of the extracted tool, and the README's
    `cd <folder>` line fails. Both files read correctly on their own, so the
    disagreement only shows up in the hands of a user who downloaded the
    archive.

    The recipe must therefore stage `<app>_<version>_<os>_<arch>/`, compress
    that folder, and assert the archive carries exactly that one top-level
    entry -- failing the build, not skipping, when it does not.
    """
    path = ROOT / "templates/components/makefile.component-go"
    if not path.exists():
        return ["templates/components/makefile.component-go: missing"]

    text = path.read_text()
    # The work is split across the build and packaging targets, so the
    # assertions below read them together: `release-bin`/`release-gui-bin` name
    # the prerequisites, `build-cli`/`build-gui` stage, `package-platform`
    # archives.
    recipe = "\n".join(
        recipe
        for recipe in (
            makefile_recipe(text, "release-bin"),
            makefile_recipe(text, "build-cli"),
            makefile_recipe(text, "build-gui"),
            makefile_recipe(text, "package-platform"),
        )
        if recipe
    )
    if not recipe:
        return [
            "templates/components/makefile.component-go: no release recipe — "
            "nothing is packaged, so there is no archive to check"
        ]

    failures: list[str] = []

    folder_lines = [line for line in recipe.splitlines() if re.search(r"\bfolder=", line)]
    folder_line = folder_lines[0] if folder_lines else ""
    if not folder_line:
        failures.append(
            "templates/components/makefile.component-go: `release-bin` does not name the "
            "folder it stages — an archive built from a bare stage directory is flat"
        )
    else:
        for token, label in (
            ("$(APP_NAME)", "APP_NAME"),
            ("$(VERSION)", "VERSION"),
        ):
            if token not in folder_line:
                failures.append(
                    f"templates/components/makefile.component-go: the staged folder name does "
                    f"not use {label} — the folder and the archive basename must agree"
                )
        for token, label in (("os", "GOOS"), ("arch", "GOARCH")):
            if not re.search(rf"\$\$?\{{?{token}\}}?", folder_line):
                failures.append(
                    f"templates/components/makefile.component-go: the staged folder name does "
                    f"not use {label} — two platforms would extract into the same folder"
                )

    zip_lines = [
        line
        for line in recipe.splitlines()
        if re.search(r"(?:^|[\s;&|(])zip\s", line) and "tops=" not in line
    ]
    if not zip_lines:
        failures.append(
            "templates/components/makefile.component-go: `release-bin` has no zip step — "
            "the Windows archive is never built"
        )
    else:
        for line in zip_lines:
            if re.search(r"(?:^|\s)-j(?:\s|$)", line):
                failures.append(
                    "templates/components/makefile.component-go: `zip -j` flattens the "
                    "archive (junk paths) — it must compress the folder, not its contents"
                )
            if not re.search(r"(?:^|\s)-{1,2}[a-zA-Z]*r", line):
                failures.append(
                    "templates/components/makefile.component-go: the zip step is not "
                    "recursive — `zip -r` is what keeps the folder in the archive"
                )

    tar_lines = [
        line
        for line in recipe.splitlines()
        if re.search(r"(?:^|[\s;&|(])tar\s", line) and "tops=" not in line
    ]
    if not tar_lines:
        failures.append(
            "templates/components/makefile.component-go: `release-bin` has no tar step — "
            "the unix archive is never built"
        )
    else:
        for line in tar_lines:
            if not re.search(r"-{1,2}[a-zA-Z]*c", line):
                failures.append(
                    "templates/components/makefile.component-go: the tar step does not "
                    "create an archive"
                )
            if "-C" not in line or "$$folder" not in line:
                failures.append(
                    "templates/components/makefile.component-go: the tar step must compress "
                    "the folder (`-C <stage> \"$$folder\"`), not the stage directory's contents"
                )

    if "tar -t" not in recipe and "zip -sf" not in recipe and "unzip -Z1" not in recipe:
        failures.append(
            "templates/components/makefile.component-go: `release-bin` never lists the "
            "archive it built — the layout is assumed, not verified"
        )
    if "exit 1" not in recipe or "tops" not in recipe:
        failures.append(
            "templates/components/makefile.component-go: `release-bin` has no failing "
            "assertion on the archive's top-level entries — a flat archive would ship"
        )

    readme = ROOT / "templates/README.md.template"
    if readme.exists():
        readme_text = readme.read_text()
        windows_row = next(
            (line for line in readme_text.splitlines() if "Expand-Archive" in line), ""
        )
        if "cd <folder>" not in windows_row:
            failures.append(
                "templates/README.md.template: the Windows install row does not `cd <folder>` "
                "— it tells the user to run the installer from the wrong directory"
            )
    return failures


def check_windows_resources_ship() -> list[str]:
    """Every Windows Go binary must carry an icon, a manifest and a version block.

    Go has no flag for any of it: the only hook is a `.syso` sitting beside the
    package being built. A fragment that builds `windows/amd64` without one
    ships an iconless console program with an empty Properties page, and nothing
    fails — the archive looks complete. The generator therefore ships, the
    fragment invokes it, the icon ships, and the `.syso` it leaves behind is
    gitignored.
    """
    failures: list[str] = []

    tool = ROOT / "templates/go/internal/tools/winres"
    if not tool.is_dir():
        failures.append(
            "templates/go/internal/tools/winres: missing — the fragment has nothing "
            "to generate the Windows resource object"
        )
    else:
        sources = sorted(tool.glob("*.go"))
        if not (tool / "main.go").exists():
            failures.append(
                "templates/go/internal/tools/winres: no main.go — the directory has no "
                "entry point to copy"
            )
        if not list(tool.glob("*_test.go")):
            failures.append(
                "templates/go/internal/tools/winres: no tests — the resource tree, manifest "
                "and version block would ship unexercised"
            )
        if not (tool / "README.md").exists():
            failures.append(
                "templates/go/internal/tools/winres: no README.md — the copy step and the "
                "flags are undocumented"
            )
        packed = []
        for path in sources:
            text = path.read_text()
            if '"github.com/' in text:
                failures.append(
                    f"{path.relative_to(ROOT)}: imports a module path — the tool must copy "
                    f"verbatim into any project, so it may import the standard library only"
                )
            packed.append(text)
        body = "\n".join(packed)
        for token, what in (
            ("RTIcon", "the icon resource"),
            ("RTManifest", "the manifest resource"),
            ("RTVersion", "the version resource"),
        ):
            if token not in body:
                failures.append(
                    f"templates/go/internal/tools/winres: nothing writes {what} — the .syso "
                    f"would carry a partial resource table"
                )

    icon = ROOT / "templates/assets/logo.png"
    if not icon.exists():
        failures.append(
            "templates/assets/logo.png: missing — `release-bin` builds Windows binaries with an "
            "icon by default, so the one icon source is part of the template"
        )
    elif not icon.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        failures.append(
            "templates/assets/logo.png: not a PNG — winres decodes PNG only, so a renamed "
            "JPEG/ICO would fail at build time"
        )

    fragment = ROOT / "templates/components/makefile.component-go"
    if not fragment.exists():
        failures.append("templates/components/makefile.component-go: missing")
    else:
        text = fragment.read_text()
        recipe = "\n".join(
            part
            for part in (
                makefile_recipe(text, "build-cli"),
                makefile_recipe(text, "build-gui"),
                makefile_recipe(text, "package-platform"),
            )
            if part
        )
        if not recipe:
            failures.append(
                "templates/components/makefile.component-go: no build recipe — "
                "nothing generates the resource object"
            )
        else:
            for token, why in (
                ("ICON ?=", "the icon variable"),
                ("WINRES ?=", "the generator variable"),
                ("-out", "writing the .syso"),
                ("-require-resources", "requiring the resources on the built binary"),
                ("-verify-console", "verifying the built binary"),
                ("GOHOSTOS", "building the generator for the host, not the target"),
                ("trap", "removing the generated .syso even when the build fails"),
            ):
                if token not in (text if token.endswith("?=") else recipe):
                    failures.append(
                        f"templates/components/makefile.component-go: no {why} — the Windows "
                        f"binary would ship without its resources, or with a stale .syso"
                    )

    ignore = ROOT / "templates/.gitignore.template"
    if ignore.exists() and "*.syso" not in ignore.read_text():
        failures.append(
            "templates/.gitignore.template: `*.syso` is not ignored — the resource object is "
            "generated between the tool run and the build, and a committed one goes stale"
        )

    return failures


def check_gui_binary_ships() -> list[str]:
    """A project that wants a window must be able to ship one without
    rediscovering the platform rules.

    The window cannot be the CLI binary: on Windows `-H windowsgui` removes the
    console the CLI needs. So the template ships a second entrypoint, the
    `.icns` writer that goes with an `.app` bundle, and a release target that
    puts both binaries in one archive — and the destination runs on any host
    because neither tool needs `iconutil` or a Windows toolchain.
    """
    failures: list[str] = []

    gui = ROOT / "templates/go/cmd/app-gui/main.go.template"
    if not gui.exists():
        failures.append(
            "templates/go/cmd/app-gui/main.go.template: missing — a project with a window has "
            "no template to copy"
        )
    else:
        text = gui.read_text()
        for token, why in (
            ("//go:build fyne", "the `fyne` build tag"),
            ("//go:embed icon.png", "the embedded icon"),
            ("SetIcon", "the window/app icon"),
            ("--version", "a check that answers before a window opens"),
            ("--help", "a usage check that answers before a window opens"),
        ):
            if token not in text:
                failures.append(
                    f"templates/go/cmd/app-gui/main.go.template: no {why} — the window binary "
                    f"would be untestable headless, or iconless"
                )

    icns = ROOT / "templates/go/internal/tools/icns"
    if not icns.is_dir():
        failures.append(
            "templates/go/internal/tools/icns: missing — a darwin archive would go without an "
            "icon the shell can read"
        )
    else:
        if not (icns / "main.go").exists():
            failures.append("templates/go/internal/tools/icns: no main.go — nothing to copy")
        if not list(icns.glob("*_test.go")):
            failures.append(
                "templates/go/internal/tools/icns: no tests — the container layout would ship "
                "unexercised"
            )
        if not (icns / "README.md").exists():
            failures.append(
                "templates/go/internal/tools/icns: no README.md — the copy step and the entry "
                "sizes are undocumented"
            )
        for source in sorted(icns.glob("*.go")):
            text = source.read_text()
            if '"github.com/' in text:
                failures.append(
                    f"{source.relative_to(ROOT)}: imports a module path — the tool must copy "
                    f"verbatim into any project"
                )
            if "icns" not in text:
                failures.append(
                    f"{source.relative_to(ROOT)}: does not write the `icns` magic — the file "
                    f"would not be a macOS icon container"
                )

    fragment = ROOT / "templates/components/makefile.component-go"
    if not fragment.exists():
        failures.append("templates/components/makefile.component-go: missing")
    else:
        text = fragment.read_text()
        for token, why in (
            ("GUI_NAME ?=", "the GUI binary name"),
            ("GUI_PACKAGE ?=", "the GUI package path"),
            ("GUI_BINARY ?=", "the prebuilt-window hand-off the cross job needs"),
            ("release-gui-bin", "a target that builds both binaries"),
            ("GUI_LDFLAGS += -H windowsgui", "the Windows GUI subsystem link"),
            ("CGO_ENABLED=1", "a CGO build for the window"),
            ("-verify", "verification of the built window"),
            ("icon.icns", "the macOS icon in the bundle"),
            (".desktop", "the Linux desktop entry"),
        ):
            if token not in text:
                failures.append(
                    f"templates/components/makefile.component-go: no {why} — a window would ship "
                    f"without it, and the CLI archive would be the only one"
                )

    ignore = ROOT / "templates/.gitignore.template"
    if ignore.exists():
        ignore_text = ignore.read_text()
        for token, why in (
            ("cmd/*-gui/icon.png", "the generated window icon"),
            ("cmd/*-gui/zz_version_generated.go", "the version fyne-cross cannot receive through -ldflags"),
        ):
            if token not in ignore_text:
                failures.append(
                    f"templates/.gitignore.template: `{token}` is not ignored — {why} is a "
                    f"generated file that would be committed and make the tree look modified"
                )

    return failures


def check_release_archives_are_verified() -> list[str]:
    """Every archive must be inspected before it can be published.

    The build checks the archive it just wrote, but nothing else looks at the
    artifact: a zip that lost a binary, a macOS build inside the Windows
    archive, a `..` member or a binary from an uncommitted tree all reach the
    release upload. `verify-release` reads the finished archives and fails the
    build, and the workflows hand it the commit the release claims.
    """
    failures: list[str] = []

    tool = ROOT / "templates/go/internal/tools/winres"
    if not (tool / "archive.go").exists():
        failures.append(
            "templates/go/internal/tools/winres/archive.go: missing — nothing reads the "
            "archives a release is about to publish"
        )
    else:
        text = (tool / "archive.go").read_text()
        if '"debug/buildinfo"' not in text:
            failures.append(
                "templates/go/internal/tools/winres/archive.go: no `debug/buildinfo` — the "
                "provenance check would need a `go` subprocess and would not run on a binary "
                "for another OS"
            )
        if "unsafeMember" not in text:
            failures.append(
                "templates/go/internal/tools/winres/archive.go: no unsafe-member check — an "
                "archive with `..` or an absolute path would be published"
            )
    if not (tool / "archive_test.go").exists():
        failures.append(
            "templates/go/internal/tools/winres/archive_test.go: missing — the archive rules "
            "would ship unexercised"
        )
    main = tool / "main.go"
    if main.exists() and "-verify-archives" not in main.read_text():
        failures.append(
            "templates/go/internal/tools/winres/main.go: no `-verify-archives` mode — the "
            "fragment has no way to run the check"
        )

    fragment = ROOT / "templates/components/makefile.component-go"
    if not fragment.exists():
        failures.append("templates/components/makefile.component-go: missing")
    else:
        text = fragment.read_text()
        recipe = makefile_recipe(text, "verify-release")
        if recipe is None:
            failures.append(
                "templates/components/makefile.component-go: no `verify-release` target"
            )
        else:
            for token, why in (
                ("-verify-archives", "the archive check"),
                ("-app", "the binary name every archive must carry"),
                ("PROVENANCE_COMMIT", "the commit the release claims"),
                ("exit 1", "a failure when the verifier is missing"),
            ):
                if token not in recipe:
                    failures.append(
                        f"templates/components/makefile.component-go: `verify-release` has no "
                        f"{why}"
                    )
        for target in ("release-bin", "release-gui-bin"):
            lines = [line for line in text.splitlines() if line.startswith(target + ":")]
            if not any("verify-release" in line for line in lines):
                failures.append(
                    f"templates/components/makefile.component-go: `{target}` does not run "
                    f"`verify-release` — an unverified archive would ship"
                )
        for token in ("PROVENANCE_COMMIT ?=", "VERIFY_FILES ?="):
            if token not in text:
                failures.append(
                    f"templates/components/makefile.component-go: missing `{token}` — the "
                    f"inputs the verification needs are not exposed"
                )

    for rel in (
        "templates/.github/workflows/release.go.yml.template",
        "templates/.github/workflows/release.go-gui.yml.template",
    ):
        path = ROOT / rel
        if not path.exists():
            continue
        text = path.read_text()
        if "PROVENANCE_COMMIT" not in text:
            failures.append(
                f"{rel}: does not pass `PROVENANCE_COMMIT` — the provenance check never runs "
                f"in the release that publishes"
            )
        if 'commit=$(git rev-list -n 1 "${tag}")' not in text:
            failures.append(
                f"{rel}: the guard does not output the tagged commit — the build has no "
                f"revision to verify against"
            )

    return failures


def check_readme_points_at_releases() -> list[str]:
    """The README template must link to the releases page where the binaries live.

    A README that documents the code but not the download leaves the reader
    hunting through the source for a binary that is published. The link
    belongs in the `## Repository` section, which every project keeps, rather
    than in an optional block a project is free to delete.
    """
    path = ROOT / "templates/README.md.template"
    if not path.exists():
        return ["templates/README.md.template: missing"]

    text = path.read_text()
    failures: list[str] = []

    if "<github-repo-url>/releases" not in text:
        failures.append(
            "templates/README.md.template: no `<github-repo-url>/releases` link — a reader is "
            "not told where the published binaries are"
        )
    else:
        section = re.search(r"^## Repository\s*$(.*?)(?=^## )", text, re.MULTILINE | re.DOTALL)
        if section is None:
            failures.append("templates/README.md.template: no `## Repository` section")
        elif "/releases" not in section.group(1):
            failures.append(
                "templates/README.md.template: the releases link is not in the `## Repository` "
                "section — an optional block a project may delete is not a place a reader can rely on"
            )
    return failures


def check_branch_gate_enforces_documented_branch_model() -> list[str]:
    """The shipped branch gate must enforce the branch types the docs describe.

    The branch model is documented in `AGENTS.md` and `workflow.md`: feature
    branches merge into `dev`, and `dev` merges into `main` as a release. A
    gate whose regex nobody compares against that list is a gate that rejects
    the project's own convention — the copy this one was modelled on accepts
    `feature|fix|hotfix`, and a naive port of it fails every `feat/` branch
    this library documents.

    The main pattern is the other half of the trap: the release pull request
    runs `dev` → `main`, so its *head* branch is `dev` itself. A main pattern
    that demands a `release/` prefix blocks the library's own release flow,
    and the one place it shows up is a release nobody can cut.
    """
    failures: list[str] = []
    gate_rel = "templates/.github/workflows/branch-gate.yml.template"
    gate_path = ROOT / gate_rel
    if not gate_path.exists():
        return [f"{gate_rel}: missing — the branch model is documented but not enforced"]

    # The documented branch types are the source of truth. Read them from the
    # reference `AGENTS.md` and the template it is copied from, rather than
    # hardcoding the list here, so a change to the convention has to be made in
    # one place -- and so this check fails loudly if the line it reads is ever
    # reworded, instead of comparing against a stale copy of it.
    documented_by_tier: dict[str, set[str]] = {}
    for rel in ("AGENTS.md", "templates/AGENTS.md.template"):
        for line in (ROOT / rel).read_text().splitlines():
            if "Branch types:" in line:
                documented_by_tier[rel] = set(re.findall(r"`([a-z][a-z0-9-]*)/`", line))
                break
    if not documented_by_tier:
        return [
            "AGENTS.md: no `Branch types:` line found — this check compares the gate "
            "against the documented branch types, and with none to compare it would "
            "pass on any gate at all"
        ]
    for rel, types in documented_by_tier.items():
        if not types:
            return [
                f"{rel}: the `Branch types:` line names no branch type — this check "
                f"compares the gate against the documented list, and with none to "
                f"compare it would pass on any gate at all"
            ]
    tiers = list(documented_by_tier.values())
    if any(types != tiers[0] for types in tiers[1:]):
        failures.append(
            "AGENTS.md and templates/AGENTS.md.template document different branch types — "
            "the gate can only enforce one list, so the two tiers have to agree on it"
        )
    documented = set().union(*tiers)

    env_block = top_level_block(gate_path.read_text(), "env:")
    if env_block is None:
        return [f"{gate_rel}: no top-level `env:` block — the branch patterns are not there"]

    def pattern_of(key: str) -> str | None:
        match = re.search(rf"(?m)^\s+{key}:\s*'([^']*)'", env_block)
        return match.group(1) if match else None

    dev_pattern = pattern_of("DEV_BRANCH_PATTERN")
    main_pattern = pattern_of("MAIN_BRANCH_PATTERN")

    if dev_pattern is None:
        failures.append(f"{gate_rel}: no `DEV_BRANCH_PATTERN` — the gate does not say which branches may target `dev`")
    else:
        try:
            accepts = {
                branch_type: re.match(dev_pattern, f"{branch_type}/1-example") is not None
                for branch_type in documented
            }
        except re.error as exc:
            failures.append(f"{gate_rel}: `DEV_BRANCH_PATTERN` is not a valid regular expression: {exc}")
        else:
            for branch_type, ok in sorted(accepts.items()):
                if not ok:
                    failures.append(
                        f"{gate_rel}: `DEV_BRANCH_PATTERN` does not accept the documented "
                        f"`{branch_type}/` branch type — a gate that rejects the project's own "
                        f"convention blocks every PR it is meant to guard"
                    )
        if "[0-9]+" not in dev_pattern:
            failures.append(
                f"{gate_rel}: `DEV_BRANCH_PATTERN` does not require an issue number — the "
                f"branch naming convention is `<type>/<issue-number>-<slug>`, and without the "
                f"number the branch-to-issue link is optional"
            )
        # The other direction: the gate must not accept a branch type the
        # project no longer documents. A gate that is a superset of the
        # documented model is stale — it still permits a type nobody uses,
        # which is how a gate quietly stops describing the model it enforces.
        group = re.search(r"\(([^()]*)\)", dev_pattern)
        if group is None:
            failures.append(
                f"{gate_rel}: `DEV_BRANCH_PATTERN` does not name its branch types in a "
                f"single group — without one the accepted types cannot be compared against "
                f"the documented list, and the check would pass on any superset"
            )
        else:
            accepted = {alt for alt in group.group(1).split("|") if alt}
            for extra in sorted(accepted - documented):
                failures.append(
                    f"{gate_rel}: `DEV_BRANCH_PATTERN` accepts `{extra}/`, which the "
                    f"documented branch types do not include — a gate that is a superset of "
                    f"the model is stale"
                )

    if main_pattern is None:
        failures.append(f"{gate_rel}: no `MAIN_BRANCH_PATTERN` — the gate does not say which branches may target `main`")
    else:
        try:
            accepts_dev = re.match(main_pattern, "dev") is not None
            rejects_feature = re.match(main_pattern, "feat/1-example") is None
        except re.error as exc:
            failures.append(f"{gate_rel}: `MAIN_BRANCH_PATTERN` is not a valid regular expression: {exc}")
        else:
            if not accepts_dev:
                failures.append(
                    f"{gate_rel}: `MAIN_BRANCH_PATTERN` does not accept `dev` — the release "
                    f"pull request runs `dev` → `main`, so `dev` is its head branch, and a "
                    f"pattern that rejects it blocks the library's own release flow"
                )
            if not rejects_feature:
                failures.append(
                    f"{gate_rel}: `MAIN_BRANCH_PATTERN` accepts a feature branch — feature "
                    f"branches merge into `dev`, not straight into `main`"
                )
    return failures


def check_apache_license_template_is_complete() -> list[str]:
    """The Apache-2.0 template must carry the whole license, not a truncated copy.

    A copy that stops at section 9 is easy to miss: the terms read complete,
    the file opens correctly, and every automated check that only looks for
    "Apache License" passes. What is missing is the `END OF TERMS AND
    CONDITIONS` marker and the appendix — and the appendix is where the
    boilerplate notice and the copyright line live. Ship that truncation and a
    project attributes its dependencies with a license that stops mid-document.

    So the check is structural: every numbered section, the end marker, and
    the appendix have to be present, and the appendix's copyright line has to
    carry the template's placeholders rather than the bracketed fields the
    upstream text ships with.
    """
    rel = "templates/LICENSE-APACHE.template"
    path = ROOT / rel
    if not path.exists():
        return [f"{rel}: missing"]

    text = path.read_text()
    failures: list[str] = []
    required = [
        "Apache License",
        "Version 2.0, January 2004",
        "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION",
        "1. Definitions.",
        "2. Grant of Copyright License.",
        "3. Grant of Patent License.",
        "4. Redistribution.",
        "5. Submission of Contributions.",
        "6. Trademarks.",
        "7. Disclaimer of Warranty.",
        "8. Limitation of Liability.",
        "9. Accepting Warranty or Additional Liability.",
        "END OF TERMS AND CONDITIONS",
        "APPENDIX: How to apply the Apache License to your work.",
    ]
    for marker in required:
        if marker not in text:
            failures.append(
                f"{rel}: does not contain {marker!r} — the license text is truncated, and "
                f"the missing part is where the attribution boilerplate lives"
            )
    if "Copyright <year> <copyright-holder>" not in text:
        failures.append(
            f"{rel}: the appendix does not carry the filled-in copyright line — the upstream "
            f"text ships `Copyright [yyyy] [name of copyright owner]`, and a template that "
            f"keeps the brackets gives every project that copies it an unresolved field"
        )
    return failures


def check_license_templates_ship_their_attribution() -> list[str]:
    """A NOTICE file must ship with the license text it attributes.

    Apache-2.0 section 4 requires the attribution notices of the licenses it
    governs to be reproduced in the distribution. A NOTICE that names an
    Apache-licensed dependency without the Apache-2.0 text beside it is half
    that obligation — and it is the half that gets forgotten, because the
    NOTICE is small and the license file is long, so only the NOTICE ends up
    in the release archive.
    """
    failures: list[str] = []
    notice = ROOT / "templates/NOTICE.template"
    apache = ROOT / "templates/LICENSE-APACHE.template"
    if not notice.exists():
        failures.append("templates/NOTICE.template: missing — the attribution file for Apache-licensed dependencies is not shipped")
    if not apache.exists():
        failures.append("templates/LICENSE-APACHE.template: missing — the license text a NOTICE attributes to is not shipped")
    if notice.exists() and apache.exists():
        if "Apache License, Version 2.0" not in notice.read_text():
            failures.append(
                "templates/NOTICE.template: does not name the Apache License, Version 2.0 — "
                "a NOTICE that attributes a dependency without naming the license version "
                "does not discharge the attribution duty it exists to discharge"
            )
    return failures


def check_license_default_is_proprietary() -> list[str]:
    """A new project starts closed; opening it later is the maintainer's call.

    The shipped default used to be MIT. That grants irrevocable permissions
    from the first commit — before the project has a stable release, a settled
    interface, or any reason to make the grant. Tightening terms afterwards is
    not possible for the copies already published. Starting proprietary costs
    nothing to relax later, because the copyright holder owns all
    contributions and can relicense at the release they choose (eznit is the
    reference project whose author made exactly that decision).

    So the check is two-sided: the default must carry the proprietary notice
    and must NOT carry an open-source grant, while the MIT text must still ship
    complete — a switch that has to retype the license is a switch that gets
    postponed, and a truncated MIT copy is a broken license that still reads
    like one.
    """
    failures: list[str] = []

    default = ROOT / "templates/LICENSE.template"
    if not default.exists():
        failures.append("templates/LICENSE.template: missing — a copied project ships no license at all")
    else:
        text = default.read_text()
        if "All rights reserved" not in text:
            failures.append(
                "templates/LICENSE.template: does not carry `All rights reserved` — the "
                "default is meant to be proprietary"
            )
        if "Copyright (c) <year> <copyright-holder>" not in text:
            failures.append(
                "templates/LICENSE.template: the copyright line does not carry the "
                "`<year>`/`<copyright-holder>` placeholders — a copied project ships an "
                "unresolved or empty attribution"
            )
        for grant in ("Permission is hereby granted", "MIT License"):
            if grant in text:
                failures.append(
                    f"templates/LICENSE.template: contains {grant!r} — the default grants "
                    f"open-source permissions from the first commit, and that cannot be "
                    f"taken back. `templates/LICENSE-MIT.template` is the opt-in"
                )

    mit = ROOT / "templates/LICENSE-MIT.template"
    if not mit.exists():
        failures.append(
            "templates/LICENSE-MIT.template: missing — the open-source step has no license "
            "to swap in, and a maintainer would have to retype it"
        )
    else:
        text = mit.read_text()
        for needed in (
            "MIT License",
            "Copyright (c) <year> <copyright-holder>",
            "Permission is hereby granted",
            "THE SOFTWARE IS PROVIDED \"AS IS\"",
            "OTHER DEALINGS IN THE",
            "SOFTWARE.",
        ):
            if needed not in text:
                failures.append(
                    f"templates/LICENSE-MIT.template: does not contain {needed!r} — the MIT "
                    f"text is incomplete, and a truncated license still reads like one"
                )

    agents = ROOT / "templates/AGENTS.md.template"
    if agents.exists() and "LICENSE-MIT" not in agents.read_text():
        failures.append(
            "templates/AGENTS.md.template: does not mention `LICENSE-MIT` — the switch from "
            "proprietary to open-source is documented nowhere the agent reads"
        )
    return failures


def check_readme_points_at_a_shipped_license() -> list[str]:
    """A license link in the README template must resolve to a shipped file.

    The README template carries a license badge and a `See [LICENSE](LICENSE)`
    footer. Both point at a file in the project root — a file the reader will
    look for, and one the template has to provide. A template that links to a
    LICENSE it never ships produces a project with a broken link and a missing
    license, and the link is the only evidence either is wrong.

    The license *name* in that section has to be a placeholder the copying
    tooling recognises. The convention everywhere else in this library is
    `<lowercase-hyphenated>`; a token like `<License name>` breaks it, and a
    copy that leaves it in place ships a README whose license line reads
    `<License name>` to every reader.
    """
    failures: list[str] = []
    readme = ROOT / "templates/README.md.template"
    license_template = ROOT / "templates/LICENSE.template"
    if not readme.exists():
        return ["templates/README.md.template: missing"]
    if not license_template.exists():
        return [
            "templates/LICENSE.template: missing — the README template links to a LICENSE "
            "file that the library never ships, so a copied project has a broken link and "
            "no license at all"
        ]

    text = readme.read_text()
    section = re.search(r"^## License\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if section is None:
        failures.append("templates/README.md.template: no `## License` section — the reader is never told how the project is licensed")
        return failures

    for token in re.findall(r"<[^>\n]{1,60}>", section.group(1)):
        if not re.fullmatch(r"<[a-z][a-z0-9-]*>", token):
            failures.append(
                f"templates/README.md.template: the license section uses {token!r}, which is "
                f"not the documented placeholder shape — the convention is "
                f"`<lowercase-hyphenated>`, and a token the copying tooling does not "
                f"recognise is left in the published README"
            )
    return failures


def check_branch_gate_guidance_ships_in_both_tiers() -> list[str]:
    """The branch-gate guidance must be in the reference and in the template.

    A gate that ships as a workflow file but is documented in neither tier is
    a file nobody knows to turn on — and a check nothing points at is a check
    that never runs.

    The guidance also has to carry the two facts that make it usable. The first
    is that a gate is not a lock: a required status check can be overridden by
    an administrator, so a project that believes the gate protects it believes
    something false. The second is that requiring the CI check on `dev` blocks
    every pull request forever, because CI runs on release pull requests only
    — a required check that never runs is a pull request that never merges.
    """
    failures: list[str] = []
    for rel in ("AGENTS.md", "templates/AGENTS.md.template"):
        path = ROOT / rel
        if not path.exists():
            failures.append(f"{rel}: missing")
            continue
        text = path.read_text()
        if "branch-gate" not in text:
            failures.append(
                f"{rel}: does not mention the branch gate — the workflow ships, but nothing "
                f"in the file a reader consults says to turn it on"
            )
        if "guard rail, not a lock" not in text:
            failures.append(
                f"{rel}: does not say the gate is a guard rail and not a lock — a required "
                f"check an administrator can override is not protection, and describing it as "
                f"one leaves the project believing it is protected when it is not"
            )
        if "required check that never runs" not in text:
            failures.append(
                f"{rel}: does not warn against requiring the CI check on `dev` — CI runs on "
                f"release pull requests only, so that requirement leaves every pull request "
                f"waiting forever"
            )
    return failures


# --------------------------------------------------------------------------
# A shipped gate must fail when the check behind it fails.
# --------------------------------------------------------------------------

# The phrases a gate uses to admit that its checks did not run. A gate that
# skipped its work has to say so AND fail: "skipped is not passed".
SKIPPED_GATE_MARKERS = ("did not run", "nothing was checked")


def makefile_recipe(text: str, target: str) -> str | None:
    """Return a Makefile target's recipe, or None when the target has none.

    A recipe is the tab-indented block under a target's rule. The block ends
    at the first line that is not tab-indented, so the next target's recipe
    is never swept into this one, and a `$(shell ...)` in a variable
    assignment is never mistaken for part of a recipe.
    """
    recipe: list[str] = []
    capturing = False
    for line in text.splitlines():
        if capturing:
            if line.startswith("\t"):
                recipe.append(line)
            else:
                break
        elif re.match(rf"^{re.escape(target)}\s*:", line):
            capturing = True
    return "\n".join(recipe) if recipe else None


def check_shipped_gates_cannot_swallow_failures() -> list[str]:
    """A shipped gate must fail when the check behind it fails.

    Four ways a shipped gate reports a pass it never earned, all of them
    silent because the command still exits 0:

    - `|| true` — the check's failure is discarded;
    - `2>/dev/null` — the reason for the failure is thrown away, so even a
      gate that fails shows the reader nothing;
    - a skip branch that prints "skipping" and exits 0 — nothing ran, and
      the run reads as green;
    - an aggregator that returns the status of its last component — a backend
      that fails followed by a frontend that passes reports a green
      `make check`.

    The first three shipped in the per-stack CI templates and the component
    fragments, the fourth in the root Makefile template. A gate that cannot
    fail is worse than no gate: it is reported as passing.
    """
    failures: list[str] = []

    def scan(rel: str, label: str, text: str) -> None:
        if re.search(r"\|\|\s*true\b", text):
            failures.append(
                f"{rel}: {label} contains `|| true` — the check's failure is discarded, so a "
                f"red suite is reported as a pass"
            )
        if "2>/dev/null" in text:
            failures.append(
                f"{rel}: {label} sends stderr to /dev/null — the reason for a failure is "
                f"hidden, so a reader cannot tell what broke"
            )

    # 1. Every shipped workflow step.
    for path in sorted(glob.glob(str(ROOT / "templates/.github/workflows/*.yml*"))):
        rel = os.path.relpath(path, ROOT)
        active = extract_active_yaml_block(Path(path).read_text(), "jobs:")
        if not active.strip():
            failures.append(f"{rel}: no active `jobs:` block — the workflow cannot run")
            continue
        scan(rel, "an active step", active)

    # 2. Every component fragment: a `check` recipe that cannot fail.
    #    A message that admits the checks did not run must be followed by a
    #    non-zero exit *in the same shell branch*. Searching the whole recipe
    #    is too loose: an `exit 1` belonging to a different branch would
    #    satisfy it, and the branch that skipped the work would still exit 0.
    pattern = "(?:" + "|".join(re.escape(marker) for marker in SKIPPED_GATE_MARKERS) + ")"
    branch_end = re.compile(r"\b(?:elif|else|fi)\b")
    for path in sorted(glob.glob(str(ROOT / "templates/components/makefile.component-*"))):
        rel = os.path.relpath(path, ROOT)
        recipe = makefile_recipe(Path(path).read_text(), "check")
        if recipe is None:
            failures.append(f"{rel}: no `check` recipe — a component without a gate is not a gate")
            continue
        scan(rel, "its `check` recipe", recipe)
        for match in re.finditer(pattern, recipe):
            window = recipe[match.start():]
            boundary = branch_end.search(window)
            if boundary:
                window = window[: boundary.start()]
            if not re.search(r"\bexit\s+[1-9][0-9]*\b", window):
                failures.append(
                    f"{rel}: `check` says its checks did not run but does not exit non-zero in "
                    f"that branch — a skipped gate reads as a pass"
                )

    # 3. The root aggregator: it must collect a component's failure and
    #    return it, not return the status of its last iteration.
    rel = "templates/Makefile.template"
    recipe = makefile_recipe((ROOT / rel).read_text(), "check")
    if recipe is None:
        failures.append(f"{rel}: no `check` recipe — the root Makefile has no gate")
    else:
        scan(rel, "its `check` recipe", recipe)
        calls = re.findall(r"\$\(MAKE\)[^;]*", recipe)
        if not calls:
            failures.append(f"{rel}: `check` runs no component's checks — the root gate is empty")
        for call in calls:
            collected = re.search(r"\|\|\s*([A-Za-z_][A-Za-z0-9_]*)=1\b", call)
            if not collected:
                failures.append(
                    f"{rel}: `check` runs `{call.strip()}` without collecting its status — the "
                    f"exit status of a `for` loop is its LAST iteration's, so a backend that "
                    f"fails followed by a frontend that passes reports a green run"
                )
                continue
            variable = collected.group(1)
            if not re.search(rf"exit\s+\$\${re.escape(variable)}\b", recipe):
                failures.append(
                    f"{rel}: `check` collects failures into `${variable}` but does not return it "
                    f"— the gate reports success after a component failed"
                )

    # 4. The reference Makefile in this repo models the shipped one, so its
    #    `check` recipe is held to the same rule.
    rel = "Makefile"
    recipe = makefile_recipe((ROOT / rel).read_text(), "check")
    if recipe is None:
        failures.append(f"{rel}: no `check` recipe")
    else:
        scan(rel, "its `check` recipe", recipe)

    return failures


def check_release_template_has_curated_header() -> list[str]:
    paths = sorted(glob.glob("templates/.github/workflows/release*.yml*"))
    if not paths:
        return ["templates/.github/workflows/: no release workflow template found"]
    failures: list[str] = []
    for rel in paths:
        text = (ROOT / rel).read_text()
        if "--generate-notes" in text and "release-notes.sh" not in text:
            failures.append(f"{rel}: relies on --generate-notes which misses squash-merged PRs — use scripts/release-notes.sh")
        if "release-notes.sh" not in text:
            failures.append(f"{rel}: must invoke scripts/release-notes.sh")
        for token in ["@VERSION@", "@COMMIT@", "@RUN@"]:
            if token not in text:
                failures.append(f"{rel}: missing placeholder {token}")
        if "Download" not in text or "Verify" not in text:
            failures.append(f"{rel}: missing Download/Verify sections")
        if "Skipped is not passed" not in text:
            failures.append(f"{rel}: must state skipped is not passed")
    return failures


def check_gui_release_workflow_matrix() -> list[str]:
    """The GUI release workflow must build each platform on a runner that can.

    A window is a CGO build, so the four targets with a matching OS runner link
    it there; `linux/arm64` and `windows/arm64` have no cross toolchain on a
    stock image, so `gui-cross` builds them with `fyne-cross` inside its Docker
    image and hands the result to `make release-gui-bin` through `GUI_BINARY`.
    Copying the CLI workflow's `ubuntu-latest` matrix produces six console
    archives and a green run.
    """
    path = ROOT / "templates/.github/workflows/release.go-gui.yml.template"
    if not path.exists():
        return [
            "templates/.github/workflows/release.go-gui.yml.template: missing — a project "
            "with a window has no release workflow that can build one"
        ]

    text = path.read_text()
    failures: list[str] = []

    for token, why in (
        ("make release-gui-bin", "the CLI + GUI build"),
        ("fyne-cross", "a cross build for the two arm64 targets"),
        ("GUI_BINARY", "the prebuilt window the cross job packages"),
        ("windows-latest", "a native Windows build and smoke run"),
        ("macos-latest", "a native macOS build"),
        ("macos-15-intel", "a native macOS amd64 build (the arm64 runner cannot link one)"),
    ):
        if token not in text:
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: no {why} "
                f"(`{token}`) — a window would silently be missing from the release"
            )

    def job_rows(job: str) -> list[tuple[str, str]]:
        block = re.search(rf"(?ms)^  {job}:\s*$\n(.*?)(?=^  [a-z-]+:\s*$|\Z)", text)
        if not block:
            return []
        return re.findall(
            r"(?ms)^\s*-\s+platform:\s*(\S+)\n(.*?)(?=^\s*-\s+platform:|\Z)", block.group(1)
        )

    seen: dict[str, str] = {}

    for platform, body in job_rows("build"):
        runner = re.search(r"(?m)^\s*runner:\s*(\S+)", body)
        goos = re.search(r"(?m)^\s*goos:\s*(\S+)", body)
        gui = re.search(r"(?m)^\s*gui:\s*(\S+)", body)
        if not (runner and goos and gui):
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: matrix row "
                f"{platform} is missing runner/goos/gui"
            )
            continue
        seen[platform] = "gui"
        if gui.group(1) != "true":
            continue
        expected = {"windows": "windows-", "darwin": "macos-", "linux": "ubuntu-"}[goos.group(1)]
        if not runner.group(1).startswith(expected):
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: {platform} is a "
                f"CGO build but runs on {runner.group(1)} — the {goos.group(1)} window is "
                f"linked on a {expected}* runner, not cross-compiled"
            )

    cross = re.search(r"(?ms)^  gui-cross:\s*$\n(.*?)(?=^  [a-z-]+:\s*$|\Z)", text)
    if not cross:
        failures.append(
            "templates/.github/workflows/release.go-gui.yml.template: no `gui-cross` job — "
            "the two arm64 targets would ship without a window"
        )
    else:
        for token, why in (
            ("fyne-cross", "a fyne-cross invocation"),
            ("-arch", "the target architecture"),
            ("GUI_BINARY", "the hand-off to `make release-gui-bin`"),
            ("zz_version_generated.go", "a version injected without -ldflags"),
            ("make gui-icon", "the icon copy fyne-cross needs before it compiles"),
        ):
            if token not in cross.group(1):
                failures.append(
                    f"templates/.github/workflows/release.go-gui.yml.template: `gui-cross` has "
                    f"no {why} — the cross-built window would be unversioned or unpackaged"
                )

    for platform, body in job_rows("gui-cross"):
        runner = re.search(r"(?m)^\s*runner:\s*(\S+)", body)
        target = re.search(r"(?m)^\s*target:\s*(\S+)", body)
        goos = re.search(r"(?m)^\s*goos:\s*(\S+)", body)
        if not (runner and target and goos):
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: gui-cross row "
                f"{platform} is missing runner/target/goos"
            )
            continue
        seen[platform] = "cross"
        if not runner.group(1).startswith("ubuntu-"):
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: {platform} is built "
                f"with fyne-cross, which needs a Docker-capable Ubuntu runner, not "
                f"{runner.group(1)}"
            )
        if target.group(1) != goos.group(1):
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: {platform} targets "
                f"{target.group(1)} but packages {goos.group(1)}"
            )

    for platform in ("linux-amd64", "linux-arm64", "windows-amd64", "windows-arm64", "darwin-amd64", "darwin-arm64"):
        if platform not in seen:
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: no matrix row for "
                f"{platform} — the release would omit a platform a user can download"
            )

    for platform in ("linux-arm64", "windows-arm64"):
        if seen.get(platform) != "cross":
            failures.append(
                f"templates/.github/workflows/release.go-gui.yml.template: {platform} is not in "
                f"`gui-cross` — a window for it needs fyne-cross, which only that job runs"
            )

    smoke = re.search(r"(?ms)^  smoke:\s*$\n(.*?)(?=^  [a-z-]+:\s*$)", text)
    if not smoke:
        failures.append(
            "templates/.github/workflows/release.go-gui.yml.template: no `smoke` job — a "
            "window that will not start on Windows would ship"
        )
    else:
        body = smoke.group(1)
        for token, why in (
            ("windows-latest", "a Windows runner"),
            ("--version", "a version check on the CLI"),
            ("--help", "a load check on the window"),
        ):
            if token not in body:
                failures.append(
                    f"templates/.github/workflows/release.go-gui.yml.template: the smoke job "
                    f"has no {why} (`{token}`)"
                )

    publish = re.search(r"(?ms)^  publish:\s*$\n(.*?)(?=^  [a-z-]+:\s*$|\Z)", text)
    if publish:
        needs = re.search(r"(?m)^    needs:\s*(.+)$", publish.group(1))
        if not needs:
            failures.append(
                "templates/.github/workflows/release.go-gui.yml.template: `publish` declares no "
                "`needs` — it could run before the platforms are built"
            )
        else:
            for dependency in ("build", "gui-cross", "smoke"):
                if dependency not in needs.group(1):
                    failures.append(
                        f"templates/.github/workflows/release.go-gui.yml.template: `publish` does "
                        f"not need `{dependency}` — a failed {dependency} job would still "
                        f"publish the archives"
                    )
    else:
        failures.append(
            "templates/.github/workflows/release.go-gui.yml.template: no `publish` job"
        )

    return failures


def check_workflow_jobs_declare_a_name() -> list[str]:
    failures: list[str] = []
    for path in sorted(glob.glob(str(ROOT / "templates/.github/workflows/*.yml*"))):
        rel = os.path.relpath(path, ROOT)
        text = Path(path).read_text()
        active = extract_active_yaml_block(text, "jobs:")
        if not active.strip():
            continue
        # job keys at indent 2
        for m in re.finditer(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", active):
            job_id = m.group(1)
            start = m.end()
            # find next job key or end
            m2 = re.search(r"(?m)^  [A-Za-z0-9_-]+:\s*$", active[start:])
            end = start + m2.start() if m2 else len(active)
            block = active[start:end]
            # look for name: at job level (indent 4)
            if not re.search(r"(?m)^    name:\s+", block):
                failures.append(f"{rel}: job '{job_id}' has no explicit name — required status checks match job names")
    return failures


def check_contributing_ships() -> list[str]:
    failures: list[str] = []
    for rel in ["CONTRIBUTING.md", "templates/CONTRIBUTING.md.template"]:
        if not (ROOT / rel).exists():
            failures.append(f"{rel}: missing")
    # README template should link to CONTRIBUTING
    rel = "templates/README.md.template"
    if (ROOT / rel).exists():
        text = (ROOT / rel).read_text()
        if "CONTRIBUTING" not in text:
            failures.append(f"{rel}: should link to CONTRIBUTING")
    return failures

def check_sandbox_starts_cleanly() -> list[str]:
    """Three bugs every project built from the sandbox hit, held shut.

    - Codex from its npm package. The release tarball's single executable signs
      in, but `make codex-auto` then exits: the background server needs the
      rest of the package (`codex-code-mode-host`, the bundled `rg`, the package
      root the npm launcher passes in).
    - A stopped sandbox started for an agent or a shell gets the start marker,
      or the entrypoint only sleeps and the app port never answers.
    - Docker missing or not running stops the start with a message that names
      Docker, before a compose call fails with a socket error that does not.

    The launcher and `make check-docker` are driven against a fake `docker`;
    the Dockerfile and the Makefile's start paths are read.
    """
    failures: list[str] = []
    dockerfile_rel = "templates/Dockerfile.template"
    makefile_rel = "templates/Makefile.template"
    launcher_rel = "templates/scripts/dev-up.py.template"
    for rel in (dockerfile_rel, makefile_rel, launcher_rel):
        if not (ROOT / rel).exists():
            failures.append(f"{rel}: missing")
    if failures:
        return failures

    dockerfile = (ROOT / dockerfile_rel).read_text()
    if 'npm install --global --include=optional "@openai/codex@${CODEX_VERSION}"' not in dockerfile:
        failures.append(
            f"{dockerfile_rel}: Codex is not installed from its npm package "
            "(`npm install --global --include=optional \"@openai/codex@${CODEX_VERSION}\"`) — "
            "the bare executable signs in and then cannot start its background server"
        )
    if re.search(r"codex-\$\{CODEX_ARCH\}-unknown-linux-musl", dockerfile):
        failures.append(f"{dockerfile_rel}: still downloads the bare Codex release executable")
    if not re.search(r"^ARG NODE_VERSION=\d+\.\d+\.\d+$", dockerfile, re.M):
        failures.append(f"{dockerfile_rel}: no pinned `ARG NODE_VERSION=X.Y.Z` for images without npm")
    if "SHASUMS256.txt" not in dockerfile or "sha256sum -c" not in dockerfile:
        failures.append(f"{dockerfile_rel}: the Node.js download is not checked against SHASUMS256.txt")

    lines = (ROOT / makefile_rel).read_text().splitlines()

    def header(target: str) -> str | None:
        return next((line for line in lines if re.match(rf"^{re.escape(target)}\s*:(?!=)", line)), None)

    def recipe(target: str) -> str:
        start = next((i for i, line in enumerate(lines) if re.match(rf"^{re.escape(target)}\s*:(?!=)", line)), None)
        if start is None:
            return ""
        body: list[str] = []
        for line in lines[start + 1:]:
            if line.startswith("\t"):
                body.append(line)
            elif line.strip() and not line.startswith("#"):
                break
        return "\n".join(body)

    preflight = header("preflight") or ""
    if "check-docker" not in preflight.split(":", 1)[-1].split():
        failures.append(f"{makefile_rel}: `preflight` does not depend on `check-docker`")
    ensure = recipe("ensure-up")
    if not ensure:
        failures.append(f"{makefile_rel}: no `ensure-up` target — agents and the shell cannot start the app")
    else:
        touch_at = ensure.find('touch "$$marker"')
        up_at = ensure.find("up -d")
        if touch_at < 0 or up_at < 0 or touch_at > up_at:
            failures.append(f"{makefile_rel}: `ensure-up` does not touch the start marker before `up -d`")
        if "--force-recreate" in ensure:
            failures.append(f"{makefile_rel}: `ensure-up` re-creates the sandbox — a running agent would be killed")
    for target in ("dev-agent", "dev-shell"):
        head = header(target) or ""
        if "ensure-up" not in head.split(":", 1)[-1].split():
            failures.append(f"{makefile_rel}: `{target}` does not depend on `ensure-up`, so it starts the sandbox without the app")
    if "|| $(COMPOSE_UP) run" in recipe("dev-shell"):
        failures.append(f"{makefile_rel}: `dev-shell` falls back to `run`, starting a second container when the shell exits non-zero")

    if os.name != "nt" and shutil.which("make") and shutil.which("sh"):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "Makefile").write_text("\n".join(lines) + "\n")
            bindir = work / "bin"
            bindir.mkdir()
            for name, script, want in (
                ("no daemon", '#!/bin/sh\ncase "$1" in info) exit 1 ;; esac\nexit 0\n', "not running"),
                ("no compose", '#!/bin/sh\ncase "$1" in compose) exit 1 ;; esac\nexit 0\n', "Compose"),
            ):
                (bindir / "docker").write_text(script)
                (bindir / "docker").chmod(0o755)
                proc = subprocess.run(
                    ["make", "-s", "check-docker"], cwd=work, capture_output=True, text=True, timeout=60,
                    env={**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"},
                )
                if proc.returncode == 0 or want not in proc.stderr:
                    failures.append(
                        f"{makefile_rel}: `make check-docker` with {name} exited {proc.returncode} "
                        f"without saying {want!r}: {proc.stderr.strip()[:120]}"
                    )

    launcher = (ROOT / launcher_rel).read_text()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "scripts" / "dev-up.py").write_text(launcher.replace("<start-marker>", ".dev/start"))
        bindir = work / "bin"
        bindir.mkdir()
        record = work / "docker-argv.txt"
        fake = bindir / "docker"

        def drive(script: str, command: str) -> subprocess.CompletedProcess[str]:
            fake.write_text(script)
            fake.chmod(0o755)
            if record.exists():
                record.unlink()
            try:
                return subprocess.run(
                    [sys.executable, "scripts/dev-up.py", command], cwd=work,
                    env={"PATH": f"{bindir}{os.pathsep}{os.path.dirname(sys.executable)}", "HOME": str(work)},
                    capture_output=True, text=True, timeout=30,
                )
            except subprocess.TimeoutExpired:
                # A launcher that ignores the stopped daemon waits for a
                # sandbox that never comes up; that wait is the failure.
                return subprocess.CompletedProcess([command], 124, "", "timed out waiting for the sandbox")

        log_line = f'printf "%s\\n" "$*" >> "{record}"\n'
        # The daemon is down: the launcher must stop before any compose call.
        down = drive("#!/bin/sh\n" + log_line + 'case "$1" in info) exit 1 ;; esac\nexit 0\n', "claude")
        calls = record.read_text().splitlines() if record.exists() else []
        if down.returncode == 0 or "not running" not in down.stderr:
            failures.append(f"{launcher_rel}: with Docker not running, `claude` did not stop with a message saying so")
        if any(line.startswith("compose") and " up " in f" {line} " for line in calls):
            failures.append(f"{launcher_rel}: with Docker not running, the launcher still called `compose up`")

        # A stopped sandbox: `exited` until an `up` is recorded, then `running`.
        stopped = (
            "#!/bin/sh\n" + log_line
            + 'case "$*" in\n'
            + '  *"{{"[A-Za-z]*) echo "template parsing error" >&2; exit 1 ;;\n'
            # Shell builtins only: the launcher runs with PATH = this folder
            # + Python's, and on a CI runner Python's folder has no `grep`.
            + f'  *"{{{{.State}}}}"*) state=exited; while read -r line; do case "$line" in *" up "*) state=running ;; esac; done < "{record}"; echo "$state" ;;\n'
            + "esac\nexit 0\n"
        )
        started = drive(stopped, "claude")
        if started.returncode != 0:
            failures.append(f"{launcher_rel}: `claude` on a stopped sandbox failed: {started.stderr.strip()[:160]}")
        elif not (work / ".dev" / "start").exists():
            failures.append(
                f"{launcher_rel}: `claude` started a stopped sandbox without the start marker — "
                "the entrypoint sleeps and the app never starts"
            )
    return failures


def check_first_run_is_one_command() -> list[str]:
    """A new developer starts with ONE command, on every host, with the same names.

    `make start` (and the launcher's `start`) creates `.env` once, checks
    Docker, builds a missing image, starts the sandbox in the background and
    prints the next commands. Before it, a first run was three commands in the
    right order across two terminals, and `dev-up` ended on a log stream that
    looked like a hang. The launcher must offer every command the Makefile's
    "Start here" block names, or the README's commands do not exist on native
    Windows. The launcher's `setup` and `start` are driven for real against a
    fake `docker`.
    """
    failures: list[str] = []
    makefile_rel = "templates/Makefile.template"
    launcher_rel = "templates/scripts/dev-up.py.template"
    makefile = (ROOT / makefile_rel).read_text()
    lines = makefile.splitlines()

    def header(target: str) -> str:
        return next((line for line in lines if re.match(rf"^{re.escape(target)}\s*:(?!=)", line)), "")

    def recipe(target: str) -> str:
        start = next((i for i, line in enumerate(lines) if re.match(rf"^{re.escape(target)}\s*:(?!=)", line)), None)
        if start is None:
            return ""
        body: list[str] = []
        for line in lines[start + 1:]:
            if line.startswith("\t"):
                body.append(line)
            elif line.strip() and not line.startswith("#"):
                break
        return "\n".join(body)

    start_head = header("start")
    if not start_head:
        failures.append(f"{makefile_rel}: no `start` target — a first run is several commands in the right order")
    else:
        prereqs = start_head.split("##")[0].split(":", 1)[-1].split()
        for need in ("setup", "preflight", "check-image", "ensure-up"):
            if need not in prereqs:
                failures.append(f"{makefile_rel}: `start` does not depend on `{need}`")
        if "##" not in start_head:
            failures.append(f"{makefile_rel}: `start` has no `##` help text, so `make help` hides it")
        if "logs -f" in recipe("start") or "--force-recreate" in recipe("start"):
            failures.append(f"{makefile_rel}: `start` streams logs or re-creates the sandbox — it must return, and leave a running agent alone")
    for alias, target in (("stop", "dev-down"), ("logs", "dev-log")):
        if target not in header(alias).split("##")[0].split(":", 1)[-1].split():
            failures.append(f"{makefile_rel}: `{alias}` is not an alias of `{target}`")
    help_block = recipe("help")
    advertised = sorted(set(re.findall(r'"make ([a-z][a-z-]*)"', help_block)))
    if "start" not in advertised:
        failures.append(f"{makefile_rel}: `make help` does not lead with `make start`")

    launcher = (ROOT / launcher_rel).read_text()
    table = re.search(r"^COMMANDS = \{(.*?)^\}", launcher, re.M | re.S)
    names = set(re.findall(r'"([a-z-]+)":', table.group(1))) if table else set()
    agent_names = {f"{a}{suffix}" for a in AGENT_NAMES for suffix in ("", "-auto", "-upgrade")} | {"agents-upgrade"}
    for command in advertised + ["setup", "reset"]:
        if command not in names and command not in agent_names:
            failures.append(f"{launcher_rel}: no `{command}` command, though the Makefile offers `make {command}` — native Windows cannot run it")

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "scripts").mkdir()
        (work / "scripts" / "dev-up.py").write_text(
            launcher.replace("<start-marker>", ".dev/start").replace("<host-port>", "8080")
        )
        bindir = work / "bin"
        bindir.mkdir()
        record = work / "docker-argv.txt"
        (bindir / "docker").write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$*" >> "{record}"\n'
            'case "$*" in\n'
            '  *"{{"[A-Za-z]*) echo "template parsing error" >&2; exit 1 ;;\n'
            '  *"{{.State}}"*) echo running ;;\n'
            "esac\nexit 0\n"
        )
        (bindir / "docker").chmod(0o755)
        (work / ".env.example").write_text("API_KEY=<placeholder>\n")

        def run(command: str) -> subprocess.CompletedProcess[str]:
            try:
                return subprocess.run(
                    [sys.executable, "scripts/dev-up.py", command], cwd=work,
                    env={"PATH": f"{bindir}{os.pathsep}{os.path.dirname(sys.executable)}", "HOME": str(work)},
                    capture_output=True, text=True, timeout=30,
                )
            except subprocess.TimeoutExpired:
                return subprocess.CompletedProcess([command], 124, "", "timed out")

        env_file = work / ".env"
        env_file.write_text("")  # the empty mask target the entry points create
        first = run("setup")
        if first.returncode != 0 or env_file.read_text() != "API_KEY=<placeholder>\n":
            failures.append(f"{launcher_rel}: `setup` did not fill the empty .env from .env.example: {first.stderr.strip()[:120]}")
        elif os.name != "nt" and env_file.stat().st_mode & 0o077:
            failures.append(f"{launcher_rel}: `setup` created .env readable by others — it holds secrets (want 600)")
        env_file.write_text("API_KEY=real-value\n")
        run("setup")
        if env_file.read_text() != "API_KEY=real-value\n":
            failures.append(f"{launcher_rel}: a second `setup` overwrote a filled-in .env")

        if record.exists():
            record.unlink()
        started = run("start")
        calls = record.read_text().splitlines() if record.exists() else []
        if started.returncode != 0:
            failures.append(f"{launcher_rel}: `start` failed against a running fake sandbox: {started.stderr.strip()[:160]}")
        else:
            if "claude-auto" not in started.stdout or "http://localhost:8080" not in started.stdout:
                failures.append(f"{launcher_rel}: `start` does not print the next commands and the app URL")
            if any("logs" in line and "-f" in line.split() for line in calls):
                failures.append(f"{launcher_rel}: `start` streams logs — it must return")
            if any("--force-recreate" in line for line in calls):
                failures.append(f"{launcher_rel}: `start` re-created a running sandbox — an agent working in it would be killed")
    return failures


def _github_anchor(text: str) -> str:
    """GitHub's heading anchor, exactly: lowercase, keep letters, marks,
    numbers, `_`, spaces and hyphens, then each space becomes a hyphen. An
    emoji is dropped but its variation selector (a mark) is kept, which is why
    `## 🛠️ Every day` links as `#️-every-day`, and leading hyphens stay."""
    import unicodedata

    kept = "".join(
        ch for ch in text.strip().lower()
        if ch in " -_" or unicodedata.category(ch)[0] in "LMN"
    )
    return kept.replace(" ", "-")


def check_readme_ships_in_both_languages() -> list[str]:
    """README in global English and Brazilian Portuguese, for the library and the template.

    Projects built from this library added a pt-BR README on their own; the
    template now ships one. Each pair links both ways from the top, so a reader
    who lands on either finds the other. The library's own pair keeps the same
    sections, so a section added in one language cannot silently miss the
    other, and every Table-of-contents link resolves to a heading — a dead
    anchor in the translation is invisible to whoever only reads English.
    """
    failures: list[str] = []
    pairs = (
        ("README.md", "README.pt-BR.md", True),
        ("templates/README.md.template", "templates/README.pt-BR.md.template", False),
    )
    for en_rel, pt_rel, same_sections in pairs:
        texts: dict[str, str] = {}
        for rel in (en_rel, pt_rel):
            path = ROOT / rel
            if not path.exists():
                failures.append(f"{rel}: missing — the README must ship in global English and Brazilian Portuguese")
            else:
                texts[rel] = path.read_text()
        if len(texts) != 2:
            continue
        # The switcher is the first visible line (after the template's strip-me comment).
        for rel, other in ((en_rel, "README.pt-BR.md"), (pt_rel, "README.md")):
            visible = re.sub(r"<!--.*?-->", "", texts[rel], flags=re.S).lstrip()
            first = visible.splitlines()[0] if visible else ""
            if f'href="{other}"' not in first:
                failures.append(f"{rel}: the first line does not link {other} — the language switcher is missing")
        for rel, text in texts.items():
            body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
            body = re.sub(r"```.*?```", "", body, flags=re.S)
            anchors = {_github_anchor(h) for h in re.findall(r"^#{2,4} (.+)$", body, re.M)}
            for target in re.findall(r"\]\(#([^)]+)\)", body):
                if target not in anchors:
                    failures.append(f"{rel}: link #{target} matches no heading")
        if same_sections:
            counts = {rel: len(re.findall(r"^## ", re.sub(r"```.*?```", "", t, flags=re.S), re.M)) for rel, t in texts.items()}
            if counts[en_rel] != counts[pt_rel]:
                failures.append(
                    f"{pt_rel}: {counts[pt_rel]} sections, {en_rel} has {counts[en_rel]} — "
                    "the translation is missing or adding a section; update both in one pull request"
                )
    return failures


def check_third_party_actions_pinned_to_sha() -> list[str]:
    """Every third-party action a workflow uses is pinned to a full commit SHA.

    A tag is mutable: whoever controls a third-party action's repository can
    move `@v2` to new code, and every workflow naming it runs that code with
    the repository's token — the shape of real supply-chain attacks on GitHub
    Actions. A 40-character SHA cannot move. GitHub's own `actions/*` and
    local `./` actions are exempt. Pinning also fixed a real break: setup-uv
    publishes no `v10` major tag, so `astral-sh/setup-uv@v10` failed to
    resolve in every project that copied the Python CI template.
    """
    failures: list[str] = []
    files = sorted(
        list((ROOT / ".github/workflows").glob("*.yml"))
        + list((ROOT / "templates/.github/workflows").glob("*.template"))
    )
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        for number, line in enumerate(path.read_text().splitlines(), 1):
            match = re.match(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", line)
            if not match:
                continue
            ref = match.group(1)
            if ref.startswith(("./", "actions/", "docker://")):
                continue
            _, _, version = ref.partition("@")
            if not re.fullmatch(r"[0-9a-f]{40}", version):
                failures.append(
                    f"{rel}:{number}: `{ref}` is a third-party action on a mutable ref — "
                    "pin it to a full commit SHA with the version in a comment"
                )
            elif "#" not in line:
                failures.append(f"{rel}:{number}: `{ref}` has no `# vX.Y.Z` comment naming the pinned version")
    return failures


CHECKS = [
    ("JSON configs parse strictly", check_json_parses),
    ("reference files have no project placeholders", check_reference_files_are_clean),
    ("templates keep their placeholders", check_templates_keep_placeholders),
    ("instruction templates match their reference", check_instruction_templates_have_parity),
    ("instruction templates keep their content", check_instruction_templates_keep_content),
    ("instruction templates share their placeholders", check_instruction_templates_share_placeholders),
    ("instruction config pointers resolve", check_instruction_config_pointers_resolve),
    ("agent prompts agree with the testing instruction on services", check_agent_prompts_agree_with_the_testing_instruction),
    ("every agent has exactly one prompt source", check_agents_have_prompt_files),
    ("secret-file guard denies real secrets", check_secret_guard),
    ("shipped CI paths match its working directories", check_ci_template_paths_match_working_directory),
    ("shipped CI installs from lockfiles", check_ci_template_uses_locked_installs),
    ("shipped CI optional blocks are valid", check_ci_template_optional_blocks_are_valid),
    ("shipped workflows trigger by class: CI on release PRs, release on tags only", check_shipped_workflows_trigger_by_class),
    ("third-party actions are pinned to a commit SHA", check_third_party_actions_pinned_to_sha),
    ("shipped workflows declare a permissions block", check_shipped_workflows_declare_permissions),
    ("workflow jobs declare a name", check_workflow_jobs_declare_a_name),
    ("CONTRIBUTING ships in both tiers", check_contributing_ships),
    (".opencode/.gitignore is not self-ignored", check_opencode_gitignore_not_self_ignored),
    ("dependabot targets dev, not the default branch", check_dependabot_targets_dev),
    ("no devcontainer artifacts ship", check_no_devcontainer_artifacts),
    ("compose template forwards both GitHub tokens", check_compose_forwards_both_tokens),
    ("compose optional blocks are valid", check_compose_optional_blocks_are_valid),
    ("Dockerfile build ARGs are in scope where they are used", check_dockerfile_args_in_scope),
    ("compose build args reach the Dockerfile", check_compose_build_args_reach_dockerfile),
    ("compose template host port is overridable", check_compose_template_host_port_is_overridable),
    ("documented models are assigned", check_documented_models_are_assigned),
    ("reference and template agree on models", check_reference_and_template_agree_on_models),
    ("plan-first rule reaches every writing agent", check_plan_first_rule_reaches_writing_agents),
    ("release merges never delete or bypass the integration branch", check_release_merge_preserves_dev),
    ("CI verification claims document that skipped is not passed", check_ci_claims_document_skipped),
    ("every skill ships in both tiers", check_skills_ship_in_both_tiers),
    ("skills reach every agent", check_skills_reach_every_agent),
    ("wiki-push mirrors the source", check_wiki_push_mirrors_the_source),
    ("instruction pairs are derived and complete", check_instruction_pairs_are_complete),
    ("memory directory is gitignored in both tiers", check_memory_directory_is_gitignored),
    ("env files are gitignored in both tiers", check_env_files_are_gitignored),
    ("no build artifacts are tracked", check_no_tracked_build_artifacts),
    ("every agent has a scripted upgrade path", check_agents_have_an_upgrade_path),
    ("make help lists the target names in a project that includes a file", check_make_help_lists_target_names),
    ("the dev-up launcher starts the services the project names", check_launcher_starts_a_configurable_service_list),
    ("the build context carries no local credentials", check_dockerignore_keeps_credentials_out),
    ("screenshot harness ships, wired, and fail-loud", check_screenshot_harness_ships),
    ("README template is reader-first with a valid TOC", check_readme_template_is_reader_first),
    ("documented archetypes match shipped files", check_documented_archetypes_match_shipped),
    ("no literal GitHub token value ships", check_no_literal_github_token_in_shipped_files),
    ("base compose runs on any OS", check_base_compose_runs_on_any_os),
    ("agent overlay carries every host-only mount and no agent", check_agent_overlay_carries_host_mounts),
    ("mount points belong to the runtime user", check_mount_points_belong_to_the_runtime_user),
    ("cross-platform launcher ships for native Windows", check_cross_platform_launcher_ships),
    ("line endings are pinned and self-detected", check_line_endings_are_pinned),
    ("sandbox rc writes the title only to a terminal", check_sandbox_rc_title_needs_a_terminal),
    ("agent gate never blocks sandbox startup", check_agent_gate_does_not_block_startup),
    ("agent logins persist in volumes", check_agent_logins_persist),
    ("every agent has a plain and an auto target", check_every_agent_has_a_plain_and_auto_target),
    ("Claude Code reads the shared rules", check_claude_code_reads_the_shared_rules),
    ("agents upgrade in one command", check_agents_upgrade_in_one_command),
    ("a stale dev image is refused", check_stale_dev_image_is_refused),
    ("doctor reports every login without printing one", check_doctor_ships),
    ("Go fragment has race and vuln gates", check_go_fragment_has_race_and_vuln),
    ("setup never overwrites and preflight refuses a taken port", check_setup_and_port_preflight_behave),
    ("the sandbox hides the secrets file from every agent", check_sandbox_hides_the_secrets_file),
    ("dev-up does not rebuild and dev-restart exists", check_dev_up_does_not_rebuild),
    ("README template documents per-platform commands", check_readme_documents_platforms),
    ("sandbox starts cleanly: Codex package, app with every start, Docker checked", check_sandbox_starts_cleanly),
    ("first run is one command, with the same names on every host", check_first_run_is_one_command),
    ("README ships in global English and Brazilian Portuguese", check_readme_ships_in_both_languages),

    ("release workflow publishes tagged builds with checksums", check_release_workflow_publishes_tagged_builds),
    ("go component ships a multiplatform release target", check_go_component_ships_a_release_pipeline),
    ("go component packages one top-level folder per archive", check_go_component_archives_one_folder),
    ("Windows resources ship for every Go binary", check_windows_resources_ship),
    ("GUI binary ships with its platform packaging", check_gui_binary_ships),
    ("GUI release workflow builds each platform on a runner that can", check_gui_release_workflow_matrix),
    ("release archives are verified before publishing", check_release_archives_are_verified),
    ("README points readers to Releases", check_readme_points_at_releases),
    ("branch gate enforces the documented branch model", check_branch_gate_enforces_documented_branch_model),
    ("Apache license template is complete", check_apache_license_template_is_complete),
    ("license templates ship their attribution", check_license_templates_ship_their_attribution),
    ("README points at a shipped license", check_readme_points_at_a_shipped_license),
    ("license default is proprietary and MIT ships as an option", check_license_default_is_proprietary),
    ("branch gate guidance ships in both tiers", check_branch_gate_guidance_ships_in_both_tiers),
    ("shipped gates cannot swallow a failure", check_shipped_gates_cannot_swallow_failures),
    ("release template uses curated header and PR-based release notes", check_release_template_has_curated_header),
    ("this table matches the validator", check_agents_md_documents_every_check),
]


def main() -> int:
    print("engineering-workflow — template library validation\n")
    failed = 0
    for label, check in CHECKS:
        failures = check()
        if failures is None:
            # A dependency failed and reported itself. Reporting "ok" for a check
            # that never ran would be a lie; reporting "fail" would be noise.
            print(f"  skip  {label}")
            continue
        if failures:
            failed += 1
            print(f"  FAIL  {label}")
            for failure in failures:
                print(f"          {failure}")
        else:
            print(f"  ok    {label}")

    print()
    if failed:
        print(f"FAILED: {failed} of {len(CHECKS)} checks")
        return 1
    print(f"PASSED: all {len(CHECKS)} checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

