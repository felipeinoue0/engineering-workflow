# Archetype: web-full (frontend + backend)

Components:
- <backend-directory> (kind: backend, python/node as appropriate)
- <frontend-directory> (kind: frontend, node)

Notes:
- This archetype preserves existing `<backend-directory>` and `<frontend-directory>` placeholders.
- Use existing CI (`ci.mixed.yml.template` or `ci.yml.template`), backend/frontend agents, dependabot groups for pip/npm.
