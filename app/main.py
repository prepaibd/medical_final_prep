from __future__ import annotations

import hashlib
import json
import os
import random
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.expert_review import create_router as create_review_router
from app.schemas import Catalog, ChapterFile, ChapterSummary, SubjectCatalog

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = Path(__file__).resolve().parent / "static"

load_dotenv(BASE_DIR / ".env")

SUBJECT_REGISTRY: list[dict[str, str]] = [
    {
        "id": "biology",
        "name_bn": "জীববিজ্ঞান",
        "name_en": "Biology",
        "code": "BIO",
        "accent": "#0d7a5f",
    },
    {
        "id": "chemistry",
        "name_bn": "রসায়ন",
        "name_en": "Chemistry",
        "code": "CHEM",
        "accent": "#9a3412",
    },
    {
        "id": "physics",
        "name_bn": "পদার্থবিজ্ঞান",
        "name_en": "Physics",
        "code": "PHY",
        "accent": "#1d4ed8",
    },
    {
        "id": "english",
        "name_bn": "ইংরেজি",
        "name_en": "English",
        "code": "ENG",
        "accent": "#6d28d9",
    },
    {
        "id": "gk",
        "name_bn": "সাধারণ জ্ঞান",
        "name_en": "General Knowledge",
        "code": "GK",
        "accent": "#b45309",
    },
    {
        "id": "manobik_gunaboli",
        "name_bn": "মানবিক গুণাবলি",
        "name_en": "Manobik Gunaboli",
        "code": "MG",
        "accent": "#be123c",
    },
]

SUBJECT_MAP = {s["id"]: s for s in SUBJECT_REGISTRY}


def get_runtime_config() -> dict:
    load_dotenv(BASE_DIR / ".env", override=True)
    seconds_per_q = int(os.getenv("SECONDS_PER_QUESTION", "30"))
    right_mark = float(os.getenv("RIGHT_ANSWER_MARK", "1.0"))
    negative_mark = float(os.getenv("NEGATIVE_MARK", "0.25"))
    return {
        "seconds_per_question": max(5, seconds_per_q),
        "right_answer_mark": right_mark,
        "negative_mark": negative_mark,
        "review_enabled": review_enabled(),
    }


def review_enabled() -> bool:
    """Expert-review section (REVIEW_MODE in .env, default on). Turn off before sharing with students."""
    return os.getenv("REVIEW_MODE", "true").strip().lower() in ("1", "true", "yes", "on")


def base_author_name(author: Optional[str]) -> Optional[str]:
    if not author:
        return None
    name = author.split("(")[0].strip()
    return name or None


# Papers listed in book order where alphabetical order would be wrong; others sort by name after these.
PAPER_ORDER = {"বাংলাদেশ বিষয়াবলি": 0, "আন্তর্জাতিক বিষয়াবলি": 1}

EXAM_MAIN_TYPES = ("BCS", "MAT", "DAT")
EXAM_OTHER = "অন্যান্য"


def exam_categories(tags: list[str]) -> set[str]:
    """'BCS: 44th' → 'BCS'; university admission tags (DU-D, RU-A …) → 'অন্যান্য'."""
    out = set()
    for t in tags:
        prefix = t.split(":", 1)[0].strip().upper()
        out.add(prefix if prefix in EXAM_MAIN_TYPES else EXAM_OTHER)
    return out


def build_catalog_from_disk() -> Catalog:
    subjects_out: list[SubjectCatalog] = []
    grand_questions = 0
    grand_chapters = 0

    for meta in SUBJECT_REGISTRY:
        subj_dir = DATA_DIR / meta["id"]
        chapters: list[ChapterSummary] = []

        if subj_dir.exists() and subj_dir.is_dir():
            for json_path in sorted(subj_dir.glob("*.json")):
                if json_path.name == "manifest.json":
                    continue
                try:
                    raw = json.loads(json_path.read_text(encoding="utf-8"))
                    chap = ChapterFile.model_validate(raw)
                except Exception:
                    continue

                single_count = sum(1 for q in chap.questions if q.type == "single")
                mc_count = sum(
                    1 for q in chap.questions if q.type == "multiple_completion"
                )
                exam_count = sum(1 for q in chap.questions if q.exam_tags)
                author_counter: dict[str, int] = {}
                for q in chap.questions:
                    auth = base_author_name(q.source.author)
                    if auth:
                        author_counter[auth] = author_counter.get(auth, 0) + 1
                author_counts = dict(sorted(author_counter.items(), key=lambda kv: (-kv[1], kv[0])))
                type_counter: dict[str, int] = {}
                for q in chap.questions:
                    for cat in exam_categories(q.exam_tags):
                        type_counter[cat] = type_counter.get(cat, 0) + 1
                order = list(EXAM_MAIN_TYPES) + [EXAM_OTHER]
                exam_type_counts = {k: type_counter[k] for k in order if k in type_counter}

                chapters.append(
                    ChapterSummary(
                        chapter_id=chap.chapter_id,
                        file=f"{meta['id']}/{json_path.name}",
                        paper=chap.paper,
                        chapter_no=chap.chapter_no,
                        chapter_title=chap.chapter_title,
                        reference_book=chap.reference_book,
                        question_count=len(chap.questions),
                        single_count=single_count,
                        multiple_completion_count=mc_count,
                        exam_tagged_count=exam_count,
                        author_counts=author_counts,
                        exam_type_counts=exam_type_counts,
                    )
                )

        chapters.sort(key=lambda c: (PAPER_ORDER.get(c.paper, len(PAPER_ORDER)), c.paper, c.chapter_no, c.chapter_id))
        subj_q_total = sum(c.question_count for c in chapters)
        grand_questions += subj_q_total
        grand_chapters += len(chapters)

        subjects_out.append(
            SubjectCatalog(
                id=meta["id"],
                name_bn=meta["name_bn"],
                name_en=meta["name_en"],
                code=meta["code"],
                accent=meta["accent"],
                chapters=chapters,
                total_questions=subj_q_total,
            )
        )

    return Catalog(
        subjects=subjects_out,
        total_questions=grand_questions,
        total_chapters=grand_chapters,
    )


