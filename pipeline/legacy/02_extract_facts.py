#!/usr/bin/env python3
"""Stage 02 (Stage A): scanned page images → structured raw facts in raw_facts/<subject>/page_XXX.json.

Two modes
---------
  batch  (default)  Gemini Batch API — about HALF the normal price. Google returns the results
                    within 24 h (usually much sooner). The command waits and collects them.
  direct            One request at a time — full price, instant. Handy for re-trying a page or two.

Safe to re-run at any time (nothing is paid twice):
  - pages already saved in raw_facts/ are skipped;
  - pages inside a batch job that is still running are NOT submitted again;
  - finished jobs are collected automatically the next time you run the command
    (so you can press Ctrl+C while waiting and come back later).

Cost safety
-----------
  - EXTRACT_BUDGET_USD (default 5): a submission is refused if spent + projected > budget.
  - The very first run of a subject is limited to 10 pages (a pilot) so the real cost per page
    is measured before any big spend. Override with --force.
  - Every run prints tokens used, money spent so far, and the projected cost for ALL pages.

Usage examples:
  .venv/bin/python pipeline/02_extract_facts.py --subject biology --from-page 1 --to-page 5
  .venv/bin/python pipeline/02_extract_facts.py --subject biology            # rest of the PDF
  .venv/bin/python pipeline/02_extract_facts.py --subject biology --no-wait  # submit, collect later
  .venv/bin/python pipeline/02_extract_facts.py --subject biology --collect-only
  .venv/bin/python pipeline/02_extract_facts.py --report                     # cost report only
  .venv/bin/python pipeline/02_extract_facts.py --subject biology --dry-run --from-page 1 --to-page 5
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from pipeline.common import (  # noqa: E402
    SUBJECT_PATTERNS,
    batch_discount,
    estimate_cost_usd,
    find_pdf_for_subject,
    normalize_thinking_level,
    pdf_page_count,
)
from pipeline.facts_builder import build_subject, fact_number, parse_exam_tags, row_to_text  # noqa: E402

RENDER_DIR = BASE_DIR / "rendered_pages"
RAW_FACTS_DIR = BASE_DIR / "raw_facts"
SOURCES_DIR = BASE_DIR / "sources"
PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "extract_facts.txt"

load_dotenv(BASE_DIR / ".env")

PILOT_PAGE_LIMIT = 10
DONE_STATES = {"JOB_STATE_SUCCEEDED", "JOB_STATE_PARTIALLY_SUCCEEDED"}
DEAD_STATES = {"JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED"}


# ---------------------------------------------------------------------------
# What the AI must return for one page: a list of BLOCKS in reading order.
# Exam tags are NOT requested separately — they stay inside raw_text and Python extracts
# them for free (saves output tokens). Chapters, section types for continued sections and
# Twist/table numbering are resolved later across pages by pipeline/facts_builder.py.
# ---------------------------------------------------------------------------

BlockKind = Literal[
    "chapter_banner",
    "rapid_review_banner",
    "reference_book",
    "extra_writers_info",
    "update_info",
    "information_twist",
    "table",
    "continued",
    "other_section",
]


class ExtractedFact(BaseModel):
    fact_no: Optional[str] = Field(
        default=None, description="Printed item number exactly as printed, e.g. '০১'; null for bullet (➤) items"
    )
    raw_text: str = Field(description="Exact printed text, including '→' and any [MAT/DAT/BCS] tags")


class Block(BaseModel):
    kind: BlockKind
    heading: Optional[str] = Field(
        default=None, description="Printed section heading or table title on this page, else null"
    )
    author: Optional[str] = Field(
        default=None, description="Writer/book sub-header of this block, e.g. 'হাসান স্যার', 'আলীম স্যার'"
    )
    chapter_no: Optional[int] = Field(default=None, description="chapter_banner only: chapter number")
    chapter_title: Optional[str] = Field(default=None, description="chapter_banner only: chapter title")
    facts: list[ExtractedFact] = Field(default_factory=list, description="Numbered facts or bullet items")
    columns: list[str] = Field(default_factory=list, description="table only: column headers")
    rows: list[list[str]] = Field(default_factory=list, description="table only: one list of cells per row")


class PageExtraction(BaseModel):
    page_type: Literal["divider", "content", "rapid_review", "other"]
    paper: Optional[str] = Field(
        default=None,
        description="Paper/section header if visible, e.g. 'উদ্ভিদবিজ্ঞান' or 'পদার্থবিজ্ঞান ১ম পত্র'",
    )
    blocks: list[Block] = Field(default_factory=list, description="All blocks on the page, in reading order")


def inline_schema(model_cls: type[BaseModel]) -> dict:
    """Pydantic JSON schema with $defs/$ref resolved inline (most portable for structured output)."""
    schema = model_cls.model_json_schema()
    defs = schema.pop("$defs", {})

    def resolve(node):
        if isinstance(node, dict):
            if "$ref" in node:
                return resolve(defs[node["$ref"].split("/")[-1]])
            return {k: resolve(v) for k, v in node.items()}
        if isinstance(node, list):
            return [resolve(v) for v in node]
        return node

    return resolve(schema)


PAGE_SCHEMA = inline_schema(PageExtraction)


# ---------------------------------------------------------------------------
# Page-level QA
# ---------------------------------------------------------------------------


def check_page(result: PageExtraction) -> list[str]:
    """Numbering jumps inside each block (the cross-page/chapter check is done by facts_builder)."""
    warnings: list[str] = []
    for b in result.blocks:
        nums = [n for n in (fact_number(f.fact_no) for f in b.facts) if n is not None]
        for prev, curr in zip(nums, nums[1:]):
            if curr != prev + 1 and curr != 1:
                warnings.append(f"{b.kind}: numbering jump {prev} -> {curr}")
        if b.kind == "table":
            widths = {len(r) for r in b.rows}
            if b.columns and any(w != len(b.columns) for w in widths):
                warnings.append(f"table '{b.heading}': some rows do not match {len(b.columns)} columns")
    return warnings


def compat_facts(result: PageExtraction) -> list[dict]:
    """Flat fact list kept in each page file for older readers (Stage B). Use _facts.json instead."""
    out: list[dict] = []
    t = 0
    for b in result.blocks:
        if b.kind == "table":
            t += 1
            for i, row in enumerate(b.rows, start=1):
                text = row_to_text(b.columns, row)
                out.append({"fact_no": f"R{t}.{i:02d}", "raw_text": text, "exam_tags": parse_exam_tags(text)})
        else:
            for i, f in enumerate(b.facts, start=1):
                fid = f.fact_no or f"T{i}"
                out.append({"fact_no": fid, "raw_text": f.raw_text, "exam_tags": parse_exam_tags(f.raw_text)})
    return out


# ---------------------------------------------------------------------------
# Files on disk
# ---------------------------------------------------------------------------


def subject_dir(subject: str) -> Path:
    d = RAW_FACTS_DIR / subject
    d.mkdir(parents=True, exist_ok=True)
    return d


def jobs_dir(subject: str) -> Path:
    d = subject_dir(subject) / "_batch_jobs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def ledger_path(subject: str) -> Path:
    return RAW_FACTS_DIR / subject / "_usage.json"


def page_out_path(subject: str, page_num: int) -> Path:
    return RAW_FACTS_DIR / subject / f"page_{page_num:03d}.json"


def list_page_images(subject: str, from_page: int, to_page: int) -> list[tuple[int, Path]]:
    pages_dir = RENDER_DIR / subject
    if not pages_dir.exists():
        sys.exit(f"No rendered pages found at {pages_dir}. Run pipeline/01_render_pages.py first.")
    found: dict[int, Path] = {}
    for img in sorted(list(pages_dir.glob("page_*.jpg")) + list(pages_dir.glob("page_*.png"))):
        num = int(img.stem.split("_")[-1])
        if from_page <= num <= to_page:
            found.setdefault(num, img)  # prefer .jpg (sorted first)
    return sorted(found.items())


def image_mime(path: Path) -> str:
    return "image/png" if path.suffix.lower() == ".png" else "image/jpeg"


def save_page(subject: str, pdf_name: str, page_num: int, result: PageExtraction, model: str) -> int:
    blocks = []
    for b in result.blocks:
        d = b.model_dump()
        for f in d["facts"]:
            f["exam_tags"] = parse_exam_tags(f["raw_text"])
        blocks.append(d)
    banner = next((b for b in result.blocks if b.kind == "chapter_banner"), None)
    ref = next((b for b in result.blocks if b.kind == "reference_book" and b.author), None)
    facts = compat_facts(result)
    payload = {
        "subject": subject,
        "pdf": pdf_name,
        "page": page_num,
        "page_type": result.page_type,
        "paper": result.paper,
        "blocks": blocks,
        # --- compatibility fields (first banner on the page; flat list) ---
        "chapter_no": banner.chapter_no if banner else None,
        "chapter_title": banner.chapter_title if banner else None,
        "reference_book": ref.author if ref else None,
        "facts": facts,
        "qa_warnings": check_page(result),
        "extracted_with": model,
    }
    subject_dir(subject)
    page_out_path(subject, page_num).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    kinds = ", ".join(
        f"{b.kind}({len(b.rows) if b.kind == 'table' else len(b.facts)})"
        for b in result.blocks
        if b.kind not in ("chapter_banner", "rapid_review_banner")
    )
    ch = f" ch={banner.chapter_no}" if banner else ""
    warn = f" | WARN: {'; '.join(payload['qa_warnings'])}" if payload["qa_warnings"] else ""
    print(f"  [ok] page {page_num:03d}: {result.page_type}{ch} items={len(facts)} [{kinds}]{warn}")
    return len(facts)


def load_ledger(subject: str) -> list[dict]:
    p = ledger_path(subject)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def append_ledger(subject: str, entry: dict) -> None:
    subject_dir(subject)
    entries = load_ledger(subject)
    entries.append(entry)
    ledger_path(subject).write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def load_jobs(subject: str) -> list[tuple[Path, dict]]:
    if not (RAW_FACTS_DIR / subject / "_batch_jobs").exists():
        return []
    return [(p, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(jobs_dir(subject).glob("*.json"))]


def pages_in_open_jobs(subject: str) -> set[int]:
    pages: set[int] = set()
    if not (RAW_FACTS_DIR / subject / "_batch_jobs").exists():
        return pages
    for _, job in load_jobs(subject):
        if job.get("status") == "submitted":
            pages.update(job["pages"])
    return pages


# ---------------------------------------------------------------------------
# Request building & response parsing (same JSON body for batch and direct)
# ---------------------------------------------------------------------------


# A normal page answer is ~2,500-3,500 tokens. The cap stops a looping answer early (seen in the
# pilot: a looping page ran to ~65,000 tokens and cost ~$0.06 by itself).
MAX_OUTPUT_TOKENS = int(os.getenv("EXTRACT_MAX_OUTPUT_TOKENS", "16384") or 16384)


def generation_config(thinking_level: str | None) -> dict:
    """Spelled exactly like the official API JSON (camelCase, upper-case enum values).

    The batch request file is read by Google without the SDK in between; in the pilot the
    snake_case spelling was silently ignored there (no schema enforcement → broken/looping pages).
    """
    cfg: dict = {
        "responseMimeType": "application/json",
        "responseJsonSchema": PAGE_SCHEMA,
        # Dense small Bengali print: ask for the highest image detail.
        "mediaResolution": "MEDIA_RESOLUTION_HIGH",
        "maxOutputTokens": MAX_OUTPUT_TOKENS,
    }
    if thinking_level:
        cfg["thinkingConfig"] = {"thinkingLevel": thinking_level.upper()}
    return cfg


def build_request(prompt: str, image_path: Path, thinking_level: str | None) -> dict:
    return {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": image_mime(image_path),
                            "data": base64.b64encode(image_path.read_bytes()).decode("ascii"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": generation_config(thinking_level),
    }


def _get(d: dict, *names, default=None):
    """Read a field that may be spelled camelCase or snake_case."""
    for n in names:
        if isinstance(d, dict) and n in d and d[n] is not None:
            return d[n]
    return default


def usage_from_response(resp: dict) -> tuple[int, int, int]:
    u = _get(resp, "usageMetadata", "usage_metadata", default={}) or {}
    return (
        int(_get(u, "promptTokenCount", "prompt_token_count", default=0)),
        int(_get(u, "candidatesTokenCount", "candidates_token_count", default=0)),
        int(_get(u, "thoughtsTokenCount", "thoughts_token_count", default=0)),
    )


def text_from_response(resp: dict) -> tuple[str | None, str | None]:
    """Return (answer_text, error). Thought parts are skipped."""
    candidates = _get(resp, "candidates", default=[]) or []
    if not candidates:
        feedback = _get(resp, "promptFeedback", "prompt_feedback")
        return None, f"no candidates (feedback={feedback})"
    cand = candidates[0]
    finish = _get(cand, "finishReason", "finish_reason", default="")
    parts = _get(_get(cand, "content", default={}) or {}, "parts", default=[]) or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if finish and str(finish) not in ("STOP", "FinishReason.STOP"):
        return None, f"finish_reason={finish} (answer cut off or blocked)"
    return (text or None), (None if text else "empty answer")


LEADING_NUMBER_RE = re.compile(r"^\s*[০-৯0-9]{1,4}\s*[।.)]\s*")
CONTENT_KINDS = {"reference_book", "extra_writers_info", "update_info", "information_twist", "continued", "other_section"}


class PageRejected(ValueError):
    """The model's answer for a page looks broken; the page is not saved and is sent again."""


