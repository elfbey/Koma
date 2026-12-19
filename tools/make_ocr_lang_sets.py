#!/usr/bin/env python3
"""Genera conjuntos de prueba de OCR por idioma.

Cada idioma tiene su carpeta en `tests/ocr-corpus-lang/<idioma>/` con cuatro
páginas y un `casos.txt` en el formato de `--ocr-score`:

  limpio      texto grande, negro sobre blanco, fuente redonda
  pequeno     texto de 19 px, gris sobre gris claro
  ruido       texto con grano, desenfoque suave y color
  rotulacion  mayúsculas en negrita de cómic, ligeramente ladeadas

Las páginas son sintéticas: el texto esperado es exacto, así que la nota mide
el motor (modelo, diccionario y reglas) sin depender de una transcripción
manual. No sustituyen al corpus real `tests/ocr-corpus`; lo complementan.

Uso:
    py -3 tools/make_ocr_lang_sets.py [--lang es,ru] [--out carpeta]
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "ocr-corpus-lang"
FONTS = Path("C:/Windows/Fonts")

# Una fuente por variante. Todas son de Windows y llevan el juego de caracteres
# del idioma; si falta alguna, la variante usa la primera que exista.
SETS = {
    "es": {
        "limpio": ["arial.ttf", "georgia.ttf"],
        "pequeno": ["georgia.ttf", "arial.ttf"],
        "ruido": ["trebuc.ttf", "arial.ttf"],
        "rotulacion": ["comicbd.ttf", "arialbd.ttf"],
    },
    "en": {
        "limpio": ["arial.ttf", "georgia.ttf"],
        "pequeno": ["georgia.ttf", "arial.ttf"],
        "ruido": ["trebuc.ttf", "arial.ttf"],
        "rotulacion": ["comicbd.ttf", "arialbd.ttf"],
    },
    "ru": {
        "limpio": ["arial.ttf", "times.ttf"],
        "pequeno": ["times.ttf", "arial.ttf"],
        "ruido": ["georgia.ttf", "arial.ttf"],
        "rotulacion": ["comicbd.ttf", "arialbd.ttf"],
    },
    "ja": {
        "limpio": ["yugothm.ttc", "msgothic.ttc"],
        "pequeno": ["msgothic.ttc", "yugothm.ttc"],
        "ruido": ["yugothm.ttc", "msgothic.ttc"],
        "rotulacion": ["yugothb.ttc", "yugothm.ttc", "msgothic.ttc"],
    },
    "zh": {
        "limpio": ["msyh.ttc", "simsun.ttc"],
        "pequeno": ["simsun.ttc", "msyh.ttc"],
        "ruido": ["msyh.ttc", "simsun.ttc"],
        "rotulacion": ["msyhbd.ttc", "msyh.ttc", "simsun.ttc"],
    },
    "ko": {
        "limpio": ["malgun.ttf", "malgunbd.ttf"],
        "pequeno": ["malgun.ttf", "malgunbd.ttf"],
        "ruido": ["malgun.ttf", "malgunbd.ttf"],
        "rotulacion": ["malgunbd.ttf", "malgun.ttf"],
    },
}

TEXTS = {
    "es": [
        "¡NO PUEDO CREERLO!",
        "ESTA ES LA ÚLTIMA VEZ.",
        "¿ADÓNDE VAS?",
        "¡ESPÉRAME!",
        "LA TORMENTA SE ACERCA.",
    ],
    "en": [
        "I CANNOT BELIEVE IT!",
        "THIS IS THE LAST TIME.",
        "WHERE ARE YOU GOING?",
        "WAIT FOR ME!",
        "THE STORM IS COMING.",
    ],
    "ru": [
        "Я НЕ МОГУ В ЭТО ПОВЕРИТЬ!",
        "ЭТО В ПОСЛЕДНИЙ РАЗ.",
        "КУДА ТЫ ИДЕШЬ?",
        "ПОДОЖДИ МЕНЯ!",
        "БУРЯ ПРИБЛИЖАЕТСЯ.",
    ],
    "ja": [
        "信じられない！",
        "これが最後だ。",
        "どこへ行くの？",
        "待って！",
        "嵐が来る。",
    ],
    "zh": [
        "我简直不敢相信！",
        "这是最后一次。",
        "你要去哪里？",
        "等等我！",
        "暴风雨要来了。",
    ],
    "ko": [
        "믿을 수가 없어!",
        "이게 마지막이야.",
        "어디 가는 거야?",
        "기다려!",
        "폭풍이 오고 있어.",
    ],
}

# Tamaño de letra, color de tinta y color de papel por variante.
STYLES = {
    "limpio": (34, (16, 16, 16), (255, 255, 255), False),
    "pequeno": (19, (60, 60, 60), (236, 236, 232), False),
    "ruido": (26, (30, 34, 70), (246, 244, 236), False),
    "rotulacion": (30, (10, 10, 10), (255, 253, 245), True),
}

PAGE = (900, 720)
random.seed(20261213)


def pick_font(names: list[str]) -> Path:
    for name in names:
        path = FONTS / name
        if path.is_file():
            return path
    raise SystemExit(f"No queda ninguna fuente de {names}")


def load_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(pick_font(names)), size)


def draw_bubble(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int],
                text: str, font: ImageFont.FreeTypeFont,
                ink: tuple[int, int, int]) -> None:
    draw.rounded_rectangle(box, radius=26, fill=(255, 255, 255),
                           outline=(30, 30, 30), width=3)
    left, top, right, bottom = box
    # Centrado óptico: se mide el texto y se coloca en el medio útil del globo.
    text_box = draw.textbbox((0, 0), text, font=font)
    width = text_box[2] - text_box[0]
    height = text_box[3] - text_box[1]
    x = left + (right - left - width) / 2 - text_box[0]
    y = top + (bottom - top - height) / 2 - text_box[1]
    draw.text((x, y), text, font=font, fill=ink)


def make_page(lang: str, name: str) -> tuple[Image.Image, list[str]]:
    size, ink, paper, upper = STYLES[name]
    font = load_font(SETS[lang][name], size)
    lines = [line.upper() if upper else line for line in TEXTS[lang]]
    page = Image.new("RGB", PAGE, paper)
    draw = ImageDraw.Draw(page)

    # Cinco globos con una línea cada uno. El ancho se ajusta al texto para que
    # el detector no una dos líneas distintas.
    margin = 30
    top = 34
    gap = 10
    height = (PAGE[1] - 2 * top - 4 * gap) // 5
    for index, line in enumerate(lines):
        bounds = draw.textbbox((0, 0), line, font=font)
        width = bounds[2] - bounds[0]
        box_width = min(PAGE[0] - 2 * margin, max(220, width + 90))
        # Globos alternados a izquierda y derecha: si quedan alineados en una
        # columna, el detector los lee como texto vertical y une los cinco.
        shift = (-1 if index % 2 == 0 else 1) * (135 + random.randint(0, 55))
        left = (PAGE[0] - box_width) // 2 + shift
        left = max(margin, min(PAGE[0] - margin - box_width, left))
        box_top = top + index * (height + gap)
        box = (left, box_top, left + box_width, box_top + height)
        draw_bubble(draw, box, line, font, ink)

    if name == "ruido":
        # Grano y desenfoque suave: letra pequeña con tinta impresa, no vectorial.
        noise = Image.effect_noise(PAGE, 26).convert("L")
        page = Image.blend(page, Image.merge("RGB", (noise, noise, noise)), 0.10)
        page = page.filter(ImageFilter.GaussianBlur(0.6))

    if name == "rotulacion":
        # Un grado y medio: el detector tiene que enderezar la línea.
        page = page.rotate(1.5, resample=Image.BICUBIC, fillcolor=paper)

    return page, lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lang", default=",".join(TEXTS))
    # Permite regenerar en un directorio temporal para comprobar que el
    # conjunto es reproducible sin escribir sobre el que se mide.
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    wanted = [code.strip() for code in args.lang.split(",") if code.strip()]
    out = Path(args.out)

    for lang in wanted:
        if lang not in TEXTS:
            raise SystemExit(f"Idioma desconocido: {lang}")
        folder = out / lang
        folder.mkdir(parents=True, exist_ok=True)
        cases: list[str] = []
        for name in STYLES:
            page, lines = make_page(lang, name)
            file_name = f"{lang}-{name}.png"
            page.save(folder / file_name)
            cases.extend(f"{file_name} | {line}" for line in lines)
            print(f"[ok  ] {folder / file_name} ({len(lines)} textos)", flush=True)
        (folder / "casos.txt").write_text(
            "# Corpus sintético por idioma. Formato: imagen | texto esperado\n"
            "# Generado con tools/make_ocr_lang_sets.py; no editar a mano.\n\n"
            + "\n".join(cases) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
