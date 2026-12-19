#!/usr/bin/env python3
"""Crea el instalador de Windows de Koma.

Primero arma el paquete con `tools/package_windows.py` (ejecutable, DLL de Qt y
del compilador, ONNX, plugins, modelos y traducciones) y después compila
`installer/Koma.iss` con Inno Setup.

Uso:
    py -3 tools/make_installer.py

Necesita Inno Setup 6. Si `ISCC.exe` no está en el PATH ni en las carpetas
habituales, pásalo con `--iscc "C:\\ruta\\ISCC.exe"`.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_SCRIPT = ROOT / "tools" / "package_windows.py"
ISS = ROOT / "installer" / "Koma.iss"
DIST = ROOT / "dist"


def fail(message: str) -> None:
    print(f"[error] {message}", file=sys.stderr)
    raise SystemExit(1)


def project_version() -> str:
    """Lee la versión de CMakeLists.txt para no repetirla en otro sitio."""
    text = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
    match = re.search(r"project\s*\(\s*Koma\s+VERSION\s+([0-9.]+)", text)
    if not match:
        fail("no encuentro la versión en CMakeLists.txt")
    return match.group(1)


def find_iscc(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        if path.is_file():
            return path
        fail(f"no existe ISCC.exe: {path}")

    from_path = shutil.which("ISCC") or shutil.which("iscc")
    if from_path:
        return Path(from_path)

    local_appdata = Path.home() / "AppData" / "Local"
    candidates = [
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
        local_appdata / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    fail(
        "no encuentro ISCC.exe. Instala Inno Setup 6 "
        "(winget install JRSoftware.InnoSetup) o pasa --iscc."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", default="build", help="Carpeta de compilación dentro del proyecto")
    parser.add_argument("--iscc", help="Ruta a ISCC.exe")
    parser.add_argument("--no-package", action="store_true", help="No rehacer el paquete de dist/")
    args = parser.parse_args()

    version = project_version()
    payload = DIST / f"Koma-{version}-win64"

    if not args.no_package:
        command = [sys.executable, str(PACKAGE_SCRIPT), "--build-dir", args.build_dir]
        print(f"[run  ] {' '.join(command)}")
        result = subprocess.run(command)
        if result.returncode != 0:
            return result.returncode
    if not (payload / "Koma.exe").is_file():
        fail(f"falta el paquete {payload}")

    iscc = find_iscc(args.iscc)
    setup = DIST / f"Koma-{version}-win64-setup.exe"
    command = [
        str(iscc),
        f"/DMyAppVersion={version}",
        f"/DPayloadDir={payload}",
        str(ISS),
    ]
    print(f"[run  ] {' '.join(command)}")
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0:
        return result.returncode

    if not setup.is_file():
        fail(f"Inno Setup terminó pero no encuentro {setup}")
    print(f"[ok  ] instalador: {setup}")
    print(f"[ok  ] tamaño: {setup.stat().st_size / (1024 * 1024):.1f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