def clean_page(result: PageExtraction) -> PageExtraction:
    """Remove a printed number the model copied into the text, e.g. '৫৭। গাজরের…' → 'গাজরের…'."""
    for b in result.blocks:
        for f in b.facts:
            if f.fact_no:
                f.raw_text = LEADING_NUMBER_RE.sub("", f.raw_text, count=1).strip()
            else:
                f.raw_text = f.raw_text.strip().lstrip("➤>").strip()
    return result


def validate_page(result: PageExtraction) -> None:
    """Reject answers that are clearly broken (seen in the pilot: empty blocks, runaway repeated text)."""
    for name, value in (("paper", result.paper),) + tuple(
        (f"{b.kind}.{fld}", getattr(b, fld)) for b in result.blocks for fld in ("heading", "author", "chapter_title")
    ):
        if value and len(value) > 80:
            raise PageRejected(f"{name} is {len(value)} characters long (runaway text)")
    items = 0
    for b in result.blocks:
        n = len(b.rows) if b.kind == "table" else len(b.facts)
        if b.kind in CONTENT_KINDS | {"table"} and n == 0:
            raise PageRejected(f"empty '{b.kind}' block")
        if b.kind == "table" and any(not any(c.strip() for c in r) for r in b.rows):
            raise PageRejected("table with empty rows")
        items += n
    if result.page_type in ("content", "rapid_review") and items == 0:
        raise PageRejected(f"{result.page_type} page with no facts")


