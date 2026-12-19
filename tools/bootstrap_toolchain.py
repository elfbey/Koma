#!/usr/bin/env python3
"""Descarga una cadena de herramientas portable para EditorTrad.

No requiere instalador de Qt ni privilegios de administrador: descarga los
paquetes binarios del repositorio online de Qt y los extrae con 7-Zip en
`.toolchain/`.

Uso:
    py -3 tools/bootstrap_toolchain.py

Variables de entorno opcionales:
    QT_MIRROR  espejo base (por defecto https://download.qt.io)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

QT_VERSION = "683"          # Qt 6.8.3 (LTS) -> carpeta qt6_683
QT_PACKAGE = "qt.qt6.683.win64_mingw"

PACKAGES = [
    # (repositorio, nombre del paquete, carpeta de destino dentro de .toolchain/qt)
    # El repositorio de Qt está anidado: qt6_683/qt6_683/Updates.xml
    (f"qt6_{QT_VERSION}/qt6_{QT_VERSION}", QT_PACKAGE, ""),
    ("tools_mingw1310", "qt.tools.win64_mingw1310", ""),
    ("tools_cmake", "qt.tools.cmake", ""),
    ("tools_ninja", "qt.tools.ninja", ""),
]

ROOT = Path(__file__).resolve().parent.parent
MIRROR = os.environ.get("QT_MIRROR", "https://download.qt.io").rstrip("/")
REPO_BASE = f"{MIRROR}/online/qtsdkrepository/windows_x86/desktop"
DEST = ROOT / ".toolchain"
QT_DEST = DEST / "qt"
CACHE = DEST / "downloads"


def find_7zip() -> str:
    candidates = [
        Path(r"C:\Program Files\7-Zip\7z.exe"),
        Path(r"C:\Program Files (x86)\7-Zip\7z.exe"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    found = shutil.which("7z") or shutil.which("7za")
    if found:
        return found
    raise SystemExit("No se encontró 7-Zip. Instálalo o añade 7z al PATH.")


def fetch_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "EditorTrad-bootstrap/1"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def parse_updates(repo: str) -> ET.Element:
    url = f"{REPO_BASE}/{repo}/Updates.xml"
    print(f"[meta] {url}", flush=True)
    return ET.fromstring(fetch_bytes(url))


def package_info(repo: str, name: str) -> tuple[str, str, list[str]]:
    root = parse_updates(repo)
    for package in root.iter("PackageUpdate"):
        if package.findtext("Name") == name:
            version = package.findtext("Version") or ""
            display = package.findtext("DisplayName") or name
            archives = [
                item.text.strip()
                for item in package.iter("DownloadableArchives")
                if item.text and item.text.strip()
            ]
            parts: list[str] = []
            for entry in archives:
                parts.extend(part.strip() for part in entry.split(",") if part.strip())
            if not parts:
                raise SystemExit(f"El paquete {name} no declara archivos descargables.")
            return version, display, parts
    raise SystemExit(f"No se encontró el paquete {name} en {repo}")


def download(url: str, target: Path) -> Path:
    if target.is_file() and target.stat().st_size > 0:
        print(f"[skip] {target.name} ya descargado", flush=True)
        return target
    tmp = target.with_suffix(target.suffix + ".part")
    print(f"[get ] {url}", flush=True)
    request = urllib.request.Request(url, headers={"User-Agent": "EditorTrad-bootstrap/1"})
    with urllib.request.urlopen(request, timeout=300) as response, tmp.open("wb") as handle:
        shutil.copyfileobj(response, handle, length=1 << 20)
    tmp.replace(target)
    return target


def main() -> int:
    seven_zip = find_7zip()
    QT_DEST.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)

    for repo, name, _ in PACKAGES:
        marker = DEST / ("installed_" + name.replace(".", "_") + ".txt")
        if marker.is_file():
            print(f"[skip] {name} ya instalado", flush=True)
            continue
        version, display, archives = package_info(repo, name)
        print(f"[pkg ] {display} ({version})", flush=True)
        for archive in archives:
            # Los paquetes de Qt cuelgan directamente de la carpeta del paquete,
            # sin subcarpeta de versión; el nombre del archivo lleva el prefijo.
            url = f"{REPO_BASE}/{repo}/{name}/{version}{archive}"
            target = CACHE / f"{version}{archive}"
            try:
                download(url, target)
            except Exception as error:  # noqa: BLE001 - se informa y se continúa
                print(f"[fail] {url}: {error}", flush=True)
                return 1
            print(f"[7z  ] {target.name}", flush=True)
            result = subprocess.run(
                [seven_zip, "x", "-y", f"-o{QT_DEST}", str(target)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
            if result.returncode != 0:
                print(f"[fail] no se pudo extraer {target.name}", flush=True)
                return 1

        marker.write_text(version, encoding="utf-8")

    qt_conf = QT_DEST / "bin" / "qt.conf"
    qt_conf.write_text("[Paths]\nPrefix=..\n", encoding="utf-8")
    print(f"[done] Qt portable en {QT_DEST}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
