# app-gui — the Fyne window

Copy this directory to `cmd/<name>-gui`, rename `main.go.template` to
`main.go`, and replace `<app-name>` with the window title.

```bash
cp -r templates/go/cmd/app-gui cmd/mytool-gui
mv cmd/mytool-gui/main.go.template cmd/mytool-gui/main.go
```

`make release-gui-bin GOOS=… GOARCH=…` builds it together with the CLI and
packages both into one archive:

- **Linux** — `mytool` (CLI) + `mytool-gui` (window) + `mytool.desktop` +
  `mytool.png`;
- **Windows** — `mytool.exe` (console subsystem) + `mytool-gui.exe` (GUI
  subsystem, `-H windowsgui`), each with its icon/manifest/version `.syso`;
- **macOS** — `mytool` + `mytool-gui` + `mytool-gui.app` carrying the `.icns`.

`icon.png` is **generated** next to this file by `build-gui` from the single
icon source (`assets/logo.png` by default) and is gitignored. `main.go` embeds
it with `//go:embed`, so a GUI build without an icon cannot compile — there is
no iconless window.

## Why two binaries

On Windows, `-H windowsgui` links the GUI subsystem and removes the console —
which is exactly what a CLI needs. One binary cannot be both, so the project
ships `mytool` for the terminal and `mytool-gui` for the desktop.

## Verify it without a display

```bash
./mytool-gui --version   # prints the version and exits
./mytool-gui --help      # prints usage and exits
```

Both return before `ShowAndRun`, so a `windows-latest` or headless Linux runner
can prove the binary loads and starts without needing a desktop session.
