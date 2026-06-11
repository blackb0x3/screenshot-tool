#!/usr/bin/env python3
"""Capture a screenshot of a monitor (or a region) from the command line.

Cross-platform (Windows / macOS / Linux) with no OS-specific dependencies:
capture is handled by `mss`, a pure-Python ctypes library that also ships its
own PNG encoder (`mss.tools.to_png`), so nothing beyond `mss` is required.

Selecting what to capture
--------------------------
- With no arguments, the **primary** monitor is captured (the one whose origin
  is at 0,0 in virtual-desktop coordinates).
- A positional 0-based index selects a specific physical monitor (see `--list`).
- `--region X,Y,W,H` captures an arbitrary rectangle in virtual-desktop coords.
- `--all` captures every physical monitor, writing one file per monitor.

Monitor indexing
----------------
`mss` exposes `monitors[0]` as the virtual "all monitors combined" screen and
`monitors[1..n]` as the individual physical monitors. This tool indexes the
*physical* monitors 0-based, so `index N` maps to `monitors[N + 1]`.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime

import mss
import mss.tools

__version__ = "1.1.0"


def physical_monitors(sct: "mss.base.MSSBase") -> list[dict]:  # noqa: F821
    """Return the individual physical monitors (drops the combined virtual screen)."""
    return sct.monitors[1:]


def primary_index(monitors: list[dict]) -> int:
    """Index of the primary monitor (origin at 0,0); falls back to 0 if none match."""
    for i, mon in enumerate(monitors):
        if mon["left"] == 0 and mon["top"] == 0:
            return i
    return 0


def format_monitor(index: int, mon: dict, primary: int | None = None) -> str:
    marker = " (primary)" if index == primary else ""
    return (
        f"  [{index}] {mon['width']}x{mon['height']} "
        f"@ {mon['left']},{mon['top']}{marker}"
    )


def list_monitors(monitors: list[dict], stream=sys.stdout) -> None:
    primary = primary_index(monitors)
    print(f"{len(monitors)} monitor(s) available:", file=stream)
    for i, mon in enumerate(monitors):
        print(format_monitor(i, mon, primary), file=stream)


def default_output(label: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"screenshot-{label}-{stamp}.png"


def parse_region(value: str) -> dict:
    """Parse a "X,Y,W,H" string into an mss monitor dict."""
    parts = value.split(",")
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(
            f"region must be 'X,Y,W,H' (got {value!r})."
        )
    try:
        x, y, w, h = (int(p) for p in parts)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"region values must be integers (got {value!r})."
        )
    if w <= 0 or h <= 0:
        raise argparse.ArgumentTypeError(
            f"region width and height must be positive (got W={w}, H={h})."
        )
    return {"left": x, "top": y, "width": w, "height": h}


def select_targets(
    args: argparse.Namespace, monitors: list[dict]
) -> tuple[list[tuple[str, dict]], str | None]:
    """Resolve what to capture into a list of (label, monitor_dict) targets.

    Returns (targets, error). On error, targets is empty and error is a message.
    """
    if not monitors:
        return [], "No monitors detected."

    # Mode combinations that don't make sense.
    if args.all and args.index is not None:
        return [], "--all cannot be combined with a monitor index."
    if args.all and args.region is not None:
        return [], "--all cannot be combined with --region."
    if args.region is not None and args.index is not None:
        return [], "--region cannot be combined with a monitor index."
    if args.all and args.output == "-":
        return [], "--all cannot write to stdout (-o -); it produces multiple files."

    if args.region is not None:
        return [("region", args.region)], None

    if args.all:
        return [(str(i), mon) for i, mon in enumerate(monitors)], None

    if args.index is not None:
        if not (0 <= args.index < len(monitors)):
            return [], (
                f"screen index {args.index} is out of range "
                f"(valid: 0..{len(monitors) - 1})."
            )
        return [(str(args.index), monitors[args.index])], None

    # Default: the primary monitor.
    p = primary_index(monitors)
    return [(str(p), monitors[p])], None


EPILOG = """\
examples:
  screenshot                       capture the primary monitor
  screenshot 1                     capture physical monitor 1 (see --list)
  screenshot --all                 capture every monitor, one file each
  screenshot --region 0,0,800,600  capture an 800x600 rectangle at 0,0
  screenshot 0 -o shot.png         capture monitor 0 to shot.png
  screenshot 0 -o - > shot.png     write PNG bytes to stdout
  screenshot --delay 3             wait 3s, then capture the primary monitor
"""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Capture a screenshot of a monitor or region. "
        "With no arguments, captures the primary monitor.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "index",
        nargs="?",
        type=int,
        default=None,
        help="0-indexed physical monitor to capture "
        "(defaults to the primary monitor, i.e. the one at 0,0).",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output PNG path (default: ./screenshot-<label>-<timestamp>.png). "
        "Use '-' to write PNG bytes to stdout. "
        "With --all, this is treated as an output directory.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="List available monitors with their 0-based indexes, then exit.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--region",
        type=parse_region,
        metavar="X,Y,W,H",
        help="Capture a rectangle: X,Y,W,H in virtual-desktop coords "
        "(negatives allowed).",
    )
    mode.add_argument(
        "--all",
        action="store_true",
        help="Capture every physical monitor, writing one file per monitor.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        metavar="SECONDS",
        help="Wait this many seconds before capturing (default: 0).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"screenshot {__version__}",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    with mss.MSS() as sct:
        monitors = physical_monitors(sct)

        if args.list_only:
            list_monitors(monitors)
            return 0

        targets, error = select_targets(args, monitors)
        if error:
            print(f"Error: {error}", file=sys.stderr)
            if monitors:
                list_monitors(monitors, stream=sys.stderr)
            return 1 if not monitors else 2

        if args.delay > 0:
            time.sleep(args.delay)

        # stdout mode: a single capture written as raw PNG bytes.
        if args.output == "-":
            label, monitor = targets[0]
            shot = sct.grab(monitor)
            png = mss.tools.to_png(shot.rgb, shot.size)
            sys.stdout.buffer.write(png)
            print(f"Wrote {len(png)} bytes to stdout.", file=sys.stderr)
            return 0

        # --all: -o is an output directory; auto-name one file per monitor.
        if args.all:
            out_dir = args.output or "."
            os.makedirs(out_dir, exist_ok=True)
            for label, monitor in targets:
                path = os.path.join(out_dir, default_output(label))
                shot = sct.grab(monitor)
                mss.tools.to_png(shot.rgb, shot.size, output=path)
                print(os.path.abspath(path))
            return 0

        # Single capture to a file.
        label, monitor = targets[0]
        output = args.output or default_output(label)
        shot = sct.grab(monitor)
        mss.tools.to_png(shot.rgb, shot.size, output=output)

    print(os.path.abspath(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
