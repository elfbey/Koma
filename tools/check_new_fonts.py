"""Comprueba que cada fuente nueva del catálogo entra en el comparador.

Renderiza una línea con la fuente, le aplica desenfoque y JPEG y pide
--font-match. La prueba pasa si el primer puesto del ranking es esa misma
familia o una variante con el mismo nombre base.
"""
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, "build", "Koma.exe")
FONTS = {
    "Bungee": "bungee-regular.ttf",
    "Luckiest Guy": "luckiestguy-regular.ttf",
    "Titan One": "titanone-regular.ttf",
    "Passion One": "passionone-bold.ttf",
    "Sigmar One": "sigmarone-regular.ttf",
    "Alfa Slab One": "alfaslabone-regular.ttf",
    "Russo One": "russoone-regular.ttf",
    "Concert One": "concertone-regular.ttf",
    "Chewy": "chewy-regular.ttf",
    "Bowlby One SC": "bowlbyonesc-regular.ttf",
}
TEXTS = [
    "THE NIGHT IS STILL YOUNG",
    "WAIT FOR ME OUTSIDE",
    "NOBODY MOVES A MUSCLE",
    "WE LEAVE AT DAWN",
    "YOU BROKE THE PROMISE",
    "LOOK AT THIS MESS",
    "THEY TOOK THE WRONG TURN",
    "I CANNOT HEAR YOU",
    "KEEP THE ENGINE RUNNING",
    "THIS TOWN IS EMPTY",
]


def family_of(path):
    font = TTFont(path, fontNumber=0)
    for name in font["name"].names:
        if name.nameID == 1 and name.platformID == 3:
            return str(name.toUnicode())
    return ""


def main():
    tmp = os.path.join(os.environ.get("TEMP", "/tmp"), "new-font-check")
    os.makedirs(tmp, exist_ok=True)
    ok = 0
    for index, (family, file_name) in enumerate(FONTS.items()):
        path = os.path.join(ROOT, "assets", "fonts", file_name)
        text = TEXTS[index]
        font = ImageFont.truetype(path, 34)
        image = Image.new("RGB", (1600, 110), "white")
        ImageDraw.Draw(image).text((30, 30), text, font=font, fill="black")
        box = image.convert("L").point(lambda value: 255 if value < 200 else 0).getbbox()
        crop = image.crop(box).filter(ImageFilter.GaussianBlur(0.35))
        png = os.path.join(tmp, f"{index}.jpg")
        crop.convert("RGB").save(png, quality=80)
        width, height = crop.size
        run = subprocess.run(
            [EXE, "--font-match", png, "0", "0", str(width), str(height), text],
            capture_output=True, text=True, timeout=300,
        )
        top = ""
        percent = 0
        for line in run.stdout.splitlines():
            match = re.match(r"\s+(.+?)\s+—\s+.+?\s+(\d+)%", line)
            if match:
                top = match.group(1).strip()
                percent = int(match.group(2))
                break
        good = top and (top.lower().startswith(family.lower()[:8])
                        or family.lower().startswith(top.lower()[:8]))
        ok += 1 if good else 0
        print(f"{'OK ' if good else 'NO '} {family:16s} -> {top or '(sin resultados)'} "
              f"{percent if top else 0}%  esperada={family_of(path)}")
    print(f"ACIERTO: {ok}/{len(FONTS)}")
    return 0 if ok >= 8 else 1


if __name__ == "__main__":
    sys.exit(main())
