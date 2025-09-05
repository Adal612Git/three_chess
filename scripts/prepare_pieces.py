#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
SHEET_PATH = ROOT / "img" / "pieces.png"
OUT_DIR = ROOT / "assets" / "pieces"


PIECE_ORDER: List[str] = [
    "king",
    "queen",
    "bishop",
    "knight",
    "rook",
    "pawn",
]

TARGET_SIZE = (128, 128)


def ensure_paths() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_sheet(path: Path) -> Image.Image:
    if not path.exists():
        sys.exit(f"No se encontró el sprite sheet: {path}. Colócalo y reintenta.")
    img = Image.open(path).convert("RGBA")
    return img


def slice_grid(sheet: Image.Image, rows: int = 2, cols: int = 6) -> List[Image.Image]:
    w, h = sheet.size
    if w % cols != 0 or h % rows != 0:
        sys.exit(
            f"Tamaño del sheet no divisible por la grilla {rows}x{cols}. "
            f"Sheet: {w}x{h}. Ajusta filas/columnas u orden en el script."
        )
    cell_w = w // cols
    cell_h = h // rows
    tiles: List[Image.Image] = []
    for r in range(rows):
        for c in range(cols):
            box = (c * cell_w, r * cell_h, (c + 1) * cell_w, (r * cell_h) + cell_h)
            tile = sheet.crop(box)
            tiles.append(tile)
    return tiles


def save_piece(img: Image.Image, name: str) -> None:
    # Redimensionado de alta calidad manteniendo alfa
    scaled = img.resize(TARGET_SIZE, Image.LANCZOS)
    out_path = OUT_DIR / f"{name}.png"
    scaled.save(out_path, format="PNG")


def tint_green_preserve_shading(img: Image.Image) -> Image.Image:
    # img debe ser RGBA. Mantener alpha original, mapear luminancia a gama de verdes.
    rgba = img.convert("RGBA")
    alpha = rgba.split()[3]
    gray = ImageOps.grayscale(rgba)
    # Mapear sombras a verde oscuro y luces a verde claro para mantener sombreado
    tinted = ImageOps.colorize(gray, black="#0d3f0d", white="#b6ffb6")
    tinted = tinted.convert("RGBA")
    tinted.putalpha(alpha)
    return tinted


def main() -> None:
    ensure_paths()
    sheet = load_sheet(SHEET_PATH)

    tiles = slice_grid(sheet, rows=2, cols=6)
    if len(tiles) != 12:
        sys.exit("Se esperaban 12 celdas (2 filas x 6 columnas). Revisa el sheet.")

    # Orden real confirmado: fila 0 = negras, fila 1 = blancas
    black_tiles = tiles[:6]
    white_tiles = tiles[6:]

    if len(white_tiles) != len(PIECE_ORDER) or len(black_tiles) != len(PIECE_ORDER):
        sys.exit("La cantidad de piezas por fila no coincide con PIECE_ORDER.")

    # Guardar sets blanco y negro
    for img, name in zip(white_tiles, PIECE_ORDER):
        print(f"Generado white_{name}.png \t recorte: {img.size[0]}x{img.size[1]}")
        save_piece(img, f"white_{name}")
    for img, name in zip(black_tiles, PIECE_ORDER):
        print(f"Generado black_{name}.png \t recorte: {img.size[0]}x{img.size[1]}")
        save_piece(img, f"black_{name}")

    # Generar set verde a partir del set blanco, preservando sombreado
    for img, name in zip(white_tiles, PIECE_ORDER):
        green = tint_green_preserve_shading(img)
        print(f"Generado green_{name}.png \t recorte: {img.size[0]}x{img.size[1]}")
        save_piece(green, f"green_{name}")

    print(f"Listo. Imágenes generadas en: {OUT_DIR}")


if __name__ == "__main__":
    main()
