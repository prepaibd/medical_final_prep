#!/usr/bin/env python3
"""Phase 2 checks on extracted raw facts (free, local).

Rebuilds raw_facts/<subject>/_facts.json, then checks:
  - numbering per chapter (gaps / repeats) and page gaps        (from facts_builder)
  - numbered facts without "→" (often a wrong line join or a missed arrow)
  - table rows whose cell count differs from the header, empty cells
  - brackets that look like exam tags but did not parse, unbalanced brackets
  - pages from the page map that are not extracted yet
  - every fact flagged pen_note / uncertain (for the user to decide)
Writes raw_facts/<subject>/_verify_report.md and prints a short summary.

Usage:
  .venv/bin/python pipeline/verify_facts.py --subject gk
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.facts_builder import build_subject  # noqa: E402

EXAM_CODE_RE = re.compile(r"\[[^\[\]]*\b(BCS|MAT|DAT|DU|CU|RU|JU|AFMC|NU)\b[^\[\]]*\]")


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify extracted raw facts.")
    ap.add_argument("--subject", required=True)
    args = ap.parse_args()

    result = build_subject(BASE_DIR / "raw_facts", args.subject, quiet=True)
    if result is None:
        sys.exit(f"No page files in raw_facts/{args.subject}/")

    problems: list[str] = list(result["warnings"])
    flagged: list[dict] = []

    for f in result["facts"]:
        where = f"p{f['page']} {f['chapter_id']} #{f['fact_no']}"
        text = f["raw_text"]
        if not text:
            problems.append(f"{where}: empty text")
        if f["section"] in ("other_section", "continued") and f["fact_no"][:1] not in ("T", "U") and "→" not in text:
            problems.append(f"{where}: numbered fact without '→' — check the line join: {text[:70]}")
        if "table_row" in f:
            cols = f.get("table_columns") or []
            row = f["table_row"]
            if cols and len(row) != len(cols):
                problems.append(f"{where}: row has {len(row)} cells, header has {len(cols)}: {row}")
            if any(not str(c).strip() for c in row):
                problems.append(f"{where}: empty cell in row {row}")
        if text.count("[") != text.count("]") or text.count("(") != text.count(")"):
            problems.append(f"{where}: unbalanced brackets: {text[:80]}")
        tag_like = len(EXAM_CODE_RE.findall(text))
        if tag_like and not f["exam_tags"]:
            problems.append(f"{where}: exam-tag bracket not parsed (format?): {text[-60:]}")
        if f.get("pen_note") or f.get("uncertain"):
            flagged.append(f)

    # page map coverage
    page_map_path = BASE_DIR / "rendered_pages" / args.subject / "page_map.json"
    missing_pages: list[int] = []
    if page_map_path.exists():
        pm = json.loads(page_map_path.read_text(encoding="utf-8"))
        expected = set()
        for part in pm["parts"]:
            expected.update(range(part["pages"][0], part["pages"][1] + 1))
        missing_pages = sorted(expected - set(result["pages_extracted"]))

    # report
    lines = [f"# Verify report — {args.subject}", ""]
    lines.append(f"- Pages extracted: {len(result['pages_extracted'])}"
                 + (f" (not yet: {len(missing_pages)} page(s))" if missing_pages else ""))
    lines.append(f"- Facts: {len(result['facts'])} in {len(result['chapters'])} set(s)")
    lines.append(f"- Problems: {len(problems)} · Flagged for review: {len(flagged)}")
    lines += ["", "## Sets", "", "| set | title | pages | facts | numbered max | missing |", "|---|---|---|---|---|---|"]
    for ch in result["chapters"]:
        pages = f"{min(ch['pages'])}–{max(ch['pages'])}" if ch["pages"] else ""
        lines.append(f"| {ch['chapter_id']} | {ch.get('chapter_title') or ''} | {pages} | {ch['fact_count']} | "
                     f"{ch.get('numbered_max', '')} | {', '.join(map(str, ch.get('numbered_missing', [])[:10]))} |")
    lines += ["", "## Problems", ""] + ([f"- {p}" for p in problems] or ["- none"])
    lines += ["", "## Flagged for the user (pen notes / uncertain)", ""]
    if flagged:
        lines += ["| page | set | fact | printed text | pen note | uncertain |", "|---|---|---|---|---|---|"]
        for f in flagged:
            lines.append(f"| {f['page']} | {f['chapter_id']} | {f['fact_no']} | {f['raw_text'].replace('|', '/')} | "
                         f"{f.get('pen_note', '')} | {f.get('uncertain_reason', '') if f.get('uncertain') else ''} |")
    else:
        lines.append("- none")
    report = BASE_DIR / "raw_facts" / args.subject / "_verify_report.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[verify] {args.subject}: {len(result['facts'])} facts, {len(problems)} problem(s), "
          f"{len(flagged)} flagged, {len(missing_pages)} page(s) not extracted")
    for p in problems[:30]:
        print(f"  - {p}")
    if len(problems) > 30:
        print(f"  … {len(problems) - 30} more in {report.relative_to(BASE_DIR)}")
    print(f"  report: {report.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
