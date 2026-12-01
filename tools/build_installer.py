#!/usr/bin/env python3
"""
أداة بناء حزمة التثبيت الاحترافية لبرنامج FlexDown.
Automated build pipeline: PyInstaller + Inno Setup -> release/FlexDown_Setup_v1.0.0.exe
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ISS_FILE = ROOT_DIR / "installer" / "FlexDown.iss"

ISCC_CANDIDATES = [
    shutil.which("iscc"),
    r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    r"C:\Program Files\Inno Setup 6\ISCC.exe",
    str(Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe"),
]


def find_iscc() -> Path:
    """Locate Inno Setup 6 compiler (ISCC.exe)."""
    for cand in ISCC_CANDIDATES:
        if cand and Path(cand).exists():
            return Path(cand)
    raise FileNotFoundError(
        "Inno Setup 6 (ISCC.exe) not found. Install it with: winget install JRSoftware.InnoSetup"
    )


def main() -> int:
    print("[1/2] Building FlexDown application with PyInstaller...")
    pyinstaller_cmd = [sys.executable, "-m", "PyInstaller", "FlexDown.spec", "--noconfirm"]
    subprocess.run(pyinstaller_cmd, cwd=ROOT_DIR, check=True)

    iscc = find_iscc()
    print(f"[2/2] Compiling Windows Setup installer with {iscc}...")
    subprocess.run([str(iscc), str(ISS_FILE)], cwd=ROOT_DIR, check=True)

    output_exe = ROOT_DIR / "release" / "FlexDown_Setup_v1.0.0.exe"
    if output_exe.exists():
        size_mb = output_exe.stat().st_size / (1024 * 1024)
        print(f"Success! Installer created at: {output_exe} ({size_mb:.1f} MiB)")
        return 0

    print("Error: Expected installer file was not created.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
