# go/ — copyable Go tooling

Files under `go/` mirror a project's module root: copy a directory into the
same relative path in your project.

```bash
cp -r templates/go/internal internal/
```

| Directory | Purpose |
|---|---|
| `internal/tools/winres` | Writes the Windows `.syso` (icon, DPI manifest, version block) and verifies a built PE. Called by `templates/components/makefile.component-go`'s `release-bin`. |

Each directory carries its own README with the commands and the flags. They are
standard-library-only single `main` packages with no module-path imports, so a
copy needs no edits.
