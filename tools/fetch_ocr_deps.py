#!/usr/bin/env python3
"""Descarga las dependencias del OCR real de EditorTrad.

No requiere administrador ni Qt externo: obtiene el runtime de ONNX Runtime
(paquete NuGet, que es un zip), la cabecera de su API C, un modelo PP-OCRv4 de
reconocimiento y su diccionario. Todo queda en `.deps/` dentro del proyecto.

Uso:
    py -3 tools/fetch_ocr_deps.py
"""

from __future__ import annotations

import argparse
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ORT_VERSION = "1.20.1"
ANDROID_ORT_VERSION = "1.20.0"
ANDROID_AAR_URL = (
    "https://repo1.maven.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/"
    f"{ANDROID_ORT_VERSION}/onnxruntime-android-{ANDROID_ORT_VERSION}.aar"
)
ANDROID_NUGET_URL = (
    "https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/"
    f"{ANDROID_ORT_VERSION}/microsoft.ml.onnxruntime.{ANDROID_ORT_VERSION}.nupkg"
)
NUGET_URL = (
    "https://api.nuget.org/v3-flatcontainer/microsoft.ml.onnxruntime/"
    f"{ORT_VERSION}/microsoft.ml.onnxruntime.{ORT_VERSION}.nupkg"
)
MODEL_URL = (
    "https://huggingface.co/SWHL/RapidOCR/resolve/main/"
    "PP-OCRv4/ch_PP-OCRv4_rec_infer.onnx"
)
DET_MODEL_URL = (
    "https://huggingface.co/SWHL/RapidOCR/resolve/main/"
    "PP-OCRv4/ch_PP-OCRv4_det_infer.onnx"
)
# Modelo latino de PP-OCRv5: distingue mejor mayúsculas/minúsculas y puntuación
# en texto pequeño. Trae su diccionario en los metadatos del ONNX (clave
# «character»), así que no hace falta descargarlo por separado.
LATIN_MODEL_URL = (
    "https://huggingface.co/pitapo/rapidocr/resolve/main/"
    "onnx/PP-OCRv5/rec/latin_PP-OCRv5_rec_mobile_infer.onnx"
)
# Modelo inglés de PP-OCRv5: reconoce el apóstrofo (`YOU'D`) y las comillas
# rectas mejor que el latino. Tampoco incluye acentos, así que solo se usa con
# líneas que no los lleven; el latino queda para el español.
ENGLISH_MODEL_URL = (
    "https://huggingface.co/pitapo/rapidocr/resolve/main/"
    "onnx/PP-OCRv5/rec/en_PP-OCRv5_rec_mobile_infer.onnx"
)
# Modelo CJK de PP-OCRv5: chino, japonés (hiragana, katakana y kanji) y texto
# girado. La exportación no lleva el diccionario en los metadatos, así que se
# descarga aparte; debe ser el de la misma conversión.
CJK_MODEL_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "onnx/PP-OCRv5/rec/ch_PP-OCRv5_rec_mobile.onnx"
)
CJK_DICT_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "paddle/PP-OCRv5/rec/ch_PP-OCRv5_rec_mobile/ppocrv5_dict.txt"
)
# Modelo coreano de PP-OCRv5: el diccionario CJK no tiene hangul, así que el
# coreano necesita su propio modelo (88 % sobre el conjunto coreano).
KOREAN_MODEL_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "onnx/PP-OCRv5/rec/korean_PP-OCRv5_rec_mobile.onnx"
)
KOREAN_DICT_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "paddle/PP-OCRv5/rec/korean_PP-OCRv5_rec_mobile/ppocrv5_korean_dict.txt"
)
# Modelo eslavo de PP-OCRv5: ruso, ucraniano y bielorruso. Es el que sirve para
# los cómics rusos; el CJK y el latino no tienen cirílico.
ESLAV_MODEL_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "onnx/PP-OCRv5/rec/eslav_PP-OCRv5_rec_mobile.onnx"
)
ESLAV_DICT_URL = (
    "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
    "paddle/PP-OCRv5/rec/eslav_PP-OCRv5_rec_mobile/ppocrv5_eslav_dict.txt"
)
DICT_URL = (
    "https://raw.githubusercontent.com/PaddlePaddle/PaddleOCR/main/"
    "ppocr/utils/ppocr_keys_v1.txt"
)

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / ".deps"
ORT_DIR = DEPS / "onnxruntime"
MODEL_DIR = DEPS / "models"
HEADERS = [
    "build/native/include/onnxruntime_c_api.h",
    "build/native/include/onnxruntime_ep_c_api.h",
    "build/native/include/onnxruntime_float16.h",
]


