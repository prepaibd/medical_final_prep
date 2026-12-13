#!/usr/bin/env python3
"""Build raw_facts/<subject>/_facts.json from the per-page files (free, local, no API).

The per-page files raw_facts/<subject>/page_NNN.json are written by Claude reading the page images
(rules: pipeline/prompts/claude_extract_gk.md). This step orders them, assigns chapters and ids,
parses exam tags and checks the numbering (see pipeline/facts_builder.py).

Usage:
  .venv/bin/python pipeline/02b_build_facts.py --subject gk
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.facts_builder import build_subject  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Build _facts.json from per-page raw facts.")
    ap.add_argument("--subject", required=True)
    args = ap.parse_args()
    if build_subject(BASE_DIR / "raw_facts", args.subject) is None:
        sys.exit(f"No page files in raw_facts/{args.subject}/")


if __name__ == "__main__":
    main()
