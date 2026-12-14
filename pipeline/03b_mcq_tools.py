#!/usr/bin/env python3
"""Phase 3 tooling for the agent-written MCQ corpus (free, local, no API).

  prepare     : raw_facts/<subject>/_facts.json → data/<subject>/_work/<chapter_id>.facts.json
                (eligible facts only: not `uncertain` / `skip_mcq` / SKIP_FACTS), plus part splits.
  assemble    : data/<subject>/_parts/<chapter_id>__*.json → data/<subject>/<chapter_id>.json (ChapterFile)
                ids, exam tags, pdf, reference_book, and verbatim source facts come from _facts.json.
  verify      : checks every assembled chapter (schema, coverage, answer keys, distractors,
                chemistry hygiene, math explanations, balance) → data/<subject>/_mcq_report.md
  verify-part : runs the same per-question checks on a standalone part/probe JSON file.

Usage:
  .venv/bin/python pipeline/03b_mcq_tools.py prepare     --subject chemistry [--chapter paper1_ch01] [--part-size 150] [--balanced] [--table-aligned]
  .venv/bin/python pipeline/03b_mcq_tools.py assemble    --subject chemistry [--chapter paper1_ch01]
  .venv/bin/python pipeline/03b_mcq_tools.py verify      --subject chemistry [--chapter paper1_ch01]
  .venv/bin/python pipeline/03b_mcq_tools.py verify-part --subject chemistry --chapter paper2_rapid_review --part-file data/chemistry/_work/_pilot_probe_rr2_t7_t8.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.main import SUBJECT_MAP  # noqa: E402
from app.schemas import ChapterFile, Question  # noqa: E402
from pipeline.common import find_pdf_for_subject  # noqa: E402

BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
MC_OPTIONS = {"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}
TAG_RE = re.compile(r"\[\s*[A-Za-z][A-Za-z .\-]{1,15}:[^\[\]]*\]")
SET_CHAPTER_NO = {"recent": 90, "rapid_review": 91}

# Explicitly audited non-testable or book-corrupted rows skipped cleanly (logged in _mcq_report.md).
SKIP_FACTS: dict[tuple[str, str, str], str] = {
    ("chemistry", "paper1_ch05", "T-02"): "heading-only twist stub ('শীতলীকরণের ক্ষেত্রে,')",
    ("chemistry", "paper2_ch02", "T-19"): "heading-only twist stub ('শনাক্তকরণঃ')",
    ("chemistry", "paper2_ch02", "T-28"): "heading-only twist stub ('কিছু পলিমারের ব্যবহারঃ')",
    ("chemistry", "paper1_rapid_review", "R6.08"): "corrupted book table row (copy-pasted halide order from R6.09)",
    ("chemistry", "paper2_rapid_review", "R7.06"): "corrupted book table row (wrong Rosenmund reaction; correct row in R7.11)",
}

# Rapid Review sets are long (300+ table rows), so they are served as several themed sets.
# Each entry: (first table no, last table no, title). Rows are grouped by their table number R<n>;
# a row without a table number (e.g. U29-1) goes to the first group. Question ids keep the
# original chapter id, so progress saved against them stays valid.
SET_SPLITS: dict[tuple[str, str], list[tuple[int, int, str]]] = {
    ("gk", "bangladesh_rapid_review"): [
        (1, 11, "ভূগোল: সীমান্ত, নদী, দ্বীপ, চর, পাহাড় ও ফসল"),
        (12, 21, "ইতিহাস: জনপদ, রাজধানী, ইংরেজ শাসন ও ভাষা শহিদ"),
        (22, 31, "মুক্তিযুদ্ধ: অপারেশন, খেতাব, স্বীকৃতি, সাহিত্য ও গান"),
        (32, 37, "মুক্তিযুদ্ধ: চলচ্চিত্র, স্থাপনা ও ভাস্কর্য"),
        (38, 50, "রাষ্ট্র ও প্রতিষ্ঠান: ঢাবি, ইপিআই, নৃ-গোষ্ঠী, সংবিধান, সংসদ, জাদুঘর"),
        (51, 58, "সাহিত্য ও সংস্কৃতি: সংবাদপত্র, সাহিত্যে প্রথম, ছদ্মনাম, বৌদ্ধ বিহার, দিবস"),
        (59, 99, "প্রথম ও বৃহত্তম"),
    ],
    ("gk", "international_rapid_review"): [
        (1, 8, "বিশ্বযুদ্ধ, চুক্তি ও মুদ্রা"),
        (9, 13, "পার্লামেন্ট/আইনসভা ও ভৌগলিক উপনাম"),
        (14, 22, "পূর্বনাম, দ্বীপ, সমুদ্রবন্দর ও প্রণালি"),
        (23, 27, "পর্বত, সীমারেখা ও চিকিৎসাবিজ্ঞানে প্রথম"),
        (28, 34, "জাতিসংঘ মহাসচিব ও আন্তর্জাতিক সংস্থা"),
        (35, 99, "দিবস, সংবাদ ও বিমান সংস্থা, বৃহত্তম ও ক্ষুদ্রতম"),
    ],
}


def split_group_index(groups: list[tuple[int, int, str]], fact_no: str) -> int:
    m = re.match(r"R(\d+)\.", fact_no)
    if not m:
        return 0
    n = int(m.group(1))
    for i, (lo, hi, _title) in enumerate(groups):
        if lo <= n <= hi:
            return i
    raise ValueError(f"table R{n} is outside every split group")


def assembled_paths(subject: str, cid: str) -> list[Path]:
    """The chapter file(s) assemble writes for one chapter id (several when the set is split)."""
    groups = SET_SPLITS.get((subject, cid))
    d = BASE_DIR / "data" / subject
    if groups:
        return [d / f"{cid}_{i + 1}.json" for i in range(len(groups))]
    return [d / f"{cid}.json"]


_BOOK_RULES: dict[str, list[dict]] = {}


def book_page_for(subject: str, pdf_page: int) -> int | None:
    """Printed book page for a PDF page, from rendered_pages/<subject>/page_map.json book_page_rules."""
    if subject not in _BOOK_RULES:
        pm = BASE_DIR / "rendered_pages" / subject / "page_map.json"
        rules = []
        if pm.exists():
            rules = json.loads(pm.read_text(encoding="utf-8")).get("book_page_rules") or []
        _BOOK_RULES[subject] = rules
    for r in _BOOK_RULES[subject]:
        if r["pdf_from"] <= pdf_page <= r["pdf_to"]:
            return pdf_page + r["offset"]
    return None


FORBIDDEN_OPTIONS = {
    "সবগুলো",
    "উপরের সবগুলো",
    "উপরোক্ত সবগুলো",
    "কোনোটিই নয়",
    "কোনটিই নয়",
    "কোনোটিই না",
    "কোনটিই না",
    "উপরের কোনোটিই নয়",
    "উপরের কোনটিই নয়",
}
PLACEHOLDER_VALUES = {"", "—", "-", "–", "−", "n/a", "none", "null"}

# Convertible ASCII formula patterns (disallowed; Unicode sub/superscripts should be used instead).
# Intentionally allows K_w, K_p, K_c, K_a, K_b, K_sp, pK_a, pK_b, E°_cell, C_rms, S_N1, S_N2, (RT)^(Δn).
ASCII_FORMULA_RE = re.compile(
    r"(?:[A-Za-z\)\]]_[0-9]|10\^[\(\-\+]?[0-9]|[A-Za-z0-9\)]\^[0-9\+\-])"
)
AUTHOR_IN_STEM_RE = re.compile(
    r"(?:স্যারের\s*মতে|ম্যা(?:ডা)?মের\s*মতে|হাজারী\s*স্যার|কবীর\s*স্যার|গুহ\s*স্যার|লিংকন\s*স্যার|হাসান\s*স্যার|আজমল\s*স্যার|আলীম\s*স্যার|আজিবুর\s*স্যার|আশরাফ\s*স্যার|মাজেদা\s*ম্যা(?:ডা)?ম|ইসহাক\s*স্যার|তপন\s*স্যার|প্রামাণিক\s*স্যার)"
)
NUM_TOKEN_RE = re.compile(r"[-–−]?\d+(?:\.\d+)?(?:\s*[×x]\s*10[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]+)?")


def norm_strict(text: str) -> str:
    """Case- and sign-preserving normalizer for duplicate-option detection (Fe²⁺ != Fe³⁺, -5 != 5, CO != Co)."""
    t = unicodedata.normalize("NFC", text or "").translate(BN_TO_ASCII)
    t = t.replace("–", "-").replace("−", "-")
    t = re.sub(r"\s+", "", t)
    t = t.rstrip("।.,;")
    return t


def norm_match(text: str) -> str:
    """Chemistry/Physics-friendly normalizer for KEY? / DISTRACTOR? substring matching."""
    t = unicodedata.normalize("NFC", text or "").translate(BN_TO_ASCII)
    t = t.replace("–", "-").replace("−", "-").replace("×", "x").replace("·", ".")
    t = t.lower()
    # Normalize common chemistry & physics unit synonyms before stripping whitespace
    unit_subs = [
        (r"\bmol\s*/\s*l\b", "moll⁻¹"),
        (r"\bmol\s*dm⁻³", "moll⁻¹"),
        (r"\bmol\s*/\s*dm³", "moll⁻¹"),
        (r"\bmol\s*l⁻¹", "moll⁻¹"),
        (r"\bg\s*/\s*l\b", "gl⁻¹"),
        (r"\bg\s*dm⁻³", "gl⁻¹"),
        (r"\bg\s*l⁻¹", "gl⁻¹"),
        (r"\bg\s*/\s*mol\b", "gmol⁻¹"),
        (r"\bg\.?\s*mol⁻¹", "gmol⁻¹"),
        (r"\bmolar\b", "m"),
        (r"মোলার", "m"),
        (r"\bgm\b", "g"),
        (r"\bcm³", "ml"),
        (r"মিঃ?\s*লিঃ?", "ml"),
        (r"\bm\s*/\s*s²", "ms⁻²"),
        (r"\bm\s*/\s*s\b", "ms⁻¹"),
        (r"\bkm\s*/\s*h\b", "kmh⁻¹"),
        (r"\brad\s*/\s*s\b", "rads⁻¹"),
        (r"\bkg\s*/\s*m³", "kgm⁻³"),
        (r"\bn\s*/\s*m²", "nm⁻²"),
        (r"\bn\s*/\s*m\b", "nm⁻¹"),
        (r"\bw\s*/\s*m²", "wm⁻²"),
        (r"\bv\s*/\s*m\b", "vm⁻¹"),
        (r"\ba\s*/\s*m\b", "am⁻¹"),
        (r"\bj\s*/\s*s\b", "js⁻¹"),
        (r"\bj\s*/\s*c\b", "jc⁻¹"),
        (r"\bn\s*/\s*c\b", "nc⁻¹"),
        (r"\bc\s*/\s*s\b", "cs⁻¹"),
        (r"\bsec⁻¹", "s⁻¹"),
        (r"\bsec\b", "s"),
        (r"সেঃ?\s*মিঃ?|সে\.মি\.|সেমি", "cm"),
        (r"(?<=\d)\s*মিটার\b|(?<=\d)\s*মিঃ", "m"),
        (r"(?<=\d)\s*সেকেন্ড\b|(?<=\d)\s*সেঃ", "s"),
        (r"(?<=\d)\s*কেজি\b", "kg"),
        (r"(?<=\d)\s*জুল\b", "j"),
        (r"(?<=\d)\s*নিউটন\b", "n"),
        (r"(?<=\d)\s*ওয়াট\b", "w"),
        (r"(?<=\d)\s*হার্জ\b", "hz"),
        (r"(?<=\d)\s*ওহম\b", "ω"),
        (r"(?<=\d)\s*ভোল্ট\b", "v"),
        (r"(?<=\d)\s*অ্যাম্পিয়ার\b", "a"),
        (r"(?<=\d)\s*কুলম্ব\b", "c"),
        (r"(?<=\d)\s*প্যাসকেল\b", "pa"),
    ]
    for pat, rep in unit_subs:
        t = re.sub(pat, rep, t)
    # Trim insignificant trailing decimal zeros (0.10 -> 0.1, 2.0 -> 2)
    t = re.sub(r"(\d+\.\d*?[1-9])0+(?![0-9])", r"\1", t)
    t = re.sub(r"(\d+)\.0+(?![0-9])", r"\1", t)
    # Strip spaces and harmless punctuation while keeping signs, '/', decimal dots between digits, and sub/superscripts
    t = re.sub(r"(?<!\d)\.(?!\d)", "", t)
    t = re.sub(r"[\s।,;:'\"‘’“”!?()\[\]]+", "", t)
    return t


def norm(text: str) -> str:
    """Backwards-compatible alias used for general stem/giveaway comparisons."""
    return norm_match(text)


def load_facts(subject: str) -> dict:
    return json.loads((BASE_DIR / "raw_facts" / subject / "_facts.json").read_text(encoding="utf-8"))


def resolve_pdf_name(subject: str) -> str:
    pdf = find_pdf_for_subject(BASE_DIR / "sources", subject)
    if pdf is not None:
        return pdf.name
    raw_dir = BASE_DIR / "raw_facts" / subject
    if raw_dir.exists():
        for p in sorted(raw_dir.glob("page_*.json")):
            try:
                page_data = json.loads(p.read_text(encoding="utf-8"))
                if page_data.get("pdf"):
                    return page_data["pdf"]
            except Exception:
                continue
    return f"{subject}.pdf"


def skip_reason(subject: str, f: dict) -> str | None:
    if f.get("uncertain"):
        return f"uncertain: {f.get('uncertain_reason') or 'flagged'}"
    if f.get("skip_mcq"):
        return str(f.get("skip_mcq_reason") or "skip_mcq")
    return SKIP_FACTS.get((subject, f["chapter_id"], f["fact_no"]))


def eligible(subject: str, f: dict) -> bool:
    return skip_reason(subject, f) is None


def chapter_no_for(ch: dict) -> int:
    if ch.get("chapter_no") is not None:
        return int(ch["chapter_no"])
    for suffix, no in SET_CHAPTER_NO.items():
        if ch["chapter_id"].endswith(suffix):
            return no
    return 99


def infer_reference_book(facts: list[dict]) -> str:
    authors = [f.get("author") for f in facts if f.get("section") == "reference_book" and f.get("author")]
    if not authors:
        return ""
    return Counter(authors).most_common(1)[0][0]


def format_source_section(f: dict) -> str | None:
    heading = f.get("section_heading") or None
    author = f.get("author") or None
    if heading and author and author not in heading:
        return f"{heading} ({author})"
    return heading


def brackets_balanced(text: str) -> bool:
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = set(pairs.values())
    stack: list[str] = []
    for ch in text:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            if not stack or stack.pop() != ch:
                return False
    return not stack


def is_math_fact(f: dict) -> bool:
    return (f.get("section_heading") or "").strip() == "গাণিতিক সমস্যাবলি"


def answer_side(f: dict) -> str:
    """The part of the fact that holds the answer (after the final arrow, final '=' for math, or non-placeholder table cells)."""
    if f.get("table_row"):
        return " ".join(c for c in f["table_row"][1:] if c.strip().lower() not in PLACEHOLDER_VALUES)
    text = TAG_RE.sub("", f["raw_text"]).strip()
    # Strip trailing bracketed explanation notes like [Na(11) → 1s² ...] so rsplit finds the real answer arrow
    text_no_tail_note = re.sub(r"\s*\[[^\[\]]*→[^\[\]]*\]\s*\.?$", "", text).strip()
    if is_math_fact(f):
        rhs = text_no_tail_note.rsplit("→", 1)[1] if "→" in text_no_tail_note else text_no_tail_note
        if "=" in rhs and not ("i." in rhs and "ii." in rhs):
            return rhs.rsplit("=", 1)[1].strip()
        return rhs.strip()
    if "→" in text_no_tail_note:
        return text_no_tail_note.rsplit("→", 1)[1].strip()
    if " — " in text_no_tail_note:
        return text_no_tail_note.rsplit(" — ", 1)[1].strip()
    return text_no_tail_note


def extract_numeric_tokens(text: str) -> list[str]:
    t = unicodedata.normalize("NFC", text or "").translate(BN_TO_ASCII)
    t = t.replace("–", "-").replace("−", "-")
    raw = [m.group(0).replace(" ", "").replace("×", "x") for m in NUM_TOKEN_RE.finditer(t)]
    out = []
    for tok in raw:
        tok = re.sub(r"(\d+\.\d*?[1-9])0+(?![0-9])", r"\1", tok)
        tok = re.sub(r"(\d+)\.0+(?![0-9])", r"\1", tok)
        out.append(tok)
    return out


def compute_parts(
    facts: list[dict],
    part_size: int,
    balanced: bool = False,
    table_aligned: bool = False,
    forced_parts: int | None = None,
) -> list[tuple[int, int, int]]:
    """Return list of (part_no, start_idx, end_idx_exclusive) slices."""
    n = len(facts)
    if n == 0:
        return []
    k = forced_parts if forced_parts and forced_parts > 0 else max(1, math.ceil(n / part_size))
    if k == 1:
        return [(1, 0, n)]

    is_table_only = all(f.get("section") == "table" for f in facts)
    if table_aligned and is_table_only:
        # Group consecutive rows by section_heading so no table is ever split across parts
        groups: list[tuple[int, int]] = []
        start = 0
        for i in range(1, n):
            if facts[i].get("section_heading") != facts[i - 1].get("section_heading"):
                groups.append((start, i))
                start = i
        groups.append((start, n))

        target = n / k
        slices: list[tuple[int, int, int]] = []
        cur_start = 0
        cur_len = 0
        for g_idx, (gs, ge) in enumerate(groups):
            glen = ge - gs
            rem_parts = k - len(slices) - 1
            rem_groups = len(groups) - g_idx - 1
            if cur_len > 0 and rem_parts > 0:
                # Cut before this group if adding it overshoots target more than cutting now,
                # or if we must leave at least 1 group per remaining part.
                if rem_groups < rem_parts or abs((cur_len + glen) - target) > abs(cur_len - target):
                    slices.append((len(slices) + 1, cur_start, gs))
                    cur_start = gs
                    cur_len = 0
            cur_len += glen
        slices.append((len(slices) + 1, cur_start, n))
        return slices

    if balanced:
        base, rem = divmod(n, k)
        slices = []
        idx = 0
        for p in range(1, k + 1):
            sz = base + (1 if p <= rem else 0)
            slices.append((p, idx, idx + sz))
            idx += sz
        return slices

    return [(i // part_size + 1, i, min(i + part_size, n)) for i in range(0, n, part_size)]


# ---------------------------------------------------------------------------
def cmd_prepare(
    subject: str,
    only: str | None,
    part_size: int,
    balanced: bool,
    table_aligned: bool,
    forced_parts: int | None,
) -> None:
    data = load_facts(subject)
    work = BASE_DIR / "data" / subject / "_work"
    work.mkdir(parents=True, exist_ok=True)
    for ch in data["chapters"]:
        cid = ch["chapter_id"]
        if only and cid != only:
            continue
        all_ch = [f for f in data["facts"] if f["chapter_id"] == cid]
        facts = [f for f in all_ch if eligible(subject, f)]
        skipped = [f for f in all_ch if not eligible(subject, f)]
        ref_book = infer_reference_book(facts)
        out = {
            "chapter_id": cid,
            "chapter_title": ch.get("chapter_title"),
            "paper": ch.get("paper"),
            "reference_book": ref_book,
            "facts": [
                {
                    "fact_id": f["fact_no"],
                    "page": f.get("page"),
                    "section": f["section"],
                    "section_heading": f.get("section_heading"),
                    "author": f.get("author"),
                    "raw_text": f["raw_text"],
                    "table_columns": f.get("table_columns"),
                    "table_row": f.get("table_row"),
                    "resolution": f.get("resolution"),
                    "pen_note": f.get("pen_note"),
                    "user_note": f.get("user_note"),
                    "correction": f.get("correction"),
                }
                for f in facts
            ],
        }
        (work / f"{cid}.facts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        slices = compute_parts(
            facts,
            part_size=part_size,
            balanced=balanced,
            table_aligned=table_aligned,
            forced_parts=forced_parts if only else None,
        )
        part_desc = ", ".join(
            f"p{p}[{s}:{e} ({e - s}) {facts[s]['fact_no']}…{facts[e - 1]['fact_no']}]"
            for p, s, e in slices
        )
        skip_str = f" ({len(skipped)} skipped: {[f['fact_no'] for f in skipped]})" if skipped else ""
        print(f"[prepare] {cid:<22} {len(facts):>4} facts{skip_str} | {part_desc}")


# ---------------------------------------------------------------------------
def build_question_obj(subject: str, cid: str, it: dict, f: dict, pdf_name: str) -> dict:
    ascii_id = f["fact_no"].translate(BN_TO_ASCII).replace(".", "_").replace("-", "")
    return {
        "id": f"{subject}_{cid}_{ascii_id}",
        "type": it["type"],
        "question": it["question"].strip(),
        "statements": it.get("statements") or [],
        "question_footer": "নিচের কোনটি সঠিক?" if it["type"] == "multiple_completion" else None,
        "options": it["options"],
        "answer": it["answer"],
        "explanation": it.get("explanation", "").strip(),
        "exam_tags": f["exam_tags"],
        "source": {
            "pdf": pdf_name,
            "page": f["page"],
            "book_page": book_page_for(subject, f["page"]),
            "fact_no": f["fact_no"],
            "raw_fact": f["raw_text"],
            "section": format_source_section(f),
            "author": f.get("author") or None,
            "correction": f.get("correction") or None,
        },
    }


def cmd_assemble(subject: str, only: str | None) -> None:
    data = load_facts(subject)
    subj = SUBJECT_MAP[subject]
    pdf_name = resolve_pdf_name(subject)
    parts_dir = BASE_DIR / "data" / subject / "_parts"
    by_id = {(f["chapter_id"], f["fact_no"]): f for f in data["facts"]}

    for ch in data["chapters"]:
        cid = ch["chapter_id"]
        if only and cid != only:
            continue
        part_files = sorted(parts_dir.glob(f"{cid}__*.json"))
        if not part_files:
            continue
        items = []
        for pf in part_files:
            items += json.loads(pf.read_text(encoding="utf-8"))
        ch_facts = [f for f in data["facts"] if f["chapter_id"] == cid and eligible(subject, f)]
        questions, problems = [], []
        for it in items:
            f = by_id.get((cid, it.get("fact_id")))
            if f is None:
                problems.append(f"unknown fact_id {it.get('fact_id')!r}")
                continue
            if not eligible(subject, f):
                problems.append(f"skipped fact_id included {it.get('fact_id')!r}")
                continue
            questions.append(build_question_obj(subject, cid, it, f, pdf_name))
        chapter = {
            "chapter_id": cid,
            "subject_id": subject,
            "subject_name": subj["name_bn"],
            "paper": ch.get("paper") or "",
            "chapter_no": chapter_no_for(ch),
            "chapter_title": ch.get("chapter_title") or "",
            "reference_book": infer_reference_book(ch_facts),
            "questions": questions,
        }
        try:
            ChapterFile.model_validate(chapter)
        except Exception as exc:  # report but still write, so the problem can be fixed in place
            problems.append(f"schema: {exc}")
        groups = SET_SPLITS.get((subject, cid))
        if groups:
            buckets: list[list[dict]] = [[] for _ in groups]
            for q in questions:
                buckets[split_group_index(groups, q["source"]["fact_no"])].append(q)
            base_no = chapter_no_for(ch)
            for i, ((_lo, _hi, title), qs) in enumerate(zip(groups, buckets)):
                sub = {**chapter, "chapter_id": f"{cid}_{i + 1}", "chapter_no": base_no + i,
                       "chapter_title": title, "questions": qs}
                ChapterFile.model_validate(sub)
                (BASE_DIR / "data" / subject / f"{cid}_{i + 1}.json").write_text(
                    json.dumps(sub, ensure_ascii=False, indent=2), encoding="utf-8")
            (BASE_DIR / "data" / subject / f"{cid}.json").unlink(missing_ok=True)
            split_desc = " → " + ", ".join(f"{cid}_{i + 1} ({len(qs)})" for i, qs in enumerate(buckets))
        else:
            out = BASE_DIR / "data" / subject / f"{cid}.json"
            out.write_text(json.dumps(chapter, ensure_ascii=False, indent=2), encoding="utf-8")
            split_desc = ""
        print(
            f"[assemble] {cid}: {len(questions)} questions from {len(part_files)} part(s){split_desc}"
            + (f" — {len(problems)} problem(s): {problems[:5]}" if problems else "")
        )


# ---------------------------------------------------------------------------
def check_question(q: dict, f: dict) -> tuple[list[str], list[str]]:
    """Return (flags, info_notes) for one assembled question dict against its source fact."""
    flags: list[str] = []
    notes: list[str] = []
    where = f"{q['source']['fact_no']}"
    opts: dict[str, str] = q["options"]
    ans_key = q["answer"]
    ans_text = opts[ans_key]
    q_text = q["question"]
    expl = q.get("explanation", "")
    stmts = q.get("statements") or []

    all_texts = [q_text, expl, *stmts, *opts.values()]

    # 1. Zero LaTeX `$`
    if any("$" in t for t in all_texts):
        flags.append(f"LATEX {where}: '$' delimiter found")

    # 1b. Never mention textbook writer/author names in question stems or statements
    for t in [q_text, *stmts]:
        m_auth = AUTHOR_IN_STEM_RE.search(t)
        if m_auth:
            flags.append(f"AUTHOR-IN-STEM {where}: writer mention '{m_auth.group(0)}' in '{t[:70]}'")
            break

    # 2. Convertible ASCII sub/superscripts (e.g. H_2, 10^-3)
    for t in all_texts:
        m = ASCII_FORMULA_RE.search(t)
        if m:
            flags.append(f"ASCII-FORMULA {where}: raw ASCII formula '{m.group(0)}' in '{t[:60]}'")
            break

    # 3. Balanced brackets
    for label, t in [("question", q_text), ("explanation", expl)] + [(f"opt.{k}", v) for k, v in opts.items()] + [(f"stmt.{i+1}", s) for i, s in enumerate(stmts)]:
        if not brackets_balanced(t):
            flags.append(f"BRACKETS {where}: unbalanced brackets in {label}: '{t[:60]}'")

    # 4. Placeholder / empty option check
    for k, v in opts.items():
        if v.strip().lower() in PLACEHOLDER_VALUES:
            flags.append(f"PLACEHOLDER {where}: option {k} is placeholder/blank '{v}'")

    # 5. Sign- and case-preserving duplicate option check
    strict_vals = [norm_strict(v) for v in opts.values()]
    if len(set(strict_vals)) != 4:
        flags.append(f"DUP-OPTION {where}: duplicate normalized options {list(opts.values())}")

    # 6. Forbidden generic options
    for k, v in opts.items():
        vn = v.strip().rstrip("।.")
        if vn in FORBIDDEN_OPTIONS:
            flags.append(f"FORBIDDEN-OPT {where}: option {k} is forbidden '{v}'")
        elif vn == "উভয়ই" and "উভয়ই" not in f["raw_text"]:
            flags.append(f"FORBIDDEN-OPT {where}: option {k} is 'উভয়ই' (not in raw_text)")

    # 7. Type-specific checks
    if q["type"] == "single":
        correct_n = norm_match(ans_text)
        # A documented correction (user decision) is an accepted answer source alongside the printed text.
        fact_full = f["raw_text"] + " " + " ".join(f.get("table_row") or []) + " " + (f.get("correction") or "")
        fact_n = norm_match(fact_full)

        if is_math_fact(f):
            # Math problem: check normalized substring OR numeric token match in raw_text
            if correct_n and correct_n not in fact_n:
                ans_nums = extract_numeric_tokens(ans_text)
                fact_nums = set(extract_numeric_tokens(f["raw_text"]))
                if not (ans_nums and all(tok in fact_nums for tok in ans_nums)):
                    flags.append(
                        f"KEY? {where}: math option '{ans_text}' not found in fact: {f['raw_text'][:90]}"
                    )
            if "=" in f["raw_text"] and (len(expl) < 20 or ("=" not in expl and "→" not in expl)):
                flags.append(f"MATH-EXPL? {where}: explanation missing worked calculation: '{expl[:70]}'")
        else:
            if correct_n and correct_n not in fact_n:
                flags.append(
                    f"KEY? {where}: correct option '{ans_text}' not found verbatim in fact: {f['raw_text'][:90]}"
                )

        side_n = norm_match(answer_side(f))
        # Remove the correct answer itself once before checking distractors so substrings like 'sp³' in 'd²sp³',
        # 's⁻¹' in 'molL⁻¹s⁻¹', or 'পোলার' in 'অপোলার' do not trigger false DISTRACTOR? flags.
        side_rem = side_n.replace(correct_n, " ", 1) if correct_n and correct_n in side_n else side_n
        for k, v in opts.items():
            if k == ans_key:
                continue
            vn = norm_match(v)
            if len(vn) >= 3 and vn in side_rem:
                # Avoid false positives where a numeric option is a digit-suffix/prefix of a larger number (e.g. '50ml' in '1250ml')
                if re.search(rf"(?<![0-9.]){re.escape(vn)}(?![0-9.])", side_rem) is None:
                    continue
                if f.get("correction"):
                    notes.append(f"CORRECTED-TRAP {where}: distractor {k} '{v}' is the printed (corrected) answer (expected)")
                elif f.get("section") == "information_twist":
                    notes.append(f"TWIST-CONTRAST {where}: distractor {k} '{v}' is from twist contrast (expected)")
                else:
                    flags.append(
                        f"DISTRACTOR? {where}: option {k} '{v}' appears in fact answer side: {f['raw_text'][:90]}"
                    )

        # Length-skew warning (only for longer answers to avoid noise on short symbols like HF vs H₂SO₄)
        distractor_lens = [len(v.strip()) for k, v in opts.items() if k != ans_key]
        avg_d = sum(distractor_lens) / 3.0 if distractor_lens else 1.0
        if len(ans_text.strip()) >= 18 and len(ans_text.strip()) > 2.4 * avg_d:
            notes.append(
                f"LENGTH-SKEW {where}: correct len={len(ans_text.strip())} vs avg distractor={avg_d:.1f}"
            )
    else:
        if opts != MC_OPTIONS:
            flags.append(f"MC-OPTIONS {where}: non-standard options {opts}")
        if len(stmts) != 3:
            flags.append(f"MC-STATEMENTS {where}: {len(stmts)} statements")

    # 8. Giveaway check
    if q["type"] == "single":
        q_n = norm_match(q_text)
        ans_n = norm_match(ans_text)
        if q_n and len(ans_n) >= 4 and ans_n in q_n:
            flags.append(f"GIVEAWAY? {where}: answer '{ans_text}' appears in question")

    # 9. Non-empty explanation check
    if len(expl.strip()) < 8:
        flags.append(f"EXPLANATION? {where}: explanation too short/empty")

    return flags, notes


def cmd_verify(subject: str, only: str | None) -> None:
    data = load_facts(subject)
    lines = [f"# MCQ verification — {subject}", ""]
    total_q, flags_total, notes_total = 0, 0, 0
    answer_dist, type_dist = Counter(), Counter()
    skipped_summary: list[str] = []

    for ch in data["chapters"]:
        cid = ch["chapter_id"]
        if only and cid != only:
            continue
        paths = [p for p in assembled_paths(subject, cid) if p.exists()]
        if not paths:
            continue
        flags: list[str] = []
        notes: list[str] = []
        raw = {"questions": []}
        for path in paths:
            part = json.loads(path.read_text(encoding="utf-8"))
            try:
                ChapterFile.model_validate(part)
            except Exception as exc:
                flags.append(f"SCHEMA {path.name}: {exc}")
            raw["questions"] += part["questions"]

        facts = {f["fact_no"]: f for f in data["facts"] if f["chapter_id"] == cid}
        want = [k for k, f in facts.items() if eligible(subject, f)]
        skipped = [(k, skip_reason(subject, f)) for k, f in facts.items() if not eligible(subject, f)]
        for k, rsn in skipped:
            skipped_summary.append(f"{cid} {k}: {rsn}")

        got = Counter(q["source"]["fact_no"] for q in raw["questions"])
        missing = [k for k in want if got[k] == 0]
        dup = [k for k, n in got.items() if n > 1]
        if missing:
            flags.append(f"COVERAGE: {len(missing)} fact(s) without a question: {missing[:15]}")
        if dup:
            flags.append(f"COVERAGE: fact(s) with >1 question: {dup[:15]}")

        ch_ans = Counter()
        for q in raw["questions"]:
            total_q += 1
            type_dist[q["type"]] += 1
            answer_dist[q["answer"]] += 1
            ch_ans[q["answer"]] += 1
            f = facts.get(q["source"]["fact_no"])
            if not f:
                flags.append(f"UNKNOWN-FACT: {q['source']['fact_no']}")
                continue
            q_flags, q_notes = check_question(q, f)
            flags.extend(q_flags)
            notes.extend(q_notes)

        n_ch = len(raw["questions"])
        if n_ch >= 20:
            for k in ("a", "b", "c", "d"):
                pct = ch_ans[k] / n_ch * 100
                if pct < 18.0 or pct > 32.0:
                    flags.append(f"ANSWER-SKEW: option {k} is {ch_ans[k]}/{n_ch} ({pct:.1f}%)")

        flags_total += len(flags)
        notes_total += len(notes)
        mc = sum(1 for q in raw["questions"] if q["type"] == "multiple_completion")
        skip_tag = f", {len(skipped)} skipped" if skipped else ""
        lines.append(
            f"## {cid} — {n_ch} questions ({mc} বহুপদী{skip_tag}), {len(flags)} flag(s), {len(notes)} note(s)"
        )
        lines.append(f"- answers: {dict(sorted(ch_ans.items()))}")
        lines += [f"- {x}" for x in flags] or ["- flags: ok"]
        if notes:
            lines += [f"- [info] {x}" for x in notes[:20]]
            if len(notes) > 20:
                lines.append(f"- [info] ... and {len(notes) - 20} more info note(s)")
        lines.append("")

    if skipped_summary:
        lines.append("## Audited Skipped Facts")
        lines += [f"- {s}" for s in skipped_summary]
        lines.append("")

    lines.insert(
        2,
        f"Questions: {total_q} · types {dict(type_dist)} · answers {dict(sorted(answer_dist.items()))} "
        f"· flags {flags_total} · info notes {notes_total}\n",
    )
    report = BASE_DIR / "data" / subject / "_mcq_report.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"[verify] {total_q} questions · {dict(type_dist)} · answers {dict(sorted(answer_dist.items()))} "
        f"· {flags_total} flag(s) · {notes_total} info note(s)"
    )
    print(f"  report: {report.relative_to(BASE_DIR)}")


def cmd_verify_part(subject: str, cid: str, part_file: Path) -> None:
    """Verify a standalone part or pilot-probe JSON file against _facts.json."""
    data = load_facts(subject)
    pdf_name = resolve_pdf_name(subject)
    facts = {f["fact_no"]: f for f in data["facts"] if f["chapter_id"] == cid}
    items = json.loads(part_file.read_text(encoding="utf-8"))
    flags: list[str] = []
    notes: list[str] = []
    ans_dist, type_dist = Counter(), Counter()
    seen: Counter = Counter()

    for it in items:
        fid = it.get("fact_id")
        seen[fid] += 1
        f = facts.get(fid)
        if f is None:
            flags.append(f"UNKNOWN-FACT: {fid}")
            continue
        if not eligible(subject, f):
            flags.append(f"SKIPPED-FACT-INCLUDED: {fid}")
            continue
        q = build_question_obj(subject, cid, it, f, pdf_name)
        try:
            Question.model_validate(q)
        except Exception as exc:
            flags.append(f"SCHEMA {fid}: {exc}")
        ans_dist[q["answer"]] += 1
        type_dist[q["type"]] += 1
        qf, qn = check_question(q, f)
        flags.extend(qf)
        notes.extend(qn)

    dups = [k for k, v in seen.items() if v > 1]
    if dups:
        flags.append(f"DUP-FACT-ID: {dups}")

    print(
        f"[verify-part] {part_file.name}: {len(items)} questions · {dict(type_dist)} "
        f"· answers {dict(sorted(ans_dist.items()))} · {len(flags)} flag(s) · {len(notes)} info note(s)"
    )
    for x in flags:
        print(f"  FLAG: {x}")
    for x in notes[:15]:
        print(f"  INFO: {x}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "assemble", "verify", "verify-part"])
    ap.add_argument("--subject", required=True)
    ap.add_argument("--chapter", default=None)
    ap.add_argument("--part-size", type=int, default=150)
    ap.add_argument("--balanced", action="store_true", help="Balance part sizes evenly to avoid tiny trailing parts.")
    ap.add_argument(
        "--table-aligned",
        action="store_true",
        help="Snap Rapid Review table-only chapter part cuts to table heading boundaries.",
    )
    ap.add_argument("--parts", type=int, default=None, help="Force exact part count (only when --chapter is given).")
    ap.add_argument("--part-file", type=Path, default=None, help="Path to JSON array for verify-part.")
    a = ap.parse_args()
    if a.cmd == "prepare":
        cmd_prepare(a.subject, a.chapter, a.part_size, a.balanced, a.table_aligned, a.parts)
    elif a.cmd == "assemble":
        cmd_assemble(a.subject, a.chapter)
    elif a.cmd == "verify":
        cmd_verify(a.subject, a.chapter)
    else:
        if not a.chapter or not a.part_file:
            ap.error("verify-part requires --chapter and --part-file")
        cmd_verify_part(a.subject, a.chapter, a.part_file)


if __name__ == "__main__":
    main()
