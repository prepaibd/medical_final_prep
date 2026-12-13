#!/usr/bin/env python3
"""Compare the first transcription with an independent second reading (free, local).

  first : raw_facts/<subject>/page_NNN.json
  second: raw_facts/<subject>/_check/page_NNN.json   (same format, made without seeing the first)

Numbered facts are matched by fact number, twist bullets by order, table rows by table + key cell.
Texts are normalised before comparing (spaces, digits, punctuation, Unicode forms), so only real
reading differences are listed. Output: raw_facts/<subject>/_diff_report.md

Usage:
  .venv/bin/python pipeline/compare_readings.py --subject gk [--pages 2-4]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def norm(text: str) -> str:
    t = unicodedata.normalize("NFC", text or "")
    t = t.replace("য়", "য়").replace("ড়", "ড়").replace("ঢ়", "ঢ়")
    t = t.translate(BN_TO_ASCII)
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"[\s।.,;:'\"!\-–—]+", "", t)
    return t.lower()


def keyed_items(page: dict) -> dict[str, str]:
    items: dict[str, str] = {}
    twist = 0
    for block in page.get("blocks", []):
        kind = block.get("kind")
        if kind in ("chapter_banner", "set_banner"):
            items[f"banner:{block.get('chapter_no')}"] = block.get("chapter_title") or ""
        elif kind == "table":
            # match rows by their key cell only (readers may word the table heading differently);
            # a repeated key gets #2, #3 ...
            for row in block.get("rows") or []:
                cells = row.get("cells") if isinstance(row, dict) else row
                if not cells:
                    continue
                key = f"row:{norm(cells[0])[:30]}"
                n = 2
                while key in items:
                    key = f"row:{norm(cells[0])[:30]}#{n}"
                    n += 1
                items[key] = " | ".join(cells)
        else:
            for f in block.get("facts") or []:
                if kind == "information_twist" or not f.get("fact_no"):
                    twist += 1
                    items[f"bullet:{twist}"] = f.get("raw_text", "")
                else:
                    items[f"fact:{(f['fact_no'] or '').translate(BN_TO_ASCII).strip()}"] = f.get("raw_text", "")
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--pages", default=None, help="e.g. 2-4")
    args = ap.parse_args()

    base = BASE_DIR / "raw_facts" / args.subject
    check_dir = base / "_check"
    pages = sorted(check_dir.glob("page_*.json"))
    if args.pages:
        a, b = (int(x) for x in args.pages.split("-"))
        pages = [p for p in pages if a <= int(p.stem.split("_")[1]) <= b]
    if not pages:
        sys.exit(f"No second-reading files in {check_dir}")

    out = [f"# Second-reader diff — {args.subject}", ""]
    total_diff = total_items = 0
    for cp in pages:
        fp = base / cp.name
        if not fp.exists():
            out.append(f"## {cp.stem}: first transcription missing")
            continue
        first, second = keyed_items(json.loads(fp.read_text("utf-8"))), keyed_items(json.loads(cp.read_text("utf-8")))
        keys = list(dict.fromkeys(list(first) + list(second)))
        total_items += len(keys)
        diffs = []
        for k in keys:
            a, b = first.get(k), second.get(k)
            if a is None or b is None:
                diffs.append((k, a, b, "only in " + ("second" if a is None else "first")))
            elif norm(a) != norm(b):
                ratio = difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()
                diffs.append((k, a, b, f"similarity {ratio:.2f}"))
        total_diff += len(diffs)
        out.append(f"## {cp.stem} — {len(diffs)} difference(s) of {len(keys)}")
        for k, a, b, why in diffs:
            out += [f"- **{k}** ({why})", f"  - first : {a}", f"  - second: {b}"]
        out.append("")
    out.insert(2, f"Total: {total_diff} difference(s) in {total_items} item(s) on {len(pages)} page(s).\n")
    report = base / "_diff_report.md"
    report.write_text("\n".join(out), encoding="utf-8")
    print(f"[compare] {total_diff} difference(s) in {total_items} item(s); report: {report.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