def load_chapter(subject_id: str, chapter_id: str) -> ChapterFile:
    if subject_id not in SUBJECT_MAP:
        raise HTTPException(status_code=404, detail="Subject not found.")

    subj_dir = DATA_DIR / subject_id
    if not subj_dir.exists():
        raise HTTPException(status_code=404, detail="Chapter not found.")

    # Direct filename lookup first, then scan fallback by chapter_id
    direct_path = subj_dir / f"{chapter_id}.json"
    candidates = [direct_path] if direct_path.exists() else sorted(subj_dir.glob("*.json"))

    for path in candidates:
        if path.name == "manifest.json":
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            chap = ChapterFile.model_validate(raw)
            if chap.chapter_id == chapter_id or path.stem == chapter_id:
                return chap
        except Exception:
            continue

    raise HTTPException(status_code=404, detail="Chapter not found.")


app = FastAPI(
    title="Medical Final Prep — Bangladesh",
    description="Chapter-based Medical Admission Test Practice & Timed Exam Platform",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(
    create_review_router(
        base_dir=BASE_DIR,
        data_dir=DATA_DIR,
        subject_map=SUBJECT_MAP,
        paper_order=PAPER_ORDER,
        enabled=review_enabled,
    )
)


def _asset_version(filename: str) -> str:
    return hashlib.sha1((STATIC_DIR / filename).read_bytes()).hexdigest()[:10]


@app.get("/", include_in_schema=False)
def serve_index() -> HTMLResponse:
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    html = html.replace("/static/styles.css", f"/static/styles.css?v={_asset_version('styles.css')}")
    html = html.replace("/static/app.js", f"/static/app.js?v={_asset_version('app.js')}")
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/api/config")
def api_config() -> dict:
    return get_runtime_config()


@app.get("/api/catalog")
def api_catalog() -> dict:
    catalog_path = DATA_DIR / "catalog.json"
    if catalog_path.exists():
        try:
            data = json.loads(catalog_path.read_text(encoding="utf-8"))
            Catalog.model_validate(data)
            return data
        except Exception:
            pass
    return build_catalog_from_disk().model_dump()


@app.get("/api/subjects/{subject_id}/chapters/{chapter_id}")
def api_chapter_questions(
    subject_id: str,
    chapter_id: str,
    limit: Optional[int] = Query(default=None, ge=1, le=1000),
    shuffle: bool = Query(default=False),
    exam_only: bool = Query(default=False),
    exam_type: Optional[str] = Query(default=None),
    author: Optional[str] = Query(default=None),
) -> dict:
    chap = load_chapter(subject_id, chapter_id)
    questions = list(chap.questions)

    if author:
        target_author = base_author_name(author)
        questions = [q for q in questions if base_author_name(q.source.author) == target_author]

    if exam_only:
        questions = [q for q in questions if q.exam_tags]
        if exam_type:
            questions = [q for q in questions if exam_type in exam_categories(q.exam_tags)]

    if shuffle:
        random.shuffle(questions)

    if limit is not None and limit < len(questions):
        questions = questions[:limit]

    cfg = get_runtime_config()
    payload = chap.model_dump()
    payload["questions"] = [q.model_dump() for q in questions]
    payload["total_available"] = len(chap.questions)
    payload["returned_count"] = len(questions)
    payload["config"] = cfg
    return payload


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app.main:app", host=host, port=port, reload=True)
