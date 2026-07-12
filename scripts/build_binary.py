#!/usr/bin/env python3
from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "tdd-dsl.spec"
OUT_DIR = ROOT / "dist" / "binaries"


def npm_platform_key() -> str:
    system = platform.system().lower()
    machine = platform.machine().lower()

    if system == "darwin":
        os_name = "darwin"
    elif system == "linux":
        os_name = "linux"
    elif system == "windows":
        os_name = "win32"
    else:
        raise SystemExit(f"unsupported OS for binary packaging: {system}")

    if machine in {"x86_64", "amd64"}:
        arch = "x64"
    elif machine in {"arm64", "aarch64"}:
        arch = "arm64"
    else:
        raise SystemExit(f"unsupported arch for binary packaging: {machine}")

    return f"{os_name}-{arch}"


def asset_name(key: str) -> str:
    if key.startswith("win32-"):
        return f"tdd-dsl-{key}.exe"
    return f"tdd-dsl-{key}"


def run_pyinstaller() -> Path:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        str(SPEC),
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)
    built = ROOT / "dist" / ("tdd-dsl.exe" if sys.platform == "win32" else "tdd-dsl")
    if not built.exists():
        raise SystemExit(f"PyInstaller did not produce expected binary at {built}")
    return built


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a named tdd-dsl platform binary")
    parser.add_argument(
        "--platform-key",
        default=None,
        help="Override npm-style platform key (e.g. darwin-arm64)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=OUT_DIR,
        help="Directory for the renamed release asset",
    )
    args = parser.parse_args(argv)

    key = args.platform_key or npm_platform_key()
    name = asset_name(key)
    built = run_pyinstaller()

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / name
    if dest.exists():
        dest.unlink()
    shutil.copy2(built, dest)
    if dest.suffix != ".exe":
        dest.chmod(dest.stat().st_mode | 0o111)

    print(f"wrote {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
