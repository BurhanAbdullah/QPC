"""Build a single-file qpc program for the current operating system.

Usage: python packaging/build_binary.py
The result lands in dist/ as qpc-<os>-<arch>[.exe].
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def target_name() -> str:
    system = {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}[platform.system()]
    machine = platform.machine().lower()
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(
        machine, machine
    )
    return f"qpc-{system}-{arch}" + (".exe" if system == "windows" else "")


def main() -> int:
    name = target_name()
    work = ROOT / "build" / "pyinstaller"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--clean",
        "--noconfirm",
        "--name",
        name.removesuffix(".exe"),
        "--paths",
        str(ROOT / "src"),
        "--collect-submodules",
        "argon2",
        "--collect-binaries",
        "argon2",
        "--hidden-import",
        "_cffi_backend",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "pytest",
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(work),
        "--specpath",
        str(work),
        str(ROOT / "packaging" / "qpc_entry.py"),
    ]
    subprocess.run(cmd, check=True, cwd=ROOT)
    built = ROOT / "dist" / name
    if not built.exists():
        print(f"Expected output not found: {built}", file=sys.stderr)
        return 1
    shutil.rmtree(work, ignore_errors=True)
    print(f"Built {built} ({built.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
