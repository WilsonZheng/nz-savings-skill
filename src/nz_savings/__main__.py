"""Module entrypoint for `python3 -m nz_savings`."""

from __future__ import annotations

import sys

from nz_savings.cli import main

if __name__ == "__main__":
    sys.exit(main())
