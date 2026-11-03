<!--
Keep the sections below — they are read at the moment a claim is written.
Delete this comment block before you open the PR.
-->

Closes #

## What

<!-- What changed, in one or two sentences, and which files or templates carry it. -->

## Why

<!-- The problem this solves. Link the issue's reasoning rather than restating it. -->

## Verification

<!--
What actually ran, and what it proved. Be specific: a command and its exit
status is evidence; "tests pass" is a claim.

State the gate as it is, not more:
- `make check` is the local gate (CI runs on `dev` → `main` PRs; feature PRs are gated locally).
- A skipped check or a run that never happened is **unverified**, not passed.
- If nothing ran because the change is docs-only, say so explicitly.
-->

- [ ] `make check` — exit status:
- What else ran (command + result):
- Untested areas / known gaps:

## Notes

<!--
- Follow-ups deliberately left out of scope, and the issue that tracks them.
- Known caveats a reviewer should not have to rediscover.
- Anything in the diff that looks wrong but is intentional, and why.
-->
