# Icon source

`logo.png` is the **only** icon file a project keeps. Everything else is
generated from it at build time:

| Target | What is generated |
|---|---|
| Windows | `internal/tools/winres` writes a `.syso` carrying the icon at 16/32/48/64/256 px, a per-monitor DPI manifest and the version block — for the CLI and the window alike |
| Fyne window | `build-gui` copies this PNG beside `cmd/<name>-gui`, which embeds it with `//go:embed` and hands it to `App.SetIcon` |
| macOS | `internal/tools/icns` writes `icon.icns` (16/32/64/128/256/512 px entries) for the `.app` bundle — no `iconutil` needed |
| Linux | the PNG and a `.desktop` entry are placed in the archive |

Replace it with your own icon: a square PNG, **512 px or larger**, with a
transparent or solid background. Do not commit a generated `.ico`/`.icns`
beside it — two sources drift, and every generated file is rebuilt from this
one.

The file that ships here is a neutral placeholder (a terminal chevron on a dark
tile) so the pipeline works before a real logo exists.
