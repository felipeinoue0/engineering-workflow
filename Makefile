# engineering-workflow — developer entry points.
#
# The `check` target is the one that matters: it runs the template-library
# validation in scripts/validate.py, which is the same thing CI runs. Standard
# library only, so it works locally and in CI with no install step.
#
# Platform note: these recipes are POSIX shell, so on Windows run them from WSL2
# or Git Bash (`make` there otherwise runs under cmd.exe, where `command`/`find`
# are absent). `python3` is resolved with a fallback because a Windows Python
# install often provides only `python` or the `py` launcher.

MAKEFLAGS += --no-print-directory

PYTHON := $(shell command -v python3 2>/dev/null || command -v python 2>/dev/null || command -v py 2>/dev/null)

.PHONY: help check dev agents-version agents-upgrade wiki-push clean

# The agent `make dev` starts. Any of them follows the same rules: opencode reads
# AGENTS.md and opencode.json, Claude Code reads CLAUDE.md (which imports them),
# Codex reads AGENTS.md. This repo has no sandbox, so they run on the host.
AGENT ?= opencode

help:  ## Show available targets
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(firstword $(MAKEFILE_LIST)) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

check:  ## Validate the templates, configs, and regression guards
	@test -n "$(PYTHON)" || { echo "ERROR: no python3/python/py on PATH" >&2; exit 1; }
	@$(PYTHON) scripts/validate.py

# Auto mode per agent: opencode approves what opencode.json does not deny;
# Claude Code approves what its safety review allows, inside the deny rules of
# .claude/settings.json; Codex reviews its own requests inside its workspace
# sandbox (on the host its sandbox works, unlike in a container).
dev:  ## Start an AI agent here in auto mode (AGENT=opencode|claude|codex)
	@case "$(AGENT)" in \
	  opencode) exec opencode --auto ;; \
	  claude)   exec claude --permission-mode auto ;; \
	  codex)    exec codex --approve-for-me ;; \
	  *) echo "ERROR: unknown AGENT '$(AGENT)' — use opencode, claude or codex." >&2; exit 1 ;; \
	esac

agents-version:  ## Print the host versions of opencode, Claude Code and Codex
	@for a in opencode claude codex; do \
	  printf '%-9s ' "$$a"; \
	  if command -v "$$a" >/dev/null 2>&1; then "$$a" --version 2>&1 | head -n 1; else echo "not installed"; fi; \
	done

# Each agent upgrades itself with its own command. An agent that is not
# installed is reported, not installed: which agents a host runs is the
# developer's choice.
agents-upgrade:  ## Upgrade every installed agent on the host
	@status=0; \
	if command -v opencode >/dev/null 2>&1; then opencode upgrade </dev/null || status=1; else echo "opencode not installed — https://opencode.ai/install"; fi; \
	if command -v claude   >/dev/null 2>&1; then claude update   </dev/null || status=1; else echo "claude not installed — https://claude.ai/install.sh"; fi; \
	if command -v codex    >/dev/null 2>&1; then codex update    </dev/null || status=1; else echo "codex not installed — https://github.com/openai/codex"; fi; \
	$(MAKE) agents-version; \
	exit $$status

# --- Wiki ---------------------------------------------------------------------
# docs/wiki/ is the source of the GitHub wiki: reviewed like code, published by
# this target. It MIRRORS the folder — a page deleted here is deleted there,
# and a page edited in the web UI is overwritten — so the wiki cannot drift from
# the repository. docs/wiki/README.md documents the source and is not a page.
#
# GitHub creates `<repo>.wiki.git` only when the first page is saved in the web
# UI, and there is no API for it; the target says so instead of failing on a
# clone error. gh's credential helper is used when gh is installed, so no
# password prompt appears.
WIKI_REPO ?= $(shell git remote get-url origin 2>/dev/null | sed -e 's/\.git$$//').wiki.git

wiki-push: ## Publish docs/wiki/*.md to the GitHub wiki (mirrors the folder)
	@set -e; \
	g() { if command -v gh >/dev/null 2>&1; then GIT_TERMINAL_PROMPT=0 git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$$@"; else GIT_TERMINAL_PROMPT=0 git "$$@"; fi; }; \
	ls docs/wiki/*.md >/dev/null 2>&1 || { echo "ERROR: no docs/wiki/*.md to publish." >&2; exit 1; }; \
	if ! g ls-remote "$(WIKI_REPO)" >/dev/null 2>&1; then \
	  echo "ERROR: the wiki repository $(WIKI_REPO) does not exist yet (or is not reachable)." >&2; \
	  echo "       GitHub creates it when the first page is saved in the web UI. Once only:" >&2; \
	  echo "       open the repository's Wiki tab, click 'Create the first page', save it," >&2; \
	  echo "       then rerun 'make wiki-push'." >&2; \
	  exit 1; \
	fi; \
	dir="$$(mktemp -d)"; trap 'rm -rf "$$dir"' EXIT; \
	g clone --quiet "$(WIKI_REPO)" "$$dir/wiki"; \
	find "$$dir/wiki" -maxdepth 1 -name '*.md' -exec rm -f {} +; \
	for page in docs/wiki/*.md; do [ "$$(basename "$$page")" = README.md ] || cp "$$page" "$$dir/wiki/"; done; \
	git -C "$$dir/wiki" add -A; \
	if git -C "$$dir/wiki" diff --cached --quiet; then echo "[wiki] already up to date"; exit 0; fi; \
	git -C "$$dir/wiki" commit --quiet -m "docs: sync wiki from docs/wiki"; \
	g -C "$$dir/wiki" push --quiet origin HEAD; \
	echo "[wiki] published to $(WIKI_REPO)"

clean:  ## Remove Python bytecode from scripts/
	@find scripts -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
	@echo "cleaned"