def parse_page_text(text: str) -> PageExtraction:
    result = clean_page(PageExtraction.model_validate_json(text))
    validate_page(result)
    return result


# ---------------------------------------------------------------------------
# Cost report
# ---------------------------------------------------------------------------


def all_subject_page_totals() -> dict[str, int]:
    totals: dict[str, int] = {}
    for subj in SUBJECT_PATTERNS:
        pdf = find_pdf_for_subject(SOURCES_DIR, subj)
        if pdf:
            totals[subj] = pdf_page_count(pdf) or 0
    return totals


def print_cost_report(budget: float) -> None:
    totals = all_subject_page_totals()
    spent = 0.0
    priced_pages = 0
    print("\n================ Stage A cost report ================")
    print(f"{'subject':<18}{'pages in PDF':>13}{'extracted':>11}{'spent (USD)':>13}")
    for subj, total in totals.items():
        entries = load_ledger(subj)
        s_cost = sum(e["cost_usd"] for e in entries)
        s_pages = sum(e["pages_ok"] for e in entries)
        done = len(list((RAW_FACTS_DIR / subj).glob("page_*.json"))) if (RAW_FACTS_DIR / subj).exists() else 0
        spent += s_cost
        priced_pages += s_pages
        print(f"{subj:<18}{total:>13}{done:>11}{s_cost:>13.4f}")
    grand_total = sum(totals.values())
    print(f"{'TOTAL':<18}{grand_total:>13}{'':>11}{spent:>13.4f}")
    if priced_pages:
        per_page = spent / priced_pages
        print(f"\nAverage cost per page so far : ${per_page:.4f}  (from {priced_pages} paid page(s))")
        print(f"Projected for ALL {grand_total} pages : ${per_page * grand_total:.2f}   (budget ${budget:.2f})")
    else:
        print("\nNo paid pages yet — run a small pilot first to measure the real cost per page.")
    print("Prices are estimates (pipeline/common.py or PRICE_*_PER_M in .env) — check Google's pricing page.")
    print("=====================================================")


