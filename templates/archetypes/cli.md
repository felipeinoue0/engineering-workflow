# Archetype: cli

Components:
- . (kind: cli, or <cli-directory>)

Notes:
- Single-component CLI. Use the generic component fragment and an ecosystem-appropriate CI variant.

## Layout

A single-component CLI has no component directory: the root **is** the
component. Its Makefile holds the component's targets — copy
`templates/components/makefile.component-<ecosystem>` into the root Makefile
rather than the root `Makefile.template`'s `check` target, so there is exactly
one `check` target and no delegation to recurse through.

Appending the fragment to the root Makefile would give the file two `check`
targets and two `release` targets, and make resolves each clash by warning on
every invocation (`overriding recipe for target 'check'`) and keeping the last
definition. Worse, a target that appears twice merges: the fragment's
`release` prerequisites run *and* the root's `release` recipe runs, so the
archives are built and then the root's guard fails on top of them.

So when you copy the fragment in, delete the root template's `check:`,
`check-self:`, and `release:` targets — the fragment brings its own. Keep the
root targets you need from `templates/Makefile.template` (help, dev-up,
screenshots, the agent targets) alongside it. If `COMPONENTS` names the root and
no `check:` target is left, `make check` fails loudly rather than reporting a
green run that checked nothing.

## Release

A CLI ships a binary, so it also ships a release pipeline:

- `make release` builds the binary for every platform in `PLATFORMS` and
  packages one archive per platform, each carrying the binary, the README, the
  license, and the PATH installer.
- Every archive extracts into a single top-level folder named after it
  (`<app>_<version>_<os>_<arch>/`), so the download never scatters files into
  the user's working directory. `release-bin` asserts the layout and fails when
  it is not met.
- Every Windows binary is built with a resource object generated from
  `assets/logo.png`: icon, per-monitor DPI manifest and version block. Copy
  `templates/go/internal/tools/winres` to `internal/tools/winres`;
  `release-bin` writes the `.syso`, builds with it, verifies the finished
  `.exe`, and removes it. `ICON=` (empty) opts out.
- A project with a window ships **two** binaries: `release-gui-bin` builds the
  CLI and the Fyne app from `cmd/<app>-gui` (copy
  `templates/go/cmd/app-gui`) into one archive. The window is linked with CGO
  and, on Windows, `-H windowsgui`, which is why it cannot be the CLI binary.
  Its archive also carries a `.desktop` entry (Linux) and an `.icns` + `.app`
  (macOS, via `templates/go/internal/tools/icns`, no `iconutil`).
- `make release-bin GOOS=… GOARCH=…` builds and packages one platform — what
  the release workflow calls once per matrix entry.
- `checksums.txt` is written next to the archives, so a user can verify a
  download.
- Every archive is inspected by `winres -verify-archives` as the last step of
  `release-bin`/`release-gui-bin`: layout, names, unsafe members, the PE inside
  each Windows archive, and — when `PROVENANCE_COMMIT` is set, as both release
  workflows do — the revision and `vcs.modified=false`. The tool is required;
  `ICON=` only skips the resources, not the verification.
- `templates/.github/workflows/release.go.yml.template` publishes the archives
  to a GitHub Release when a `v*` tag is pushed. Use `<component-directory>` =
  `.` for a single-component CLI. A project with a window copies
  `release.go-gui.yml.template` instead: the four targets with a native runner
  link the window there, `gui-cross` builds the two arm64 windows with
  `fyne-cross`, and a `windows-latest` smoke job runs the CLI and loads the
  window before anything is published.
- The README's `## Repository` section links to the releases page, and the
  optional `## Install` section explains the download, the installer, and the
  checksum verification.

## Platforms

`PLATFORMS` defaults to `windows/amd64 windows/arm64 linux/amd64 linux/arm64
darwin/amd64 darwin/arm64`. Every one is cross-compiled from any host with
`CGO_ENABLED=0`, so a release needs no per-OS runner. Drop a platform from the
list only when the project genuinely does not support it — a platform missing
from the matrix is a user with no download.

The version reaches the binary through `-ldflags -X`, so the program must
declare the variable: `var Version = "dev"` in the package named by
`VERSION_PKG` (`main.Version` by default).
