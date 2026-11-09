# go/ — copyable Go tooling

Files under `go/` mirror a project's module root: copy a directory into the
same relative path in your project.

```bash
cp -r templates/go/internal internal/
```

| Directory | Purpose |
|---|---|
| `internal/tools/winres` | Writes the Windows `.syso` (icon, DPI manifest, version block), verifies a built PE, and verifies the finished release archives (layout, names, PE, provenance). Called by `templates/components/makefile.component-go`'s build and `verify-release` targets. |
| `internal/tools/icns` | Writes a macOS `.icns` from the same PNG — no `iconutil`, so it runs on any host. Called by `build-gui` for a darwin target. |
| `cmd/app-gui` | The Fyne window entrypoint. Copy it to `cmd/<name>-gui` and rename `main.go.template` to `main.go`. |

Each directory carries its own README with the commands and the flags. They are
standard-library-only single `main` packages with no module-path imports, so a
copy needs no edits.
