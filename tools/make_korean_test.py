#!/usr/bin/env python3
"""Genera una imagen de prueba con hangul para el OCR de coreano.

La imagen lleva «미오» a 22, 26, 30 y 34 px. Antes de la corrección el modo
automático devolvía «叫» en varios de estos tamaños; el modelo coreano los lee
bien.
"""
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "ocr-coreano"
# Freetype no siempre abre los archivos de C:\Windows\Fonts: se copian a una
# carpeta temporal antes de usarlos.
TEMP = Path(tempfile.mkdtemp(prefix="koma-hangul-"))
SOURCE = r"C:\Windows\Fonts\malgun.ttf"

WIDTH, HEIGHT = 420, 400
image = Image.new("RGB", (WIDTH, HEIGHT), "white")
draw = ImageDraw.Draw(image)
font_path = TEMP / "malgun.ttf"
shutil.copyfile(SOURCE, font_path)

y = 40
for size in (22, 26, 30, 34):
    font = ImageFont.truetype(str(font_path), size)
    draw.text((60, y), "미오", font=font, fill="black")
    y += size + 62

OUT.mkdir(parents=True, exist_ok=True)
target = OUT / "hangul-mi.png"
image.save(target)
shutil.rmtree(TEMP, ignore_errors=True)
print(target)
