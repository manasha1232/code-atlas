"""Support running `python -m codeatlas`."""

from __future__ import annotations

import sys

from codeatlas.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
