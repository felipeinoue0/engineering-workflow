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
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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
    "<backend-dir>",
    "<frontend-directory>",
    "<frontend-dir>",
    "<env-file-path>",
    "<run-migrations>",
    "<run-dev-command>",
    "<database>",
    "<port>",
    "<package-manager>",
    "<entry-point>",
    "<install-command>",
    "<project-name>",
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
    "templates/PROJECT_CONTEXT.md.template": ["<project-name>", "<backend-dir>", "<frontend-dir>"],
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
    "templates/Makefile.template": ["<backend-test-command>", "<frontend-lint-command>", "<backend-directory>"],
    "templates/.devcontainer/devcontainer.json.template": ["<install-command>"],
    "templates/.opencode/agents/backend.md.template": ["<backend-directory>"],
    "templates/.opencode/agents/frontend.md.template": ["<frontend-directory>"],
    "templates/.opencode/instructions/testing.md.template": ["<backend-test-command>", "<frontend-test-command>"],
    "templates/.opencode/instructions/workflow.md.template": ["<your-github-username>", "<issue-number>"],
}

# Templates that are intentionally project-agnostic. Listing them keeps the
# check honest: a new template with no project-specific placeholders has to be
# declared here. `build` is here despite carrying `<number>` — that is a gh CLI
# positional, not a value specific to a project.
GENERIC_TEMPLATES = {
    "templates/.gitignore.template",
    "templates/.opencode/.gitignore",
    "templates/.opencode/agents/build.md.template",
    "templates/.opencode/agents/plan.md.template",
    "templates/.opencode/agents/reviewer.md.template",
    "templates/.opencode/agents/visual.md.template",
}

# A placeholder in a reference file: <lowercase-hyphenated>. Deliberately does
# not match <VAR>, which the docs use for a shell variable name.
PLACEHOLDER_RE = re.compile(r"<[a-z][a-z0-9-]*>")

# Markdown headings, for the parity check. Level 3 and below so a mismatch is a
# real structural difference rather than a retitled heading.
HEADING_RE = re.compile(r"^#{1,3} .+$")

# Agent config -> the directory holding that agent's prompt file.
AGENT_CONFIGS = {
    "opencode.json": ".opencode/agents",
    "templates/opencode.json.template": "templates/.opencode/agents",
}

# Instruction doc -> its template counterpart, checked for heading parity.
# A reference file that documents a rule its template omits means every project
# that copies the template gets *less* enforcement than this repo applies to
# itself, which inverts the reference/template relationship.
INSTRUCTION_PAIRS = {
    ".opencode/instructions/workflow.md": "templates/.opencode/instructions/workflow.md.template",
    ".opencode/instructions/testing.md": "templates/.opencode/instructions/testing.md.template",
}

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

        ref_headings = [h for h in map(str.strip, reference.read_text().splitlines()) if HEADING_RE.match(h)]
        tpl_headings = [h for h in map(str.strip, template.read_text().splitlines()) if HEADING_RE.match(h)]
        tpl_set = set(tpl_headings)

        for heading in ref_headings:
            if heading not in tpl_set:
                failures.append(f"{template_rel}: missing section {heading!r} present in {reference_rel}")
        ref_set = set(ref_headings)
        for heading in tpl_headings:
            if heading not in ref_set:
                failures.append(f"{template_rel}: has section {heading!r} that {reference_rel} does not")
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
        rel = str(path.relative_to(ROOT))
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


CHECKS = [
    ("JSON configs parse strictly", check_json_parses),
    ("reference files have no project placeholders", check_reference_files_are_clean),
    ("templates keep their placeholders", check_templates_keep_placeholders),
    ("instruction templates match their reference", check_instruction_templates_have_parity),
    ("every agent has exactly one prompt source", check_agents_have_prompt_files),
    ("secret-file guard denies real secrets", check_secret_guard),
    (".opencode/.gitignore is not self-ignored", check_opencode_gitignore_not_self_ignored),
    ("dependabot targets dev, not the default branch", check_dependabot_targets_dev),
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