def download(url: str, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_file() and target.stat().st_size > 0:
        print(f"[skip] {target.name}", flush=True)
        return target
    tmp = target.with_suffix(target.suffix + ".part")
    print(f"[get ] {url}", flush=True)
    request = urllib.request.Request(url, headers={"User-Agent": "EditorTrad-deps/1"})
    with urllib.request.urlopen(request, timeout=300) as response, tmp.open("wb") as handle:
        shutil.copyfileobj(response, handle, length=1 << 20)
    tmp.replace(target)
    print(f"[ok  ] {target.name} ({target.stat().st_size} bytes)", flush=True)
    return target


def extract_headers(package: Path, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package) as archive:
        members = set(archive.namelist())
        for header in HEADERS:
            if header not in members:
                raise SystemExit(f"El paquete NuGet no contiene la cabecera requerida: {header}")
            name = Path(header).name
            with archive.open(header) as source, (output_dir / name).open("wb") as target:
                shutil.copyfileobj(source, target)
            print(f"[ok  ] {name}", flush=True)


def fetch_onnxruntime() -> None:
    package = download(NUGET_URL, DEPS / "downloads" / f"onnxruntime-{ORT_VERSION}.nupkg")
    (ORT_DIR / "bin").mkdir(parents=True, exist_ok=True)
    extract_headers(package, ORT_DIR / "include")

    with zipfile.ZipFile(package) as archive:
        dll = "runtimes/win-x64/native/onnxruntime.dll"
        if dll not in set(archive.namelist()):
            raise SystemExit("El paquete NuGet no contiene onnxruntime.dll de win-x64.")
        with archive.open(dll) as source, (ORT_DIR / "bin" / "onnxruntime.dll").open("wb") as target:
            shutil.copyfileobj(source, target)
        print("[ok  ] onnxruntime.dll", flush=True)


def fetch_onnxruntime_android(abi: str) -> None:
    package = download(
        ANDROID_AAR_URL,
        DEPS / "downloads" / f"onnxruntime-android-{ANDROID_ORT_VERSION}.aar",
    )
    headers_package = download(
        ANDROID_NUGET_URL,
        DEPS / "downloads" / f"onnxruntime-android-headers-{ANDROID_ORT_VERSION}.nupkg",
    )
    output_dir = DEPS / "onnxruntime-android"
    library_dir = output_dir / abi
    library_dir.mkdir(parents=True, exist_ok=True)
    extract_headers(headers_package, output_dir / "include")

    member = f"jni/{abi}/libonnxruntime.so"
    with zipfile.ZipFile(package) as archive:
        if member not in set(archive.namelist()):
            raise SystemExit(f"El AAR de ONNX Runtime no contiene {member}.")
        with archive.open(member) as source, (library_dir / "libonnxruntime.so").open("wb") as target:
            shutil.copyfileobj(source, target)
    print(f"[ok  ] {library_dir / 'libonnxruntime.so'}", flush=True)


def fetch_model() -> None:
    download(DET_MODEL_URL, MODEL_DIR / "det.onnx")
    download(MODEL_URL, MODEL_DIR / "rec.onnx")
    download(DICT_URL, MODEL_DIR / "ppocr_keys_v1.txt")
    download(LATIN_MODEL_URL, MODEL_DIR / "latin_rec.onnx")
    download(ENGLISH_MODEL_URL, MODEL_DIR / "en_rec.onnx")
    download(CJK_MODEL_URL, MODEL_DIR / "cjk_rec.onnx")
    download(CJK_DICT_URL, MODEL_DIR / "ppocrv5_dict.txt")
    download(KOREAN_MODEL_URL, MODEL_DIR / "korean_rec.onnx")
    download(KOREAN_DICT_URL, MODEL_DIR / "ppocrv5_korean_dict.txt")
    download(ESLAV_MODEL_URL, MODEL_DIR / "eslav_rec.onnx")
    download(ESLAV_DICT_URL, MODEL_DIR / "ppocrv5_eslav_dict.txt")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--android",
        action="store_true",
        help="Descarga ONNX Runtime Android AAR y sus cabeceras C.",
    )
    parser.add_argument(
        "--abi",
        default="arm64-v8a",
        choices=("arm64-v8a", "armeabi-v7a", "x86_64"),
        help="ABI Android que se descargará (por defecto: arm64-v8a).",
    )
    args = parser.parse_args()

    if args.android:
        fetch_onnxruntime_android(args.abi)
    else:
        fetch_onnxruntime()
    fetch_model()
    print(f"[done] dependencias de OCR en {DEPS}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
