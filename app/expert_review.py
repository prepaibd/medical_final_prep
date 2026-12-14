"""Expert review of the question corpus (local, no database).

A subject expert browses the questions in the web app, marks each one ঠিক আছে / ভুল / সন্দেহজনক,
and can add a comment and the answer it should have. Verdicts are stored in
data/<subject>/_review/reviews.json (a sub-folder, so the chapter validators never read it).

Each verdict keeps a fingerprint of the question as it was reviewed. If the question is edited
later, the verdict becomes "stale" and the question returns to the unreviewed queue.

Questions that need an expert check for a known reason (e.g. the book's printed answer differs from
standard textbooks, or the book contradicts itself) are listed in data/<subject>/_review/needs_review.json
as {"items": {"<question id>": "<reason in Bengali>"}}; they form the "রিভিউ দরকার" category and the
reason is shown on each card and in the export.

The export (Markdown) lists every ভুল / সন্দেহজনক question with the expert's comment, ready to be
turned into fixes with the usual `user_note` / `correction` workflow (see README).
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

BN_TO_ASCII = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
TIME_BOUND_MARK = "২০২৬ সালের তথ্য অনুযায়ী"
VERDICT_LABELS = {"ok": "ঠিক আছে", "wrong": "ভুল", "doubt": "সন্দেহজনক"}
OPTION_LABELS_BN = {"a": "ক", "b": "খ", "c": "গ", "d": "ঘ"}

CATEGORIES: list[tuple[str, str, str]] = [
    # key, label, what it means
    ("needs_review", "রিভিউ দরকার", "বইয়ের উত্তর প্রচলিত তথ্য থেকে ভিন্ন, বা বই নিজেই স্ববিরোধী — বিশেষজ্ঞের যাচাই দরকার"),
    ("corrected", "সংশোধনী আছে", "বইয়ের তথ্য থেকে সরে আসা প্রশ্ন — বিশেষজ্ঞের অনুমোদন দরকার"),
    ("flagged", "ভেরিফায়ার ফ্ল্যাগ", "স্বয়ংক্রিয় যাচাইয়ে সন্দেহজনক চিহ্নিত"),
    ("timebound", "সময়নির্ভর (২০২৬)", "উত্তর সময়ের সাথে বদলাতে পারে"),
    ("exam", "বিগত পরীক্ষার প্রশ্ন", "BCS / MAT / DAT ইত্যাদিতে এসেছে"),
    ("all", "সব প্রশ্ন", "পুরো প্রশ্নব্যাংক"),
]
FLAG_LINE_RE = re.compile(r"^- ([A-Z][A-Z\-]*\??) ([^\s:]+): (.*)$")


class ReviewIn(BaseModel):
    verdict: Literal["ok", "wrong", "doubt"]
    reviewer: str = Field(min_length=1, max_length=80)
    comment: str = Field(default="", max_length=4000)
    suggested: str = Field(default="", max_length=1000)


def fingerprint(q: dict) -> str:
    core = {
        "question": q.get("question"),
        "statements": q.get("statements") or [],
        "options": q.get("options"),
        "answer": q.get("answer"),
        "explanation": q.get("explanation"),
        "correction": (q.get("source") or {}).get("correction"),
    }
    return hashlib.sha1(json.dumps(core, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def create_router(
    *,
    base_dir: Path,
    data_dir: Path,
    subject_map: dict[str, dict],
    paper_order: dict[str, int],
    enabled: Callable[[], bool],
) -> APIRouter:
    router = APIRouter()
    lock = threading.Lock()
    cache: dict[str, tuple[tuple, list[dict], dict[str, list[str]]]] = {}

    # ------------------------------------------------------------------ helpers
    def check(subject: str) -> Path:
        if not enabled():
            raise HTTPException(status_code=404, detail="Review mode is turned off.")
        if subject not in subject_map:
            raise HTTPException(status_code=404, detail="Subject not found.")
        return data_dir / subject

    def reviews_path(subject: str) -> Path:
        return data_dir / subject / "_review" / "reviews.json"

    def load_reviews(subject: str) -> dict[str, dict]:
        p = reviews_path(subject)
        if not p.exists():
            return {}
        return json.loads(p.read_text(encoding="utf-8")).get("reviews", {})

    def save_reviews(subject: str, reviews: dict[str, dict]) -> None:
        p = reviews_path(subject)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps({"version": 1, "reviews": reviews}, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(p)

    def parse_verifier_flags(subject: str) -> dict[str, list[str]]:
        """data/<subject>/_mcq_report.md → {question id: [flag lines]} (info notes are left out)."""
        report = data_dir / subject / "_mcq_report.md"
        out: dict[str, list[str]] = {}
        if not report.exists():
            return out
        cid = None
        for line in report.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                cid = line[3:].split(" — ")[0].strip()
                continue
            m = FLAG_LINE_RE.match(line)
            if not (m and cid):
                continue
            code, fact_no, msg = m.groups()
            ascii_id = fact_no.translate(BN_TO_ASCII).replace(".", "_").replace("-", "")
            out.setdefault(f"{subject}_{cid}_{ascii_id}", []).append(f"{code} {msg}")
        return out

    def needs_review_path(subject: str) -> Path:
        return data_dir / subject / "_review" / "needs_review.json"

    def load_needs_review(subject: str) -> dict[str, str]:
        """{question id: reason} for questions an expert must check (see module docstring)."""
        p = needs_review_path(subject)
        if not p.exists():
            return {}
        return json.loads(p.read_text(encoding="utf-8")).get("items", {})

    def load_corpus(subject: str) -> tuple[list[dict], dict[str, list[str]]]:
        """All questions of a subject in catalog order, each with its set info; cached by file mtimes."""
        d = data_dir / subject
        files = sorted(d.glob("*.json"))
        report = d / "_mcq_report.md"
        nr = needs_review_path(subject)
        key = tuple((f.name, f.stat().st_mtime_ns) for f in files) + (
            (report.stat().st_mtime_ns if report.exists() else 0),
            (nr.stat().st_mtime_ns if nr.exists() else 0),
        )
        hit = cache.get(subject)
        if hit and hit[0] == key:
            return hit[1], hit[2]
        sets = []
        for f in files:
            try:
                raw = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(raw, dict) or "questions" not in raw:
                continue
            sets.append(raw)
        sets.sort(key=lambda c: (paper_order.get(c.get("paper", ""), len(paper_order)), c.get("paper", ""),
                                 c.get("chapter_no", 0), c.get("chapter_id", "")))
        items = []
        for c in sets:
            for q in c["questions"]:
                items.append({
                    "chapter_id": c["chapter_id"],
                    "chapter_no": c.get("chapter_no"),
                    "chapter_title": c.get("chapter_title", ""),
                    "paper": c.get("paper", ""),
                    "q": q,
                })
        flags = parse_verifier_flags(subject)
        notes = load_needs_review(subject)
        for it in items:
            it["review_note"] = notes.get(it["q"]["id"])
        cache[subject] = (key, items, flags)
        return items, flags

    def categories_of(item: dict, flags: dict[str, list[str]]) -> set[str]:
        q = item["q"]
        cats = {"all"}
        if item.get("review_note"):
            cats.add("needs_review")
        if (q.get("source") or {}).get("correction"):
            cats.add("corrected")
        if q["id"] in flags:
            cats.add("flagged")
        if TIME_BOUND_MARK in q.get("question", "") or TIME_BOUND_MARK in q.get("explanation", ""):
            cats.add("timebound")
        if q.get("exam_tags"):
            cats.add("exam")
        return cats

    def status_of(item: dict, reviews: dict[str, dict]) -> str:
        r = reviews.get(item["q"]["id"])
        if not r:
            return "unreviewed"
        if r.get("fingerprint") != fingerprint(item["q"]):
            return "stale"
        return r["verdict"]

    def tally(rows: list[dict], reviews: dict[str, dict]) -> dict[str, int]:
        t = {"total": len(rows), "ok": 0, "wrong": 0, "doubt": 0, "stale": 0, "unreviewed": 0}
        for it in rows:
            t[status_of(it, reviews)] += 1
        t["reviewed"] = t["ok"] + t["wrong"] + t["doubt"]
        return t

    # ------------------------------------------------------------------ endpoints
    @router.get("/api/review/{subject}/overview")
    def overview(subject: str) -> dict:
        check(subject)
        items, flags = load_corpus(subject)
        reviews = load_reviews(subject)
        cats = []
        for key, label, hint in CATEGORIES:
            rows = [it for it in items if key in categories_of(it, flags)]
            cats.append({"key": key, "label": label, "hint": hint, **tally(rows, reviews)})
        sets: dict[str, dict] = {}
        for it in items:
            s = sets.setdefault(it["chapter_id"], {
                "chapter_id": it["chapter_id"], "chapter_no": it["chapter_no"],
                "chapter_title": it["chapter_title"], "paper": it["paper"], "rows": [],
            })
            s["rows"].append(it)
        set_list = []
        for s in sets.values():
            rows = s.pop("rows")
            set_list.append({**s, **tally(rows, reviews)})
        reviewers = sorted({r.get("reviewer", "") for r in reviews.values() if r.get("reviewer")})
        return {"categories": cats, "sets": set_list, "reviewers": reviewers}

    @router.get("/api/review/{subject}/questions")
    def questions(
        subject: str,
        scope: str = Query(default="cat:corrected"),
        status: str = Query(default="unreviewed"),
    ) -> dict:
        check(subject)
        items, flags = load_corpus(subject)
        reviews = load_reviews(subject)
        kind, _, value = scope.partition(":")
        if kind == "cat":
            rows = [it for it in items if value in categories_of(it, flags)]
        elif kind == "set":
            rows = [it for it in items if it["chapter_id"] == value]
        else:
            raise HTTPException(status_code=400, detail="scope must be cat:<key> or set:<chapter_id>")
        if status == "unreviewed":
            rows = [it for it in rows if status_of(it, reviews) in ("unreviewed", "stale")]
        elif status != "all":
            rows = [it for it in rows if status_of(it, reviews) == status]
        out = []
        for it in rows:
            q = it["q"]
            out.append({
                "chapter_id": it["chapter_id"],
                "chapter_no": it["chapter_no"],
                "chapter_title": it["chapter_title"],
                "paper": it["paper"],
                "question": q,
                "categories": sorted(categories_of(it, flags) - {"all"}),
                "verifier_flags": flags.get(q["id"], []),
                "review_note": it.get("review_note"),
                "status": status_of(it, reviews),
                "review": reviews.get(q["id"]),
            })
        return {"count": len(out), "items": out}

    @router.put("/api/review/{subject}/questions/{question_id}")
    def save_review(subject: str, question_id: str, body: ReviewIn) -> dict:
        check(subject)
        items, _ = load_corpus(subject)
        item = next((it for it in items if it["q"]["id"] == question_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Question not found.")
        entry = {
            "verdict": body.verdict,
            "reviewer": body.reviewer.strip(),
            "comment": body.comment.strip(),
            "suggested": body.suggested.strip(),
            "at": datetime.now().isoformat(timespec="seconds"),
            "fingerprint": fingerprint(item["q"]),
            "chapter_id": item["chapter_id"],
        }
        with lock:
            reviews = load_reviews(subject)
            reviews[question_id] = entry
            save_reviews(subject, reviews)
        return {"status": body.verdict, "review": entry}

    @router.delete("/api/review/{subject}/questions/{question_id}")
    def delete_review(subject: str, question_id: str) -> dict:
        check(subject)
        with lock:
            reviews = load_reviews(subject)
            reviews.pop(question_id, None)
            save_reviews(subject, reviews)
        return {"status": "unreviewed"}

    @router.get("/api/review/{subject}/export")
    def export(subject: str) -> PlainTextResponse:
        """Markdown list of every ভুল / সন্দেহজনক / stale question, for turning into fixes."""
        check(subject)
        items, _ = load_corpus(subject)
        reviews = load_reviews(subject)
        by_status: dict[str, list[dict]] = {"wrong": [], "doubt": [], "stale": []}
        for it in items:
            st = status_of(it, reviews)
            if st in by_status:
                by_status[st].append(it)
        all_t = tally(items, reviews)
        today = datetime.now().strftime("%Y-%m-%d")
        lines = [
            f"# Expert review export — {subject_map[subject]['name_bn']} ({today})",
            "",
            f"Reviewed {all_t['reviewed']} of {all_t['total']} questions: "
            f"ঠিক আছে {all_t['ok']}, ভুল {all_t['wrong']}, সন্দেহজনক {all_t['doubt']}, "
            f"reviewed before a later edit (stale) {all_t['stale']}.",
            "",
        ]
        headings = {"wrong": "ভুল (wrong)", "doubt": "সন্দেহজনক (doubtful)",
                    "stale": "Reviewed before the question was edited (check again)"}
        for st, rows in by_status.items():
            lines += [f"## {headings[st]} — {len(rows)}", ""]
            for it in rows:
                q, r = it["q"], reviews[it["q"]["id"]]
                src = q.get("source") or {}
                page = f"PDF p{src.get('page')}" + (f" (book p{src['book_page']})" if src.get("book_page") else "")
                lines.append(f"### {q['id']} — {it['chapter_title']} · fact {src.get('fact_no')} · {page}")
                lines.append(f"- **Stem:** {q['question']}")
                for s in q.get("statements") or []:
                    lines.append(f"  - {s}")
                opts = " / ".join(
                    f"{OPTION_LABELS_BN[k]}) {v}{' ✓' if k == q['answer'] else ''}" for k, v in q["options"].items()
                )
                lines.append(f"- **Options:** {opts}")
                lines.append(f"- **Printed fact:** {src.get('raw_fact', '')}")
                if it.get("review_note"):
                    lines.append(f"- **রিভিউ দরকার কেন:** {it['review_note']}")
                if src.get("correction"):
                    lines.append(f"- **সংশোধনী (ours):** {src['correction']}")
                lines.append(f"- **Verdict:** {VERDICT_LABELS[r['verdict']]} — {r.get('reviewer', '')}, {r.get('at', '')}")
                if r.get("comment"):
                    lines.append(f"- **Comment:** {r['comment']}")
                if r.get("suggested"):
                    lines.append(f"- **Should be:** {r['suggested']}")
                lines.append("")
        return PlainTextResponse(
            "\n".join(lines),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{subject}_expert_review_{today}.md"'},
        )

    @router.get("/api/page-image/{subject}/{page}")
    def page_image(subject: str, page: int) -> FileResponse:
        check(subject)
        if not 1 <= page <= 9999:
            raise HTTPException(status_code=404, detail="Page not found.")
        path = base_dir / "rendered_pages" / subject / f"page_{page:03d}.jpg"
        if not path.exists():
            raise HTTPException(status_code=404, detail="Page image not found.")
        return FileResponse(path, media_type="image/jpeg")

    return router
