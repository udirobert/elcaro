"""``python -m elcaro`` — same entry point as the ``elcaro`` console script."""

from elcaro.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
