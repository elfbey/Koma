#!/usr/bin/env python3
"""Genera el conjunto de retención de OCR por idioma.

Se creó después de ajustar las reglas del motor y NO se usó para ajustarlas.
Cambia a propósito todo lo que el conjunto de ajuste fijó:

  - otra familia y otro trazo (Segoe Print, Impact, Constantia cursiva,
    Verdana negrita, tahoma negrita, Yu Gothic Light, JhengHei, Malgun
    Semilight, Arial Unicode),
  - otro tamaño de página (1100x900, 780x1040 vertical, 1000x760, 1200x820),
  - otros tamaños de letra (16, 22, 42 y 48 px),
  - otros textos, no usados en el conjunto de ajuste,
  - globos pegados a los bordes y a distintas alturas,
  - otro ruido por página: motas, JPEG al 55 %, grano con degradado y página
    ladeada.

Uso:
    py -3 tools/make_ocr_holdout_sets.py [--lang es,ru] [--out carpeta]
"""

from __future__ import annotations

import argparse
import io
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "ocr-corpus-lang-holdout"
FONTS = Path("C:/Windows/Fonts")

# Fuente por variante y idioma. Ninguna se usó en tests/ocr-corpus-lang.
HOLDOUT_FONTS = {
    "en": {
        "esquinas": ["segoepr.ttf"],
        "micro": ["impact.ttf"],
        "italica": ["constani.ttf"],
        "grande": ["verdanab.ttf"],
    },
    "es": {
        "esquinas": ["segoepr.ttf"],
        "micro": ["impact.ttf"],
        "italica": ["constani.ttf"],
        "grande": ["verdanab.ttf"],
    },
    "ru": {
        "esquinas": ["segoepr.ttf"],
        "micro": ["impact.ttf"],
        "italica": ["constani.ttf"],
        "grande": ["tahomabd.ttf"],
    },
    "ja": {
        "esquinas": ["YuGothL.ttc"],
        "micro": ["YuGothR.ttc"],
        "italica": ["msjh.ttc"],
        "grande": ["msjhbd.ttc"],
    },
    "zh": {
        "esquinas": ["msjh.ttc"],
        "micro": ["msjhl.ttc"],
        "italica": ["msyhl.ttc"],
        "grande": ["msjhbd.ttc"],
    },
    "ko": {
        "esquinas": ["malgunsl.ttf"],
        "micro": ["ARIALUNI.ttf"],
        "italica": ["malgun.ttf"],
        "grande": ["ARIALUNI.ttf"],
    },
}

TEXTS = {
    "en": [
        "THE NIGHT IS STILL YOUNG.",
        "DO NOT OPEN THAT DOOR.",
        "WE HAVE TO RUN NOW!",
        "I TOLD YOU SO.",
        "MEET ME AT THE BRIDGE.",
    ],
    "es": [
        "LA NOCHE ES JOVEN TODAVÍA.",
        "NO ABRAS ESA PUERTA.",
        "¡TENEMOS QUE CORRER!",
        "TE LO DIJE.",
        "ENCUÉNTRAME EN EL PUENTE.",
    ],
    "ru": [
        "НОЧЬ ЕЩЁ МОЛОДА.",
        "НЕ ОТКРЫВАЙ ЭТУ ДВЕРЬ.",
        "НАМ НУЖНО БЕЖАТЬ!",
        "Я ЖЕ ТЕБЕ ГОВОРИЛ.",
        "ВСТРЕТИМСЯ У МОСТА.",
    ],
    "ja": [
        "夜はまだこれからだ。",
        "その扉を開けるな。",
        "今すぐ逃げよう！",
        "だから言っただろ。",
        "橋で待っている。",
    ],
    "zh": [
        "夜晚才刚刚开始。",
        "别打开那扇门。",
        "我们得赶紧跑！",
        "我早就说过了。",
        "在桥上等我。",
    ],
    "ko": [
        "밤은 이제 시작이야.",
        "그 문을 열지 마.",
        "지금 당장 도망쳐!",
        "내가 말했잖아.",
        "다리에서 만나.",
    ],
}

