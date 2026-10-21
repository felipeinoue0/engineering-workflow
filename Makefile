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

.PHONY: help check dev clean opencode-version opencode-upgrade

help:  ## Show available targets
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(firstword $(MAKEFILE_LIST)) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

check:  ## Validate the templates, configs, and regression guards
	@test -n "$(PYTHON)" || { echo "ERROR: no python3/python/py on PATH" >&2; exit 1; }
	@$(PYTHON) scripts/validate.py

dev:  ## Start OpenCode in this project
	@opencode --auto

opencode-version:  ## Print the host opencode version
	@command -v opencode >/dev/null 2>&1 || { echo "ERROR: opencode not on PATH — install it from https://opencode.ai/install" >&2; exit 1; }
	@opencode --version

opencode-upgrade:  ## Upgrade the host opencode binary
	@command -v opencode >/dev/null 2>&1 || { echo "ERROR: opencode not on PATH — install it from https://opencode.ai/install" >&2; exit 1; }
	@echo "opencode before: $$(opencode --version 2>/dev/null || echo unknown)"
	@opencode upgrade </dev/null || { echo "opencode upgrade unavailable — falling back to the install script"; curl -fsSL https://opencode.ai/install | bash; }
	@echo "opencode after:  $$(opencode --version 2>/dev/null || echo unknown)"

clean:  ## Remove Python bytecode from scripts/
	@find scripts -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
	@echo "cleaned"