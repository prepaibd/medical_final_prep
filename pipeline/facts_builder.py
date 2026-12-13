"""Build one clean, ordered fact list per subject from the per-page Stage A files (local, free).

Stage A saves every page as a list of *blocks* in reading order (chapter banner, reference-book
section, extra writers' info, update info, information twist, tables...). A page does not know
what came before it, so this step walks all pages in page order and:

  - gives every fact its chapter (a chapter banner in the middle of a page is handled correctly:
    facts above it stay in the previous chapter);
  - lets a section that continues from the previous page inherit that section's type and writer;
  - numbers Information Twist bullets (T-01, T-02 ...) and table rows (R1.01 ...) per chapter;
  - files Rapid Review tables under a separate "Rapid Review" set per paper;
  - checks that printed fact numbers in each chapter run 1, 2, 3 ... with no gaps or repeats.

Output: raw_facts/<subject>/_facts.json  (+ a printed summary)
"""
from __future__ import annotations

import json
import re
from collections import OrderedDict
from pathlib import Path

BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Review flags copied from the page files onto each fact (pen corrections, unreadable words).
FLAG_KEYS = ("pen_note", "uncertain", "uncertain_reason", "resolution", "low_confidence_note", "resolved", "user_note",
             "skip_mcq", "skip_mcq_reason", "correction")

SECTION_LABELS = {
    "reference_book": "রেফারেন্স বুক",
    "extra_writers_info": "এক্সট্রা রাইটার'স ইনফো",
    "update_info": "আপডেট ইনফো",
    "information_twist": "ইনফরমেশন টুইস্ট",
    "table": "টেবিল",
    "other_section": "অন্যান্য",
}

# ---------------------------------------------------------------------------
# Exam tags
# ---------------------------------------------------------------------------

# A bracket counts as an exam tag only if it starts with an exam code and a colon, e.g.
# "[MAT: 20-21; 19-20; DAT: 19-20]" or "[BCS: 22nd, 14th]". Other brackets — K₄[Fe(CN)₆],
# [H⁺], [রাইবোসোম বিহীন] — are left alone.
TAG_BRACKET_RE = re.compile(r"\[\s*([A-Za-z][A-Za-z .\-]{1,15}:[^\[\]]*)\]")
TAG_PREFIX_RE = re.compile(r"^\s*([A-Za-z][A-Za-z .\-]{1,15}?)\s*:\s*(.+)$")


def parse_exam_tags(raw_text: str) -> list[str]:
    """'[MAT: 20-21; 19-20; DAT: 19-20]' → ['MAT: 20-21', 'MAT: 19-20', 'DAT: 19-20'] (anywhere in the text)."""
    tags: list[str] = []
    for group in TAG_BRACKET_RE.findall(raw_text):
        prefix = None
        for part in re.split(r"[;,]", group):
            part = part.strip()
            if not part:
                continue
            m = TAG_PREFIX_RE.match(part)
            if m:
                prefix, value = m.group(1).strip().upper(), m.group(2).strip()
            else:
                value = part
            if prefix and value and not any(ch in value for ch in "…?"):  # skip cut-off values like "1…th"
                tag = f"{prefix}: {value}"
                if tag not in tags:
                    tags.append(tag)
    return tags


def fact_number(fact_no: str | None) -> int | None:
    if not fact_no:
        return None
    cleaned = fact_no.translate(BN_TO_ASCII).strip().rstrip("।.)")
    return int(cleaned) if cleaned.isdigit() else None


def row_to_text(columns: list[str], row: list[str]) -> str:
    """Turn a table row into one fact line, e.g. 'Porifera → ছিদ্রাল প্রাণী'."""
    cells = [c.strip() for c in row]
    if not cells:
        return ""
    if len(cells) == 1:
        return cells[0]
    if len(cells) == 2:
        return f"{cells[0]} → {cells[1]}"
    named = [
        f"{(columns[i].strip() if i < len(columns) and columns[i].strip() else f'কলাম {i + 1}')}: {cells[i]}"
        for i in range(1, len(cells))
    ]
    return f"{cells[0]} → " + "; ".join(named)


def slugify_paper(paper: str) -> str:
    lower = (paper or "").lower()
    if "বাংলাদেশ" in paper:
        return "bangladesh"
    if "আন্তর্জাতিক" in paper:
        return "international"
    if "উদ্ভিদ" in paper or "botany" in lower:
        return "botany"
    if "প্রাণি" in paper or "zoology" in lower:
        return "zoology"
    if "১ম" in paper or "1st" in lower:
        return "paper1"
    if "২য়" in paper or "২য়" in paper or "2nd" in lower:
        return "paper2"
    cleaned = re.sub(r"[^a-z0-9]+", "_", lower).strip("_")
    return cleaned or "main"


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------