def check_budget(subject: str, n_pages: int, budget: float, batch: bool, force: bool) -> None:
    """Refuse a submission that could break the budget. Exits the program on refusal."""
    if force or n_pages == 0:
        return
    all_entries = [e for s in SUBJECT_PATTERNS for e in load_ledger(s)]
    spent = sum(e["cost_usd"] for e in all_entries)
    paid_pages = sum(e["pages_ok"] for e in all_entries)
    if paid_pages == 0:
        if n_pages > PILOT_PAGE_LIMIT:
            sys.exit(
                f"[budget] No cost data yet. Run a pilot of at most {PILOT_PAGE_LIMIT} pages first "
                f"(e.g. --from-page 1 --to-page 5) so the real cost per page is measured. "
                f"Use --force to skip this check."
            )
        return
    # Average cost per page at batch price (direct-mode runs are scaled down to batch price).
    factor = batch_discount()
    batch_equiv = sum(e["cost_usd"] * (1 if e.get("mode") == "batch" else factor) for e in all_entries)
    per_page = batch_equiv / paid_pages if batch else batch_equiv / paid_pages / factor
    projected = spent + per_page * n_pages
    print(f"[budget] spent ${spent:.4f} + this run ~${per_page * n_pages:.4f} = ~${projected:.4f} (budget ${budget:.2f})")
    if projected > budget:
        sys.exit("[budget] This run would exceed EXTRACT_BUDGET_USD. Raise the budget in .env or use --force.")


