## Testing Requirements

### General

- Tests are mandatory for new features and bug fixes
- Write tests before or alongside implementation
- Mock external services when possible — never call third-party production APIs in tests
- Aim for critical path coverage, not 100% line coverage

### Prerequisites / Services

- If integration tests require external services (e.g., Postgres, Redis, message queues), start them before running the full suite (e.g., `docker compose up -d`).
- If services are optional for unit tests, document which commands run unit-only vs. integration suites in your project's `AGENTS.md`/`Makefile`.
- Prefer running unit tests in isolation; keep integration tests opt-in or clearly labeled.

### Backend (when applicable)

- **Framework**: pytest (Python) or equivalent
- **Location**: `backend/tests/`
- **Run**: `<backend-test-command>`

#### Test Structure

```
backend/tests/
├── conftest.py          # Shared fixtures
├── test_<module>.py     # Module-specific tests
```

#### Conventions

- Test files: `test_<module>.py`
- Test functions: `test_<description>`
- Use fixtures from `conftest.py`
- Mock external services with `unittest.mock` or equivalent

### Frontend (when applicable)

- **Framework**: Vitest or Jest
- **Location**: `frontend/src/**/*.test.ts(x)`
- **Run**: `<frontend-test-command>`

#### Test Structure

```
frontend/src/
├── components/
│   └── Component.test.tsx
├── pages/
│   └── Page.test.tsx
├── services/
│   └── api.test.ts
└── hooks/
    └── useHook.test.tsx
```

#### Conventions

- Test files: `<module>.test.ts(x)`
- Test functions: `it('should <description>')`
- Mock API calls with `vi.mock()` or `jest.mock()`
- Use `@testing-library/react` for component tests

### Linting

```bash
# Backend (when applicable)
<backend-lint-command>

# Frontend (when applicable)
<frontend-lint-command>
```

### Before Committing

1. Run backend tests (when applicable): `<backend-test-command>`
2. Run frontend lint (when applicable): `<frontend-lint-command>`
3. Run frontend build (when applicable): `<frontend-build-command>`
4. Verify no regressions
