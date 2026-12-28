"""Sandbox entrypoint for predicted-predictions-week-01 (program/v1, Python 3.13).

The grading sandbox is network-isolated with env_secrets: false. The only
scored artifact is PREDICTED.json, the bind-by-receipt file linking this
entry to the fresh predicted.gg agent "Steady Par Capital". This program
copies it byte-for-byte from the repository root (/bot) to /output.
Live trading runs outside the sandbox via trader.py on our own machine.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    src = bot_dir / "PREDICTED.json"
    dst = output_dir / "PREDICTED.json"
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(src, dst)
    except OSError as exc:
        print(f"cannot copy {src} to {dst}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