# ---------------------------------------------------------------------------
# Batch mode
# ---------------------------------------------------------------------------


def collect_jobs(client, subject: str, pdf_name: str) -> tuple[int, int]:
    """Check every submitted job; save results of finished ones. Returns (still_running, collected)."""
    running = collected = 0
    for job_file, job in load_jobs(subject):
        if job.get("status") != "submitted":
            continue
        remote = client.batches.get(name=job["job_name"])
        state = remote.state.name if hasattr(remote.state, "name") else str(remote.state)

        if state in DEAD_STATES:
            job["status"] = f"dead:{state}"
            job_file.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[batch] {job['job_name']} ended with {state}; its pages will be submitted again next run.")
            continue
        if state not in DONE_STATES:
            running += 1
            print(f"[batch] {job['job_name']} ({len(job['pages'])} pages): {state} — still waiting")
            continue

        print(f"[batch] {job['job_name']} finished ({state}); collecting results...")
        dest_file = getattr(remote.dest, "file_name", None) if remote.dest else None
        if not dest_file:
            print(f"[batch] {job['job_name']}: finished but no result file yet — will check again.")
            running += 1
            continue
        raw = client.files.download(file=dest_file)
        lines = (raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else str(raw)).splitlines()

        tot_in = tot_out = tot_th = 0
        ok_pages: list[int] = []
        failed: dict[int, str] = {}
        for line in lines:
            if not line.strip():
                continue
            row = json.loads(line)
            key = row.get("key", "")
            page_num = int(key.split("_")[-1]) if key.startswith("page_") else None
            if page_num is None:
                continue
            if row.get("error"):
                failed[page_num] = str(row["error"])[:200]
                continue
            resp = row.get("response", {}) or {}
            inp, out, th = usage_from_response(resp)
            tot_in, tot_out, tot_th = tot_in + inp, tot_out + out, tot_th + th
            text, err = text_from_response(resp)
            if err:
                failed[page_num] = err
                continue
            try:
                save_page(subject, pdf_name, page_num, parse_page_text(text), job["model"])
                ok_pages.append(page_num)
            except PageRejected as exc:
                failed[page_num] = f"rejected: {exc}"
            except (ValidationError, ValueError) as exc:
                failed[page_num] = f"invalid JSON: {str(exc)[:150]}"

        missing = set(job["pages"]) - set(ok_pages) - set(failed)
        for p in missing:
            failed[p] = "no result returned"

        cost = estimate_cost_usd(job["model"], tot_in, tot_out, tot_th, batch=True)
        append_ledger(
            subject,
            {
                "when": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "mode": "batch",
                "job_name": job["job_name"],
                "model": job["model"],
                "pages_ok": len(ok_pages),
                "pages_failed": len(failed),
                "input_tokens": tot_in,
                "output_tokens": tot_out,
                "thought_tokens": tot_th,
                "cost_usd": round(cost, 6),
            },
        )
        job.update({"status": "collected", "pages_ok": sorted(ok_pages), "pages_failed": failed})
        job_file.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        collected += 1

        print(
            f"[batch] saved {len(ok_pages)} page(s), failed {len(failed)} | tokens in={tot_in:,} "
            f"out={tot_out:,} thought={tot_th:,} | est. cost ${cost:.4f} (batch price)"
        )
        for p, why in sorted(failed.items()):
            print(f"    [failed] page {p:03d}: {why}  → will be retried on the next run")
    return running, collected


