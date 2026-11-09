# Icon source

`logo.png` is the **only** icon file a project keeps. Everything else is
generated from it at build time:

| Target | What is generated |
|---|---|
| Windows | `internal/tools/winres` writes a `.syso` carrying the icon at 16/32/48/64/256 px, a per-monitor DPI manifest and the version block |
| Fyne window (later) | the same PNG is embedded with `//go:embed` and handed to `App.SetIcon` |
| macOS (later) | an `.icns` built from this PNG |
| Linux (later) | hicolor PNGs plus a `.desktop` file in the archive |

Replace it with your own icon: a square PNG, 512 px or larger, with a
transparent or solid background. Do not commit a generated `.ico`/`.icns`
beside it — two sources drift, and the `.syso` is rebuilt from this one.

The file that ships here is a neutral placeholder (a terminal chevron on a dark
tile) so the pipeline works before a real logo exists.
