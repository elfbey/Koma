#!/usr/bin/env python3
"""Incorpora Komika Text desde DaFont con el aviso original de su autor.

DaFont lo publica como 100% Free; Komika.txt permite proyectos comerciales
(pide una aportación a beneficencia). No incorpora fuentes de uso personal.
"""
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def main():
    tree = ET.parse(ROOT / "catalog.qrc")
    resource = tree.getroot().find("qresource")
    existing = {entry.text for entry in resource}
    for pack in ("komika_text", "komika_hands"):
        with urlopen(f"https://dl.dafont.com/dl/?f={pack}", timeout=30) as response:
            data = response.read()
        with ZipFile(BytesIO(data)) as archive:
            notice = archive.read("Komika.txt")
            if b"commercial projects" not in notice:
                raise ValueError("Revisar licencia: ha cambiado el aviso de Komika")
            (ROOT / f"{pack}-LICENSE.txt").write_bytes(notice)
            for name in archive.namelist():
                if not name.lower().endswith(".ttf"):
                    continue
                font = archive.read(name)
                if font[:4] != b"\x00\x01\x00\x00":
                    raise ValueError(f"No es una fuente TrueType: {name}")
                (ROOT / name).write_bytes(font)
                if name not in existing:
                    ET.SubElement(resource, "file").text = name
                    existing.add(name)
                print(f"[ok] {pack}: {name}")
    ET.indent(tree, space="  ")
    tree.write(ROOT / "catalog.qrc", encoding="unicode")
    archive_path = ROOT / "komika_text.zip"
    if archive_path.exists():
        archive_path.unlink()


if __name__ == "__main__":
    main()
