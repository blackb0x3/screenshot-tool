# screenshot-tool

Capture a screenshot of a monitor (or a region) from the command line.

Cross-platform (Windows / macOS / Linux) with **no OS-specific dependencies** —
capture and PNG encoding are handled by [`mss`](https://github.com/BoboTiG/python-mss),
a pure-Python ctypes library.

> **Behaviour change in v1.1.0:** running `screenshot` with no arguments now
> captures the **primary** monitor (the one at `0,0`). In v1.0.0 it captured
> physical index `0`, which is not necessarily the primary on a multi-monitor
> setup. Pass an explicit index to capture a specific monitor.

## Usage

Run from source:

```sh
python screenshot.py                      # capture the PRIMARY monitor
python screenshot.py 1                     # capture physical monitor 1
python screenshot.py --all                 # capture every monitor, one file each
python screenshot.py --region 0,0,800,600  # capture an 800x600 rectangle at 0,0
python screenshot.py 1 -o out.png
python screenshot.py 0 -o - > shot.png     # write PNG bytes to stdout
python screenshot.py --delay 3             # wait 3s, then capture
python screenshot.py --list                # list monitors (primary is marked)
python screenshot.py --version
```

Or use a prebuilt binary (no Python required):

```sh
./screenshot 1 -o out.png
```

### Arguments

| Argument          | Description                                                                                   |
| ----------------- | --------------------------------------------------------------------------------------------- |
| `index`           | 0-indexed physical monitor to capture (defaults to the **primary** monitor, the one at `0,0`).|
| `-o, --output`    | Output PNG path (default: `./screenshot-<label>-<timestamp>.png`). Use `-` for stdout. With `--all`, treated as an output **directory**. |
| `--region X,Y,W,H`| Capture a rectangle in virtual-desktop coords (negatives allowed). Mutually exclusive with an index / `--all`. |
| `--all`           | Capture every physical monitor, one file per monitor.                                         |
| `--delay SECONDS` | Wait this many seconds before capturing (default: `0`).                                       |
| `--list`          | List available monitors with their 0-based indexes (primary marked), then exit.               |
| `--version`       | Print the version and exit.                                                                   |

Exit codes: `0` success · `1` no monitors detected · `2` invalid arguments (index out of range, conflicting modes).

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

[`.github/workflows/build.yml`](.github/workflows/build.yml) runs the test suite,
then builds standalone executables with PyInstaller on a matrix of
`windows-latest`, `macos-latest`, and `ubuntu-latest`:

- **Every push / pull request** → runs `pytest` first (the build is gated on it
  passing), then builds and uploads the three binaries as workflow artifacts.
- **Pushing a `v*` tag** (e.g. `v1.0.0`) → additionally publishes a GitHub
  Release with the three binaries attached:
  `screenshot-windows.exe`, `screenshot-macos`, `screenshot-linux`.

> **Linux note:** the binary builds fine on headless CI, but *running* a capture
> on Linux requires an active X display at runtime.