# tamaño de letra, tamaño de página, tinta y papel por variante.
STYLES = {
    "esquinas": {"size": 42, "page": (1100, 900), "ink": (18, 18, 18),
                 "paper": (250, 248, 242), "stroke": 0},
    "micro": {"size": 16, "page": (780, 1040), "ink": (35, 35, 35),
              "paper": (255, 255, 255), "stroke": 0},
    "italica": {"size": 22, "page": (1000, 760), "ink": (40, 30, 60),
                "paper": (238, 234, 225), "stroke": 0},
    "grande": {"size": 48, "page": (1200, 820), "ink": (12, 12, 12),
               "paper": (252, 246, 232), "stroke": 0},
}

random.seed(20261213 + 7)


def font_path(names: list[str]) -> Path:
    for name in names:
        path = FONTS / name
        if path.is_file():
            return path
    raise SystemExit(f"No se encontró ninguna de estas fuentes: {names}")


def draw_bubble(draw, box, text, font, ink, stroke) -> None:
    left, top, right, bottom = box
    draw.rounded_rectangle((left + 5, top + 6, right + 5, bottom + 6),
                           radius=22, fill=(210, 208, 200))
    draw.rounded_rectangle(box, radius=22, fill=(255, 255, 253),
                           outline=(25, 25, 25), width=3)
    text_box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke)
    width = text_box[2] - text_box[0]
    height = text_box[3] - text_box[1]
    x = left + (right - left - width) / 2 - text_box[0]
    y = top + (bottom - top - height) / 2 - text_box[1]
    draw.text((x, y), text, font=font, fill=ink, stroke_width=stroke,
              stroke_fill=ink)


def make_page(lang: str, name: str) -> tuple[Image.Image, list[str]]:
    style = STYLES[name]
    path = font_path(HOLDOUT_FONTS[lang][name])
    lines = TEXTS[lang]
    font = ImageFont.truetype(str(path), style["size"])
    page_size = style["page"]
    page = Image.new("RGB", page_size, style["paper"])

    if name == "italica":
        # Degradado vertical suave en vez de papel plano.
        pixels = page.load()
        for y in range(page_size[1]):
            shade = int(18 * y / page_size[1])
            for x in range(page_size[0]):
                r, g, b = pixels[x, y]
                pixels[x, y] = (max(0, r - shade), max(0, g - shade), max(0, b - shade))

    draw = ImageDraw.Draw(page)
    width_page, height_page = page_size
    gap = 14
    band = (height_page - 2 * 40 - 4 * gap) // 5
    # Posiciones fijas: bordes y alturas distintas, nunca una columna centrada.
    anchors = [0.02, 0.96, 0.06, 0.90, 0.35]
    for index, line in enumerate(lines):
        bounds = draw.textbbox((0, 0), line, font=font, stroke_width=style["stroke"])
        text_width = bounds[2] - bounds[0]
        box_width = min(width_page - 60, max(180, text_width + 74))
        if anchors[index] > 0.5:      # pegado a la derecha
            left = int(width_page * anchors[index]) - box_width
        else:                          # pegado a la izquierda
            left = int(width_page * anchors[index])
        left = max(20, min(width_page - 20 - box_width, left))
        top = 40 + index * (band + gap)
        box = (left, top, left + box_width, top + band)
        draw_bubble(draw, box, line, font, style["ink"], style["stroke"])

    if name == "esquinas":
        # Motas de escaneo: puntos negros y blancos sueltos.
        pixels = page.load()
        count = int(width_page * height_page * 0.0025)
        for _ in range(count):
            x = random.randrange(width_page)
            y = random.randrange(height_page)
            pixels[x, y] = (0, 0, 0) if random.random() < 0.5 else (255, 255, 255)

    if name == "micro":
        # Artefactos de JPEG: se guarda y se vuelve a abrir con calidad baja.
        buffer = io.BytesIO()
        page.save(buffer, format="JPEG", quality=55)
        buffer.seek(0)
        page = Image.open(buffer).convert("RGB")

    if name == "italica":
        page = page.filter(ImageFilter.GaussianBlur(0.35))
        noise = Image.effect_noise(page.size, 10).convert("L")
        page = Image.blend(page, Image.merge("RGB", (noise, noise, noise)), 0.04)

    if name == "grande":
        page = page.rotate(2.5, resample=Image.BICUBIC, fillcolor=style["paper"])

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
            print(f"[ok  ] {folder / file_name}", flush=True)
        (folder / "casos.txt").write_text(
            "# Conjunto de retención: no se usó para ajustar el OCR.\n"
            "# Formato: imagen | texto esperado\n"
            "# Generado con tools/make_ocr_holdout_sets.py; no editar a mano.\n\n"
            + "\n".join(cases) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
