#!/usr/bin/env python3
"""Stage 01: Render scanned source PDFs into page images (free, runs locally).

Default output is JPEG (quality 90) at 180 DPI: same pixel size as PNG — so the AI reads it
equally well and is billed the same — but ~3x smaller, which keeps Batch uploads small.

Usage examples:
  .venv/bin/python pipeline/01_render_pages.py --subject biology --from-page 1 --to-page 5
  .venv/bin/python pipeline/01_render_pages.py --all
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.common import SUBJECT_PATTERNS, find_pdf_for_subject  # noqa: E402

SOURCES_DIR = BASE_DIR / "sources"
RENDER_DIR = BASE_DIR / "rendered_pages"


def render_pdf(
    subject: str,
    pdf_path: Path,
    dpi: int = 180,
    fmt: str = "jpeg",
    from_page: int | None = None,
    to_page: int | None = None,
) -> None:
    if shutil.which("pdftoppm") is None:
        sys.exit("Error: 'pdftoppm' not found. Install poppler (e.g. brew install poppler).")

    out_dir = RENDER_DIR / subject
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = out_dir / "page"

    cmd = ["pdftoppm", "-r", str(dpi)]
    cmd += ["-jpeg", "-jpegopt", "quality=90"] if fmt == "jpeg" else ["-png"]
    if from_page is not None:
        cmd.extend(["-f", str(from_page)])
    if to_page is not None:
        cmd.extend(["-l", str(to_page)])
    cmd.extend([str(pdf_path), str(prefix)])

    print(f"[render] {subject}: {pdf_path.name} (DPI={dpi}, {fmt}, pages={from_page or 1}..{to_page or 'end'})")
    subprocess.run(cmd, check=True)

    # Normalize filenames (page-02.jpg / page-002.png ...) to zero-padded page_002.<ext>
    for img in sorted(list(out_dir.glob("page-*.jpg")) + list(out_dir.glob("page-*.png"))):
        num_str = img.stem.split("-")[-1]
        if num_str.isdigit():
            normalized = out_dir / f"page_{int(num_str):03d}{img.suffix}"
            img.replace(normalized)
            # Drop a stale copy of the same page in the other format
            other = normalized.with_suffix(".png" if img.suffix == ".jpg" else ".jpg")
            if other.exists():
                other.unlink()

    count = len(list(out_dir.glob("page_*.jpg"))) + len(list(out_dir.glob("page_*.png")))
    print(f"[render] {subject}: {count} page image(s) ready in {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render source PDFs to page images.")
    parser.add_argument("--subject", choices=list(SUBJECT_PATTERNS.keys()), help="Subject to render")
    parser.add_argument("--pdf", type=Path, help="Explicit path to a PDF file (requires --subject)")
    parser.add_argument("--all", action="store_true", help="Render all matching PDFs in sources/")
    parser.add_argument("--dpi", type=int, default=180, help="Render resolution (default: 180)")
    parser.add_argument("--format", choices=["jpeg", "png"], default="jpeg", help="Image format (default: jpeg)")
    parser.add_argument("--from-page", type=int, default=None, help="First page (1-based)")
    parser.add_argument("--to-page", type=int, default=None, help="Last page (1-based)")
    args = parser.parse_args()

    if args.all:
        found_any = False
        for subj in SUBJECT_PATTERNS:
            pdf = find_pdf_for_subject(SOURCES_DIR, subj)
            if pdf:
                found_any = True
                render_pdf(subj, pdf, args.dpi, args.format, args.from_page, args.to_page)
        if not found_any:
            sys.exit(f"No PDFs found in {SOURCES_DIR}")
        return

    if not args.subject:
        parser.error("Provide --subject <name> or --all")

    pdf_path = args.pdf or find_pdf_for_subject(SOURCES_DIR, args.subject)
    if not pdf_path or not pdf_path.exists():
        sys.exit(f"Could not find PDF for subject '{args.subject}' in {SOURCES_DIR}")

    render_pdf(args.subject, pdf_path, args.dpi, args.format, args.from_page, args.to_page)


if __name__ == "__main__":
    main()
