# screenshot-tool

Capture a screenshot of a single monitor, selected by a **0-indexed** parameter.

Cross-platform (Windows / macOS / Linux) with **no OS-specific dependencies** —
capture and PNG encoding are handled by [`mss`](https://github.com/BoboTiG/python-mss),
a pure-Python ctypes library.

## Usage

Run from source:

```sh
python screenshot.py            # capture screen 0 -> ./screenshot-0-<timestamp>.png
python screenshot.py 1          # capture screen 1 (second monitor)
python screenshot.py 1 -o out.png
python screenshot.py --list     # list monitors with their 0-based indexes
```

Or use a prebuilt binary (no Python required):

```sh
./screenshot 1 -o out.png
```

### Arguments

| Argument        | Description                                                          |
| --------------- | -------------------------------------------------------------------- |
| `index`         | 0-indexed physical monitor to capture (default: `0`).                |
| `-o, --output`  | Output PNG path (default: `./screenshot-<index>-<timestamp>.png`).   |
| `--list`        | List available monitors with their 0-based indexes, then exit.       |

Exit codes: `0` success · `1` no monitors detected · `2` index out of range.

## Run from source

```sh
pip install -r requirements.txt
python screenshot.py --list
```

## Build a standalone executable locally

```sh
pip install -r requirements-dev.txt
pyinstaller --onefile --name screenshot screenshot.py
# -> dist/screenshot  (dist/screenshot.exe on Windows)
```

## CI/CD

[`.github/workflows/build.yml`](.github/workflows/build.yml) builds standalone
executables with PyInstaller on a matrix of `windows-latest`, `macos-latest`,
and `ubuntu-latest`:

- **Every push / pull request** → builds and uploads the three binaries as
  workflow artifacts (for validation).
- **Pushing a `v*` tag** (e.g. `v1.0.0`) → additionally publishes a GitHub
  Release with the three binaries attached:
  `screenshot-windows.exe`, `screenshot-macos`, `screenshot-linux`.

> **Linux note:** the binary builds fine on headless CI, but *running* a capture
> on Linux requires an active X display at runtime.