def build_subject(raw_facts_dir: Path, subject: str, quiet: bool = False) -> dict | None:
    subj_dir = raw_facts_dir / subject
    page_files = sorted(subj_dir.glob("page_*.json")) if subj_dir.exists() else []
    if not page_files:
        return None

    chapters: "OrderedDict[str, dict]" = OrderedDict()
    facts: list[dict] = []
    warnings: list[str] = []

    paper = ""
    chapter_key: str | None = None
    last_banner_page: dict[str, int] = {}
    # Running section state (carried across pages for "continued" blocks)
    section = {"kind": None, "heading": None, "author": None, "columns": [], "table_idx": 0, "table_rows": 0}
    counters: dict[str, dict[str, int]] = {}
    prev_page_num = None

    def open_chapter(key: str, info: dict, page: int) -> None:
        nonlocal chapter_key
        if key in chapters and last_banner_page.get(key) != page:
            warnings.append(
                f"page {page}: chapter id '{key}' appears again (first on page "
                f"{chapters[key]['first_page']}). A paper header was probably missed — check these pages."
            )
        chapters.setdefault(key, {**info, "chapter_id": key, "first_page": page, "pages": [], "fact_count": 0,
                                  "by_section": {}})
        last_banner_page[key] = page
        chapter_key = key
        counters.setdefault(key, {"twist": 0, "table": 0})
        section.update({"kind": None, "heading": None, "author": None, "columns": [], "table_idx": 0, "table_rows": 0})

    for pf in page_files:
        page = json.loads(pf.read_text(encoding="utf-8"))
        pnum = page["page"]
        if prev_page_num is not None and pnum != prev_page_num + 1:
            warnings.append(f"pages {prev_page_num + 1}..{pnum - 1} are not extracted yet (gap)")
        prev_page_num = pnum

        if page.get("paper"):
            paper = page["paper"].strip()

        for block in page.get("blocks", []):
            kind = block.get("kind")

            if kind == "chapter_banner":
                no = block.get("chapter_no")
                if no is None:
                    warnings.append(f"page {pnum}: chapter banner without a number — skipped")
                    continue
                no_str = str(no).translate(BN_TO_ASCII).strip()
                if "." in no_str:
                    major_s, minor_s = no_str.split(".", 1)
                    major = int(major_s)
                    key = f"{slugify_paper(paper)}_ch{major:02d}_{minor_s}"
                    ch_no = major
                else:
                    ch_no = int(no_str)
                    key = f"{slugify_paper(paper)}_ch{ch_no:02d}"
                open_chapter(key, {"type": "chapter", "paper": paper, "chapter_no": ch_no,
                                   "chapter_title": (block.get("chapter_title") or "").strip()}, pnum)
                continue

            if kind == "rapid_review_banner":
                key = f"{slugify_paper(paper)}_rapid_review"
                open_chapter(key, {"type": "rapid_review", "paper": paper, "chapter_no": None,
                                   "chapter_title": "Rapid Review"}, pnum)
                continue

            if kind == "set_banner":
                # A stand-alone numbered set that is not a chapter, e.g. "সাম্প্রতিক তথ্যাবলি"
                # (its numbers restart at ০১, so it must not be merged into the chapter before it).
                title = (block.get("chapter_title") or block.get("heading") or "").strip()
                slug = "recent" if "সাম্প্রতিক" in title else (block.get("set_id") or "extra")
                key = f"{slugify_paper(paper)}_{slug}"
                open_chapter(key, {"type": "set", "paper": paper, "chapter_no": None,
                                   "chapter_title": title}, pnum)
                continue

            # --- a content block: work out which section it belongs to ---
            table_continues = False
            if kind == "continued":
                if section["kind"] is None:
                    warnings.append(f"page {pnum}: a 'continued' section with nothing before it")
                kind = section["kind"] or "other_section"
                heading, author = section["heading"], block.get("author") or section["author"]
                columns = block.get("columns") or section["columns"]
            else:
                heading = block.get("heading")
                author = block.get("author")
                columns = block.get("columns") or []
                if kind == "table" and not heading and section["kind"] == "table" and (
                    not columns or columns == section["columns"]
                ):
                    # a table running over from the previous block/page: keep its title, columns and numbering
                    heading, columns, table_continues = section["heading"], section["columns"], True
            section.update({"kind": kind, "heading": heading, "author": author, "columns": columns})
            if kind == "table" and not table_continues:
                section["table_idx"], section["table_rows"] = 0, 0

            if chapter_key is None:
                open_chapter("unassigned", {"type": "unassigned", "paper": paper, "chapter_no": None,
                                            "chapter_title": "(before the first chapter banner)"}, pnum)
                warnings.append(f"page {pnum}: facts found before any chapter banner → 'unassigned'")

            ch = chapters[chapter_key]
            if pnum not in ch["pages"]:
                ch["pages"].append(pnum)
            cnt = counters[chapter_key]

            items: list[tuple[str, str, dict]] = []
            if kind == "table":
                if not table_continues or not section["table_idx"]:
                    cnt["table"] += 1
                    section["table_idx"], section["table_rows"] = cnt["table"], 0
                for row in block.get("rows") or []:
                    # A row is a list of cells, or {"cells": [...], "pen_note": ..., "uncertain": ...}
                    flags = {}
                    if isinstance(row, dict):
                        flags = {k: row[k] for k in FLAG_KEYS if row.get(k)}
                        row = row.get("cells") or []
                    text = row_to_text(columns, row)
                    if text:
                        section["table_rows"] += 1
                        fid = f"R{section['table_idx']}.{section['table_rows']:02d}"
                        items.append((fid, text, {"table_columns": columns, "table_row": row, **flags}))
            else:
                for f in block.get("facts") or []:
                    printed = (f.get("fact_no") or "").strip()
                    if kind == "information_twist" or not printed:
                        if kind == "information_twist":
                            cnt["twist"] += 1
                            fid = f"T-{cnt['twist']:02d}"
                        else:
                            fid = f"U{pnum}-{len(items) + 1}"
                            warnings.append(f"page {pnum}: an unnumbered item in a '{kind}' section → id {fid}")
                    else:
                        fid = printed
                    items.append((fid, f.get("raw_text", "").strip(), {k: f[k] for k in FLAG_KEYS if f.get(k)}))

            for fid, text, extra in items:
                facts.append({
                    "chapter_id": chapter_key,
                    "page": pnum,
                    "section": kind,
                    "section_heading": heading,
                    "author": author,
                    "fact_no": fid,
                    "raw_text": text,
                    "exam_tags": parse_exam_tags(text),
                    **extra,
                })
                ch["fact_count"] += 1
                ch["by_section"][kind] = ch["by_section"].get(kind, 0) + 1

    # --- numbering check per chapter (printed numbers only) ---
    for key, ch in chapters.items():
        nums = [fact_number(f["fact_no"]) for f in facts if f["chapter_id"] == key]
        nums = [n for n in nums if n is not None]
        if not nums:
            continue
        seen, dups = set(), []
        for n in nums:
            if n in seen:
                dups.append(n)
            seen.add(n)
        missing = [n for n in range(1, max(nums) + 1) if n not in seen]
        ch["numbered_max"] = max(nums)
        ch["numbered_missing"] = missing
        ch["numbered_duplicates"] = sorted(set(dups))
        if missing:
            warnings.append(f"{key}: printed numbers missing {short_list(missing)} — re-check those pages")
        if dups:
            warnings.append(f"{key}: printed numbers repeated {short_list(sorted(set(dups)))}")

    result = {
        "subject": subject,
        "pages_extracted": [json.loads(p.read_text(encoding="utf-8"))["page"] for p in page_files],
        "chapters": list(chapters.values()),
        "facts": facts,
        "warnings": warnings,
    }
    (subj_dir / "_facts.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if not quiet:
        print_summary(result)
    return result


def short_list(nums: list[int], limit: int = 12) -> str:
    s = ", ".join(str(n) for n in nums[:limit])
    return s + (f" … (+{len(nums) - limit} more)" if len(nums) > limit else "")


def print_summary(result: dict) -> None:
    print(f"\n[facts] {result['subject']}: {len(result['facts'])} facts in {len(result['chapters'])} chapter set(s)")
    for ch in result["chapters"]:
        parts = ", ".join(f"{SECTION_LABELS.get(k, k)} {v}" for k, v in ch["by_section"].items())
        title = ch.get("chapter_title") or ""
        print(f"  {ch['chapter_id']:<24} {title[:28]:<28} {ch['fact_count']:>4} facts  ({parts})")
    if result["warnings"]:
        print(f"  ⚠ {len(result['warnings'])} warning(s):")
        for w in result["warnings"][:25]:
            print(f"    - {w}")
        if len(result["warnings"]) > 25:
            print(f"    … see raw_facts/{result['subject']}/_facts.json for all")
    print(f"  saved: raw_facts/{result['subject']}/_facts.json")
