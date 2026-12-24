# Contributing

Thanks for wanting to help. This project is a template library — most of the
help is improving templates, workflow docs, and the validator.

## Report an issue

Open an [issue](https://github.com/felipeinoue0/engineering-workflow/issues/new) with:

- **What you tried** — the command or step you followed
- **What you expected, and what happened** — include logs or `make check` output
- **Where it applies** — `templates/`, root files, or a specific workflow/script

## Discuss

- **Issues** are for bugs and concrete proposals.
- **Discussions** are for questions, ideas not yet a plan, and "would this be useful?".

## Help without writing code

- **Tighten a template** — remove a footgun, add a guard, or fix a placeholder
- **Document a gotcha** — if you hit a failure mode, it is worth documenting
- **Improve the validator** — add a check for a silent failure you just saw
- **Review copies** — point out where the docs drift from the shipped files

## Send code

- Open an issue first, so the change and the reason are recorded together.
- Branch from `dev` as `<type>/<issue>-<slug>` (`feat/42-skill-timeout`), and use
  conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `ci:`).
- Run `make check` before pushing — the validator is the gate for this repo.
- One feature per pull request. Say in the body what ran and what did not, and
  do not describe a skipped check as a pass.
- Link the issue (`Closes #N`) and follow the PR template. `Closes #N` does not
  close an issue when merging to `dev` — it closes only when merging to `main`;
  the workflow closes issues on merge to `dev` explicitly.
- `AGENTS.md` holds the detailed rules (branching, commits, the gate, release
  steps). It is written for the agent, but it is the same bar a human patch is
  held to.

## About the AI

This project is developed with an AI agent doing much of the implementation,
and that is not hidden: the commits say what was verified, the pull requests say
what was not, and a human decides what merges. What that means for you:

- **the review bar is the same** — a patch is judged by its tests and its
  evidence, not by who or what wrote it;
- **"it compiles" is not "it works"** — the repository's rule is that a skipped
  run is not a pass, and that applies to agent-written code first of all;
- **a human is on the other end** — issues, discussions and reviews are read by a
  person, and nothing is merged without one.
