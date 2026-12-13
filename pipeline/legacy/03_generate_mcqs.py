#!/usr/bin/env python3
"""Stage 03 (Stage B): Convert extracted chapter raw facts into exam-standard MCQs via Gemini Interactions API.

Cost & Free-Tier optimizations built in:
- Defaults to `GEMINI_MCQ_MODEL` (`gemini-3.8-flash`) + `low` thinking (~40-50% fewer output+thinking tokens).
- Lean LLM output schema: omits redundant fields (`source`, `exam_tags`, `question_footer`, and standard বহুপদী
  combo options) — Python attaches all of them locally from Stage A data!
- Compact chapter distractor vocabulary (extracts only answer-side terms, cutting Stage B input tokens >50%).
- Batch-level checkpointing: saves progress after EVERY batch so even a mid-chapter Free Tier quota pause
  loses ZERO API calls and resumes right where it stopped.
- Built-in rate pacing (`API_DELAY_SECONDS`) and live token/cost summary.

Usage examples:
  .venv/bin/python pipeline/03_generate_mcqs.py --subject biology --chapter-no 1
  .venv/bin/python pipeline/03_generate_mcqs.py --subject physics --delay 0
  .venv/bin/python pipeline/03_generate_mcqs.py --subject biology --max-requests 100
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.schemas import ChapterFile, OptionsMap, Question, QuestionSource  # noqa: E402
from pipeline.common import (  # noqa: E402
    DailyQuotaExhausted,
    RatePacer,
    UsageTracker,
    is_daily_quota_error,
    is_rate_limit_error,
    normalize_thinking_level,
)

RAW_FACTS_DIR = BASE_DIR / "raw_facts"
DATA_DIR = BASE_DIR / "data"
PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "generate_mcqs.txt"

load_dotenv(BASE_DIR / ".env")

SUBJECT_NAMES_BN = {
    "biology": "জীববিজ্ঞান",
    "chemistry": "রসায়ন",
    "physics": "পদার্থবিজ্ঞান",
    "english": "ইংরেজি",
    "gk": "সাধারণ জ্ঞান",
    "manobik_gunaboli": "মানবিক গুণাবলি",
}

STANDARD_BOHUPODI_OPTIONS = OptionsMap(
    a="i ও ii",
    b="i ও iii",
    c="ii ও iii",
    d="i, ii ও iii",
)


class LeanGeneratedMCQ(BaseModel):
    """Minimal output schema to cut output token spend ~35-45% (Python fills metadata locally)."""

    fact_idx: int = Field(description="Exact integer idx from the input batch")
    type: Literal["single", "multiple_completion"]
    question: str
    statements: list[str] = Field(
        default_factory=list,
        description="Empty for 'single'; exactly 3 statements ['i. ...', 'ii. ...', 'iii. ...'] for 'multiple_completion'",
    )
    options: Optional[OptionsMap] = Field(
        default=None,
        description="Required for 'single'; leave null for 'multiple_completion' to use standard board options",
    )
    answer: Literal["a", "b", "c", "d"]
    explanation: str = Field(description="Crisp 1-sentence Bengali explanation grounded in the fact")


class BatchMCQResponse(BaseModel):
    questions: list[LeanGeneratedMCQ]


def slugify_paper(paper: str) -> str:
    lower = paper.lower()
    if "উদ্ভিদ" in paper or "botany" in lower:
        return "botany"
    if "প্রাণি" in paper or "zoology" in lower:
        return "zoology"
    if "১ম" in paper or "1st" in lower:
        return "paper1"
    if "২য়" in paper or "২য়" in paper or "2nd" in lower:
        return "paper2"
    cleaned = re.sub(r"[^a-z0-9]+", "_", lower).strip("_")
    return cleaned or "main"


def group_pages_into_chapters(subject: str) -> list[dict]:
    subj_raw = RAW_FACTS_DIR / subject
    if not subj_raw.exists():
        sys.exit(f"No raw facts found at {subj_raw}. Run pipeline/02_extract_facts.py first.")

    chapters: list[dict] = []
    current_paper = ""
    current_chapter: dict | None = None

    for page_file in sorted(subj_raw.glob("page_*.json")):
        page_data = json.loads(page_file.read_text(encoding="utf-8"))
        if page_data.get("paper"):
            current_paper = page_data["paper"].strip()

        if page_data.get("page_type") != "content":
            continue

        ch_no = page_data.get("chapter_no")
        ch_title = page_data.get("chapter_title")

        if ch_no is not None and ch_title:
            paper_slug = slugify_paper(current_paper)
            chapter_id = f"{paper_slug}_ch{int(ch_no):02d}"
            current_chapter = {
                "chapter_id": chapter_id,
                "subject_id": subject,
                "subject_name": SUBJECT_NAMES_BN.get(subject, subject),
                "paper": current_paper,
                "chapter_no": int(ch_no),
                "chapter_title": ch_title.strip(),
                "reference_book": (page_data.get("reference_book") or "").strip(),
                "pdf": page_data.get("pdf", f"{subject}.pdf"),
                "facts": [],
            }
            chapters.append(current_chapter)

        if current_chapter is None:
            continue

        if page_data.get("reference_book") and not current_chapter["reference_book"]:
            current_chapter["reference_book"] = page_data["reference_book"].strip()

        for fact in page_data.get("facts", []):
            current_chapter["facts"].append(
                {
                    "page": page_data["page"],
                    "fact_no": fact["fact_no"],
                    "raw_text": fact["raw_text"],
                    "exam_tags": fact.get("exam_tags", []),
                }
            )

    return chapters


def build_compact_vocab_hint(facts: list[dict], max_chars: int = 1600) -> str:
    """Extract unique right-hand answer terms (after '→') so distractors stay in-chapter with minimal tokens."""
    terms: list[str] = []
    seen: set[str] = set()
    for f in facts:
        raw = f["raw_text"]
        # Strip bracketed exam tags
        cleaned = re.sub(r"\[[^\]]*\]", "", raw).strip()
        if "→" in cleaned:
            rhs = cleaned.split("→")[-1].strip().rstrip("।.")
            if rhs and rhs not in seen and len(rhs) <= 60:
                seen.add(rhs)
                terms.append(rhs)
    joined = " | ".join(terms)
    return joined[:max_chars]


def generate_batch(
    client: genai.Client,
    model: str,
    thinking_level: str | None,
    system_prompt: str,
    chapter: dict,
    batch_facts: list[dict],
    chapter_vocab_hint: str,
    pacer: RatePacer,
    tracker: UsageTracker,
    max_retries: int = 4,
) -> BatchMCQResponse:
    compact_batch = [
        {"idx": i, "fact": re.sub(r"\s*\[[^\]]*\]", "", f["raw_text"]).strip()}
        for i, f in enumerate(batch_facts)
    ]

    user_payload = (
        f"Subject: {chapter['subject_name']} ({chapter['paper']})\n"
        f"Chapter {chapter['chapter_no']}: {chapter['chapter_title']}\n"
        f"Chapter terms (for realistic distractors only): {chapter_vocab_hint}\n\n"
        f"TARGET FACTS ({len(compact_batch)} items; return 1 MCQ per idx):\n"
        f"{json.dumps(compact_batch, ensure_ascii=False)}"
    )

    gen_config = {"thinking_level": thinking_level} if thinking_level else None

    for attempt in range(1, max_retries + 1):
        pacer.wait_if_needed()
        try:
            kwargs = {
                "model": model,
                "system_instruction": system_prompt,
                "input": user_payload,
                "response_format": {
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": BatchMCQResponse.model_json_schema(),
                },
                "store": False,
            }
            if gen_config:
                kwargs["generation_config"] = gen_config

            interaction = client.interactions.create(**kwargs)
            pacer.mark_call()
            tracker.record(interaction)
            return BatchMCQResponse.model_validate_json(interaction.output_text)
        except Exception as exc:
            pacer.mark_call()
            if is_daily_quota_error(exc):
                raise DailyQuotaExhausted(str(exc)) from exc
            if attempt == max_retries:
                if is_rate_limit_error(exc):
                    raise DailyQuotaExhausted(f"Rate limit persisted: {exc}") from exc
                raise
            wait = 15 * attempt if is_rate_limit_error(exc) else 2**attempt
            print(f"  [retry {attempt}/{max_retries}] batch error: {exc} (sleeping {wait}s)")
            time.sleep(wait)

    raise RuntimeError("Unreachable")


def checkpoint_path_for(subject: str, chapter_id: str) -> Path:
    ckpt_dir = RAW_FACTS_DIR / subject / "_mcq_checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    return ckpt_dir / f"{chapter_id}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate grounded MCQs from extracted raw facts.")
    parser.add_argument("--subject", required=True, help="Subject ID")
    parser.add_argument("--chapter-no", type=int, default=None, help="Only generate a specific chapter number")
    parser.add_argument("--batch-size", type=int, default=20, help="Facts per LLM call (default: 20)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing chapter JSON & checkpoints")
    parser.add_argument(
        "--model",
        default=os.getenv("GEMINI_MCQ_MODEL") or os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
        help="Gemini model for Stage B MCQ generation",
    )
    parser.add_argument(
        "--thinking",
        default=os.getenv("GEMINI_MCQ_THINKING", "low"),
        help="Thinking level: minimal, low, medium, high (default: low)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=float(os.getenv("API_DELAY_SECONDS", "4.5")),
        help="Seconds to pause between API calls (default: 4.5 for Free Tier; 0 for paid)",
    )
    parser.add_argument(
        "--max-requests",
        type=int,
        default=int(os.getenv("MAX_REQUESTS_PER_RUN", "0")),
        help="Max API calls in this run (0 = unlimited)",
    )
    args = parser.parse_args()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        sys.exit("Error: GEMINI_API_KEY is not set in .env")

    chapters = group_pages_into_chapters(args.subject)
    if args.chapter_no is not None:
        chapters = [c for c in chapters if c["chapter_no"] == args.chapter_no]

    if not chapters:
        sys.exit(f"No chapters found for subject={args.subject} (chapter_no={args.chapter_no})")

    thinking_level = normalize_thinking_level(args.model, args.thinking)
    system_prompt = PROMPT_PATH.read_text(encoding="utf-8")
    client = genai.Client(api_key=api_key)
    pacer = RatePacer(args.delay)
    tracker = UsageTracker(model=args.model)

    out_dir = DATA_DIR / args.subject
    out_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"[mcq-gen] subject={args.subject} model={args.model} "
        f"thinking={thinking_level or 'default'} delay={args.delay}s batch_size={args.batch_size}"
    )

    hit_limit = False
    try:
        for chapter in chapters:
            if hit_limit:
                break

            out_path = out_dir / f"{chapter['chapter_id']}.json"
            ckpt_path = checkpoint_path_for(args.subject, chapter["chapter_id"])

            if out_path.exists() and not args.overwrite:
                print(f"[skip] {out_path.name} already exists")
                continue

            if args.overwrite and ckpt_path.exists():
                ckpt_path.unlink()

            facts = chapter["facts"]
            vocab_hint = build_compact_vocab_hint(facts)

            # Load batch-level checkpoint if resuming mid-chapter
            next_start = 0
            validated_questions: list[Question] = []
            if ckpt_path.exists():
                ckpt = json.loads(ckpt_path.read_text(encoding="utf-8"))
                next_start = int(ckpt.get("next_start", 0))
                validated_questions = [Question.model_validate(q) for q in ckpt.get("questions", [])]
                print(
                    f"[resume] {chapter['chapter_id']} from fact {next_start + 1}/{len(facts)} "
                    f"({len(validated_questions)} questions already saved)"
                )
            else:
                print(
                    f"[generate] {chapter['chapter_id']} ({chapter['chapter_title']}): "
                    f"{len(facts)} facts in batches of {args.batch_size}"
                )

            seq = len(validated_questions) + 1
            completed_chapter = True

            for start in range(next_start, len(facts), args.batch_size):
                if args.max_requests > 0 and tracker.requests >= args.max_requests:
                    print(f"\n[paused] Reached --max-requests={args.max_requests}. Re-run later to resume.")
                    completed_chapter = False
                    hit_limit = True
                    break

                batch = facts[start : start + args.batch_size]
                resp = generate_batch(
                    client,
                    args.model,
                    thinking_level,
                    system_prompt,
                    chapter,
                    batch,
                    vocab_hint,
                    pacer,
                    tracker,
                )

                accepted = 0
                rejected = 0
                seen_in_batch: set[int] = set()

                for gen in resp.questions:
                    if gen.fact_idx < 0 or gen.fact_idx >= len(batch) or gen.fact_idx in seen_in_batch:
                        rejected += 1
                        continue
                    seen_in_batch.add(gen.fact_idx)
                    matched = batch[gen.fact_idx]

                    options_obj = (
                        gen.options
                        if gen.options is not None
                        else (STANDARD_BOHUPODI_OPTIONS if gen.type == "multiple_completion" else None)
                    )
                    if options_obj is None:
                        rejected += 1
                        continue

                    try:
                        q = Question(
                            id=f"{args.subject[:4]}_{chapter['chapter_id']}_{seq:04d}",
                            type=gen.type,
                            question=gen.question.strip(),
                            statements=gen.statements if gen.type == "multiple_completion" else [],
                            question_footer=(
                                "নিচের কোনটি সঠিক?" if gen.type == "multiple_completion" else None
                            ),
                            options=options_obj,
                            answer=gen.answer,
                            explanation=gen.explanation.strip(),
                            exam_tags=matched.get("exam_tags", []),
                            source=QuestionSource(
                                pdf=chapter["pdf"],
                                page=matched["page"],
                                fact_no=matched["fact_no"],
                                raw_fact=matched["raw_text"],
                            ),
                        )
                        validated_questions.append(q)
                        seq += 1
                        accepted += 1
                    except Exception as val_err:
                        rejected += 1
                        print(f"    [reject] idx={gen.fact_idx} (fact {matched['fact_no']}): {val_err}")

                # Save batch checkpoint immediately so zero API calls are lost on pause/quota
                next_idx = start + args.batch_size
                ckpt_path.write_text(
                    json.dumps(
                        {
                            "next_start": next_idx,
                            "questions": [q.model_dump() for q in validated_questions],
                        },
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                print(
                    f"  batch {start + 1}..{min(next_idx, len(facts))}: "
                    f"accepted={accepted} rejected={rejected} (checkpoint saved)"
                )

            if completed_chapter:
                chapter_file = ChapterFile(
                    chapter_id=chapter["chapter_id"],
                    subject_id=chapter["subject_id"],
                    subject_name=chapter["subject_name"],
                    paper=chapter["paper"],
                    chapter_no=chapter["chapter_no"],
                    chapter_title=chapter["chapter_title"],
                    reference_book=chapter["reference_book"],
                    questions=validated_questions,
                )
                out_path.write_text(
                    json.dumps(chapter_file.model_dump(), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                if ckpt_path.exists():
                    ckpt_path.unlink()
                print(f"[saved] {out_path} ({len(validated_questions)}/{len(facts)} facts converted)")
    except DailyQuotaExhausted as exc:
        print(f"\n[quota paused] Daily/rate quota reached ({exc}).")
        print("Every finished batch is checkpointed safely. Re-run tomorrow to continue seamlessly.")
    finally:
        tracker.print_summary("Stage B MCQ Generation")


if __name__ == "__main__":
    main()