def submit_batch(client, subject: str, model: str, thinking: str | None, prompt: str, pages) -> None:
    keys = [f"page_{n:03d}" for n, _ in pages]
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as tmp:
        for (num, img), key in zip(pages, keys):
            tmp.write(json.dumps({"key": key, "request": build_request(prompt, img, thinking)}) + "\n")
        jsonl_path = Path(tmp.name)

    size_mb = jsonl_path.stat().st_size / 1e6
    print(f"[batch] uploading request file ({len(pages)} pages, {size_mb:.1f} MB)...")
    try:
        uploaded = client.files.upload(
            file=str(jsonl_path),
            config={"display_name": f"{subject}-extract-{int(time.time())}", "mime_type": "jsonl"},
        )
        job = client.batches.create(
            model=model, src=uploaded.name, config={"display_name": f"{subject}-stageA-{int(time.time())}"}
        )
    finally:
        jsonl_path.unlink(missing_ok=True)

    state = {
        "job_name": job.name,
        "subject": subject,
        "model": model,
        "thinking": thinking,
        "pages": [n for n, _ in pages],
        "input_file": uploaded.name,
        "submitted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "submitted",
    }
    safe = job.name.replace("/", "_")
    (jobs_dir(subject) / f"{safe}.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"[batch] submitted {job.name} for pages {state['pages'][0]}..{state['pages'][-1]}")


# ---------------------------------------------------------------------------
# Direct mode (full price, instant)
# ---------------------------------------------------------------------------


def run_direct(client, subject: str, pdf_name: str, model: str, thinking: str | None, prompt: str, pages) -> None:
    from google.genai import types

    tot_in = tot_out = tot_th = 0
    ok = 0
    for num, img in pages:
        cfg = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=PAGE_SCHEMA,
            media_resolution=types.MediaResolution.MEDIA_RESOLUTION_HIGH,
            thinking_config=types.ThinkingConfig(thinking_level=thinking) if thinking else None,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        contents = [prompt, types.Part.from_bytes(data=img.read_bytes(), mime_type=image_mime(img))]
        for attempt in range(1, 4):
            try:
                resp = client.models.generate_content(model=model, contents=contents, config=cfg)
                u = resp.usage_metadata
                if u:
                    tot_in += u.prompt_token_count or 0
                    tot_out += u.candidates_token_count or 0
                    tot_th += u.thoughts_token_count or 0
                save_page(subject, pdf_name, num, parse_page_text(resp.text or ""), model)
                ok += 1
                break
            except Exception as exc:  # noqa: BLE001
                if attempt == 3:
                    print(f"    [failed] page {num:03d}: {str(exc)[:200]}")
                else:
                    time.sleep(5 * attempt)
    cost = estimate_cost_usd(model, tot_in, tot_out, tot_th, batch=False)
    append_ledger(
        subject,
        {
            "when": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": "direct",
            "model": model,
            "pages_ok": ok,
            "pages_failed": len(pages) - ok,
            "input_tokens": tot_in,
            "output_tokens": tot_out,
            "thought_tokens": tot_th,
            "cost_usd": round(cost, 6),
        },
    )
    print(f"[direct] saved {ok}/{len(pages)} | tokens in={tot_in:,} out={tot_out:,} thought={tot_th:,} | est. ${cost:.4f}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage A: extract raw facts from rendered PDF pages.")
    parser.add_argument("--subject", choices=list(SUBJECT_PATTERNS.keys()), help="Subject ID")
    parser.add_argument("--from-page", type=int, default=1)
    parser.add_argument("--to-page", type=int, default=9999)
    parser.add_argument("--mode", choices=["batch", "direct"], default=os.getenv("EXTRACT_MODE", "batch"))
    parser.add_argument("--model", default=os.getenv("GEMINI_EXTRACT_MODEL", "gemini-3.8-flash"))
    parser.add_argument("--thinking", default=os.getenv("GEMINI_EXTRACT_THINKING", "low"))
    parser.add_argument("--budget", type=float, default=float(os.getenv("EXTRACT_BUDGET_USD", "5") or 5))
    parser.add_argument("--overwrite", action="store_true", help="Re-extract pages that are already saved")
    parser.add_argument("--no-wait", action="store_true", help="Batch: submit and exit; collect on a later run")
    parser.add_argument("--collect-only", action="store_true", help="Batch: only collect finished jobs")
    parser.add_argument("--poll-seconds", type=int, default=60, help="Batch: how often to check (default 60)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be sent; no API call, no cost")
    parser.add_argument("--force", action="store_true", help="Skip the pilot-size and budget checks")
    parser.add_argument("--max-retry-rounds", type=int, default=2,
                        help="Batch: automatically re-send failed pages up to N times (default 2)")
    parser.add_argument("--report", action="store_true", help="Print the cost report and exit")
    parser.add_argument("--build", action="store_true",
                        help="Only rebuild raw_facts/<subject>/_facts.json from saved pages (free, no API call)")
    args = parser.parse_args()

    if args.report:
        print_cost_report(args.budget)
        return
    if not args.subject:
        parser.error("--subject is required (or use --report)")
    if args.build:
        if build_subject(RAW_FACTS_DIR, args.subject) is None:
            print(f"No extracted pages for {args.subject} yet.")
        return

    pdf = find_pdf_for_subject(SOURCES_DIR, args.subject)
    pdf_name = pdf.name if pdf else f"{args.subject}.pdf"
    thinking = normalize_thinking_level(args.model, args.thinking)
    prompt = PROMPT_PATH.read_text(encoding="utf-8")

    # Pages still to do: not saved yet and not inside a running batch job.
    open_pages = pages_in_open_jobs(args.subject)
    todo = [
        (n, img)
        for n, img in list_page_images(args.subject, args.from_page, args.to_page)
        if (args.overwrite or not page_out_path(args.subject, n).exists()) and n not in open_pages
    ]

    print(
        f"[extract] subject={args.subject} mode={args.mode} model={args.model} "
        f"thinking={thinking or 'default'} pages_to_send={len(todo)}"
        + (f" (+{len(open_pages)} already in a running job)" if open_pages else "")
    )

    if args.dry_run:
        if todo:
            sample = build_request(prompt, todo[0][1], thinking)
            sample["contents"][0]["parts"][1]["inlineData"]["data"] = "<base64 image omitted>"
            print(json.dumps({"key": f"page_{todo[0][0]:03d}", "request": sample}, ensure_ascii=False, indent=2)[:3000])
            mb = sum(img.stat().st_size for _, img in todo) * 4 / 3 / 1e6
            print(f"\n[dry-run] would send {len(todo)} page(s), ~{mb:.1f} MB upload. Nothing was sent.")
        else:
            print("[dry-run] nothing to send.")
        return

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        sys.exit("Error: GEMINI_API_KEY is not set in .env")

    from google import genai

    client = genai.Client(api_key=api_key)

    try:
        if args.mode == "direct":
            check_budget(args.subject, len(todo), args.budget, batch=False, force=args.force)
            if todo:
                run_direct(client, args.subject, pdf_name, args.model, thinking, prompt, todo)
            return

        # --- batch mode ---
        running, _ = collect_jobs(client, args.subject, pdf_name)
        if not args.collect_only and todo:
            # Pages may have been saved by the collection above.
            todo = [(n, img) for n, img in todo if args.overwrite or not page_out_path(args.subject, n).exists()]
            if todo:
                check_budget(args.subject, len(todo), args.budget, batch=True, force=args.force)
                submit_batch(client, args.subject, args.model, thinking, prompt, todo)
                running += 1

        if running and not args.no_wait:
            print(
                f"[batch] waiting for results (checking every {args.poll_seconds}s). "
                "You can press Ctrl+C and simply re-run the same command later."
            )
            retry_round = 0
            while running:
                time.sleep(args.poll_seconds)
                running, _ = collect_jobs(client, args.subject, pdf_name)
                if running or args.collect_only:
                    continue
                # Pages that came back broken are not saved: send them again automatically.
                retry = [
                    (n, img)
                    for n, img in list_page_images(args.subject, args.from_page, args.to_page)
                    if not page_out_path(args.subject, n).exists() and n not in pages_in_open_jobs(args.subject)
                ]
                if retry and retry_round < args.max_retry_rounds:
                    retry_round += 1
                    print(f"[batch] retry round {retry_round}: re-sending {len(retry)} page(s) that failed")
                    submit_batch(client, args.subject, args.model, thinking, prompt, retry)
                    running = 1
                elif retry:
                    print(f"[batch] {len(retry)} page(s) still failed after {retry_round} retry round(s): "
                          f"{[n for n, _ in retry]}. Re-run later, or try them with --mode direct.")
        elif running:
            print("[batch] submitted. Re-run the same command later to collect the results.")
    except KeyboardInterrupt:
        print("\n[stopped] Nothing is lost — re-run the same command to collect finished results.")
    finally:
        # Re-assemble the ordered fact list (chapters, sections, Twist/table ids, number checks).
        subj_dir = RAW_FACTS_DIR / args.subject
        if subj_dir.exists() and any(subj_dir.glob("page_*.json")):
            build_subject(RAW_FACTS_DIR, args.subject)
        print_cost_report(args.budget)


if __name__ == "__main__":
    main()
