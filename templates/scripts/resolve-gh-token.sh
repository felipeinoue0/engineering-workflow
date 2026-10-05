#!/usr/bin/env bash
set -euo pipefail

# Resolve a GitHub token for use inside a container.
#
# Usage, from an entrypoint or a compose `command`:
#
#   export GH_TOKEN="$(scripts/resolve-gh-token.sh)"
#
# Prefers GH_TOKEN, falls back to GITHUB_TOKEN, so it works whichever name the
# host happens to export.
#
# The token goes to stdout and nothing else does. That asymmetry is the whole
# point: the caller captures stdout into an environment variable, and an
# operator running this by hand sees an empty line rather than a credential in
# their scrollback. No logging, no stderr, no diagnostics -- if you need to
# debug why `gh` is unauthenticated inside the container, check that the host
# variable is set, not the value of what this prints.
#
# Nothing is emitted when no token is set, or when the value is too short to be
# a GitHub token. An unset token leaves `gh` to fail with its own clear
# "not authenticated" message, which beats forwarding something that looks
# configured but is not.
#
# Deliberately no network call. Probing the token would mean that an offline
# container silently loses its credentials, and a stale token produces a 401
# that names itself. Neither failure is as confusing as the one this avoids.

token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"

# Both token families are far longer than this: classic `ghp_*` are 40
# characters, fine-grained `github_pat_*` are longer still.
if [ "${#token}" -lt 20 ]; then
  exit 0
fi

printf '%s' "$token"