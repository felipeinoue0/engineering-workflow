# winres — Windows resources for a Go binary

Go has no flag for an application icon, a manifest or a version block. The only
hook is a `.syso` COFF object sitting beside the package being built. This tool
writes one, on any host — no Windows toolchain, no `windres`, standard library
only.

```bash
go run ./internal/tools/winres \
  -icon assets/logo.png \
  -out ./rsrc_windows_amd64.syso \
  -arch amd64 -version v1.2.3 \
  -name mytool -description "a small tool"
```

`-arch` accepts `amd64`, `arm64` and `386`; the file name must be
`rsrc_windows_<arch>.syso` for Go to include it in that target. `-app-id`
defaults to `com.example.<name>` — set it to the identifier your project uses.
`-company` defaults to `-name`.

## Verify the built binary, do not trust the build flags

```bash
go run ./internal/tools/winres -verify-console -require-resources build/mytool.exe
go run ./internal/tools/winres -verify build/mytool-gui.exe
```

`-verify-console` requires subsystem 3 (the binary keeps its console) and, with
`-require-resources`, the four resource types. `-verify` requires subsystem 2
plus the resources, for a Fyne window built with `-H windowsgui`.

A payload is only counted when it is reachable the way the loader looks for it —
type, then name, then language. A tree that stops one level short still parses
and Windows refuses the image ("This app can't run on your PC"), which is why
the check walks all three levels.

## Copying it in

Copy this directory to `internal/tools/winres` in the project. It is a single
`main` package with no module-path imports, so nothing needs rewriting, and
`make release-bin` invokes it from `templates/components/makefile.component-go`.

Run its tests with `go test ./internal/tools/winres` — they build a synthetic
icon and assert the COFF object, the resource tree, the manifest and the version
block without needing Windows.
