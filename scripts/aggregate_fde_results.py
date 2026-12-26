"""Thin CLI wrapper to regenerate results/SUMMARY.md and README.md markers."""

from __future__ import annotations

import sys

from fdeplaybooks.cli import main

if __name__ == "__main__":
    sys.exit(main(["aggregate", *sys.argv[1:]]))
