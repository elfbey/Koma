#!/usr/bin/env python3
"""Descarga el catálogo abierto de comparación, sin instalar fuentes en Windows."""
from pathlib import Path
from urllib.request import urlopen
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONTS = {
    "architectsdaughter": ["architectsdaughter/v20/KtkxAKiDZI_td1Lkx62xHZHDtgO_Y-bvTYlg5g.ttf"],
    "bangers": ["bangers/v25/FeVQS0BTqb0h60ACH55Q3Q.ttf"],
    "comicneue": ["comicneue/v9/4UaHrEJDsxBrF37olUeD96rp4g.ttf", "comicneue/v9/4UaErEJDsxBrF37olUeD_xHM8pxUKw.ttf"],
    "handlee": ["handlee/v20/-F6xfjBsISg9aMakPm3wpg.ttf"],
    "kalam": ["kalam/v18/YA9Qr0Wd4kDdMtD6GjLMkiE.ttf", "kalam/v18/YA9dr0Wd4kDdMthROCI.ttf", "kalam/v18/YA9Qr0Wd4kDdMtDqHTLMkiE.ttf"],
    "neucha": ["neucha/v18/q5uGsou0JOdh94bfvQlo.ttf"],
    "patrickhand": ["patrickhand/v25/LDI1apSQOAYtSuYWp8ZhfYe8XsLO.ttf"],
}


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    catalog = ROOT / "catalog.qrc"
    tree = ET.parse(catalog)
    resource = tree.getroot().find("qresource")
    existing = {entry.text for entry in resource}
    resources = []
    for family, urls in FONTS.items():
        license_url = f"https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/OFL.txt"
        with urlopen(license_url, timeout=30) as response:
            (ROOT / f"{family}-OFL.txt").write_bytes(response.read())
        for index, url in enumerate(urls):
            name = f"{family}-{index}.ttf"
            with urlopen("https://fonts.gstatic.com/s/" + url, timeout=30) as response:
                data = response.read()
            if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO"):
                raise ValueError(f"No es una fuente: {name}")
            (ROOT / name).write_bytes(data)
            resources.append(f'    <file>{name}</file>')
        print(f"[ok] {family}: {len(urls)} variantes + OFL")
    # Familias complementarias: descarga archivos estáticos originales y OFL,
    # no versiones CSS segmentadas. Conserva el catálogo DaFont ya incorporado.
    for family in ("comicrelief", "indieflower",
                   "shadowsintolight", "shortstack", "pangolin",
                   "caveat", "gochihand", "delius", "coveredbyyourgrace",
                   "anton", "antonio", "bebasneue", "oswald", "yanonekaffeesatz",
                   "robotocondensed", "barlowcondensed", "cutivemono",
                   "courierprime", "pressstart2p", "blackopsone", "frederickathegreat"):
        base = f"https://raw.githubusercontent.com/google/fonts/main/ofl/{family}/"
        with urlopen(base + "OFL.txt", timeout=30) as response:
            notice = response.read()
        if b"SIL OPEN FONT LICENSE" not in notice.upper():
            raise ValueError(f"Revisar licencia de {family}")
        (ROOT / f"{family}-OFL.txt").write_bytes(notice)
        with urlopen(f"https://api.github.com/repos/google/fonts/contents/ofl/{family}", timeout=30) as response:
            entries = json.load(response)
        names = sorted(entry["name"] for entry in entries if entry["name"].endswith(".ttf"))
        if not names:
            raise ValueError(f"Sin archivos TTF para {family}")
        for name in names:
            with urlopen(base + name, timeout=30) as response:
                data = response.read()
            if data[:4] != b"\x00\x01\x00\x00":
                raise ValueError(f"No es TrueType: {name}")
            filename = f"{family}-{name}"
            (ROOT / filename).write_bytes(data)
            resources.append(f'    <file>{filename}</file>')
        print(f"[ok] {family}: {len(names)} variantes + OFL")
    for line in resources:
        name = ET.fromstring(line.strip()).text
        if name not in existing:
            ET.SubElement(resource, "file").text = name
            existing.add(name)
    ET.indent(tree, space="  ")
    tree.write(catalog, encoding="unicode")


if __name__ == "__main__":
    main()
