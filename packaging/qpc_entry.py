"""Entry point used by PyInstaller to build the standalone qpc program."""

from qpc.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
