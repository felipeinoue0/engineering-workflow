# engineering-workflow — developer entry points.
#
# The `check` target is the one that matters: it runs the template-library
# validation in scripts/validate.py, which is the same thing CI runs. Standard
# library only, so it works locally and in CI with no install step.

MAKEFLAGS += --no-print-directory

.PHONY: help check dev clean opencode-version opencode-upgrade

help:  ## Show available targets
	@echo "Targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

check:  ## Validate the templates, configs, and regression guards
	@python3 scripts/validate.py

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