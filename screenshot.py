#!/usr/bin/env python3
"""Capture a screenshot of a single monitor, selected by a 0-indexed parameter.

Cross-platform (Windows / macOS / Linux) with no OS-specific dependencies:
capture is handled by `mss`, a pure-Python ctypes library that also ships its
own PNG encoder (`mss.tools.to_png`), so nothing beyond `mss` is required.

Monitor indexing
----------------
`mss` exposes `monitors[0]` as the virtual "all monitors combined" screen and
`monitors[1..n]` as the individual physical monitors. This tool takes a
0-indexed parameter over the *physical* monitors, so `screen N` maps to
`monitors[N + 1]`.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

import mss
import mss.tools


def physical_monitors(sct: "mss.base.MSSBase") -> list[dict]:  # noqa: F821
    """Return the individual physical monitors (drops the combined virtual screen)."""
    return sct.monitors[1:]


def format_monitor(index: int, mon: dict) -> str:
    return (
        f"  [{index}] {mon['width']}x{mon['height']} "
        f"@ {mon['left']},{mon['top']}"
    )


def list_monitors(monitors: list[dict], stream=sys.stdout) -> None:
    print(f"{len(monitors)} monitor(s) available:", file=stream)
    for i, mon in enumerate(monitors):
        print(format_monitor(i, mon), file=stream)


def default_output(index: int) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"screenshot-{index}-{stamp}.png"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Capture a screenshot of a single monitor selected by 0-based index.",
    )
    parser.add_argument(
        "index",
        nargs="?",
        type=int,
        default=0,
        help="0-indexed physical monitor to capture (default: 0).",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output PNG path (default: ./screenshot-<index>-<timestamp>.png).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="List available monitors with their 0-based indexes, then exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    with mss.MSS() as sct:
        monitors = physical_monitors(sct)

        if args.list_only:
            list_monitors(monitors)
            return 0

        if not monitors:
            print("No monitors detected.", file=sys.stderr)
            return 1

        if not (0 <= args.index < len(monitors)):
            print(
                f"Error: screen index {args.index} is out of range "
                f"(valid: 0..{len(monitors) - 1}).",
                file=sys.stderr,
            )
            list_monitors(monitors, stream=sys.stderr)
            return 2

        output = args.output or default_output(args.index)
        shot = sct.grab(monitors[args.index])
        mss.tools.to_png(shot.rgb, shot.size, output=output)

    print(os.path.abspath(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
