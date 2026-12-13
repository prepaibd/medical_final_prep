#!/usr/bin/env python3
"""Make zoomed crops of each page so small Bengali text can be read accurately (free, local).

Each page becomes 4 overlapping tiles: left/right column x top/bottom half.
  rendered_pages/<subject>/crops/page_NNN_L1.jpg  (left column, top half)
  rendered_pages/<subject>/crops/page_NNN_L2.jpg  (left column, bottom half)
  rendered_pages/<subject>/crops/page_NNN_R1.jpg  / _R2.jpg
Uses pdftoppm's own cropping (no Pillow needed).

Usage:
  .venv/bin/python pipeline/crop_columns.py --subject gk
  .venv/bin/python pipeline/crop_columns.py --subject gk --from-page 2 --to-page 4 --dpi 250
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.common import SUBJECT_PATTERNS, find_pdf_for_subject  # noqa: E402

SOURCES_DIR = BASE_DIR / "sources"
RENDER_DIR = BASE_DIR / "rendered_pages"

# Tiles as fractions of the page: (name, x0, y0, x1, y1). Overlap so no line is cut in half unseen.
TILES = [
    ("L1", 0.00, 0.00, 0.54, 0.54),
    ("L2", 0.00, 0.46, 0.54, 1.00),
    ("R1", 0.46, 0.00, 1.00, 0.54),
    ("R2", 0.46, 0.46, 1.00, 1.00),
]


def page_info(pdf: Path) -> tuple[int, float, float]:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", out).group(1))
    m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", out)
    return pages, float(m.group(1)), float(m.group(2))


def main() -> None:
    ap = argparse.ArgumentParser(description="Crop page tiles for accurate reading.")
    ap.add_argument("--subject", required=True, choices=list(SUBJECT_PATTERNS.keys()))
    ap.add_argument("--dpi", type=int, default=220)
    ap.add_argument("--from-page", type=int, default=1)
    ap.add_argument("--to-page", type=int, default=None)
    args = ap.parse_args()

    if shutil.which("pdftoppm") is None:
        sys.exit("Error: 'pdftoppm' not found (brew install poppler).")
    pdf = find_pdf_for_subject(SOURCES_DIR, args.subject)
    if not pdf:
        sys.exit(f"No PDF for subject '{args.subject}' in {SOURCES_DIR}")

    n_pages, w_pt, h_pt = page_info(pdf)
    last = min(args.to_page or n_pages, n_pages)
    W, H = w_pt * args.dpi / 72, h_pt * args.dpi / 72
    out_dir = RENDER_DIR / args.subject / "crops"
    out_dir.mkdir(parents=True, exist_ok=True)

    made = 0
    for page in range(args.from_page, last + 1):
        for name, x0, y0, x1, y1 in TILES:
            stem = out_dir / f"page_{page:03d}_{name}"
            subprocess.run(
                [
                    "pdftoppm", "-r", str(args.dpi), "-f", str(page), "-l", str(page),
                    "-x", str(int(x0 * W)), "-y", str(int(y0 * H)),
                    "-W", str(int((x1 - x0) * W)), "-H", str(int((y1 - y0) * H)),
                    "-jpeg", "-jpegopt", "quality=90", "-singlefile", str(pdf), str(stem),
                ],
                check=True,
            )
            made += 1
    print(f"[crop] {args.subject}: {made} tiles for pages {args.from_page}..{last} in {out_dir}")


if __name__ == "__main__":
    main()
