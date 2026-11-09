# icns — a macOS `.icns` writer

`iconutil` is macOS-only, and the `.icns` container is simple: a header and
length-prefixed entries, each holding a PNG. This writes it on any host, so the
darwin archive is produced from the same runner image as the Windows one.

```bash
go run ./internal/tools/icns -icon assets/logo.png -out build/icons/icon.icns
```

Entries: `icp4` 16, `icp5` 32, `icp6` 64, `ic07` 128, `ic08` 256, `ic09` 512.
The writer never upscales — a 64 px source fills the three smallest entries and
stops — and a source below 16 px is an error rather than an empty file.

`build-gui` calls it for a `darwin` target and copies the result into
`<name>-gui.app/Contents/Resources/icon.icns`.

## Copying it in

Copy this directory to `internal/tools/icns`. Standard library only, no
module-path imports, so nothing needs rewriting.

Run its tests with `go test ./internal/tools/icns` — they build a synthetic
source and parse the container back, entry by entry.
