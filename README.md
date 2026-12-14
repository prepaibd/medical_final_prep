# Medical Final Prep — Bangladesh (MBBS / BDS)

Chapter-based final preparation web platform for the Bangladesh Medical Admission Test covering **Physics, Chemistry, Biology, English, GK, and Manobik Gunaboli**.

- **No database required** — all questions are stored as structured JSON files in `data/`.
- **Runs 100% locally without any API key** — the corpus is built by Claude from the scanned PDFs; no external API.
- **Two study modes** — **Practice Mode** (collapsed solution unlocked after selecting an option) and **Timed Test Mode** (sticky countdown timer, confirmation popup, `+1` / `−0.25` marking scorecard, and filtered `All / Right / Wrong / Unanswered` review).
- **Configurable via `.env`** — adjust `SECONDS_PER_QUESTION` (default `30`), `RIGHT_ANSWER_MARK` (`1.0`), and `NEGATIVE_MARK` (`0.25`).

## Quick Start (Web Platform)

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
```

Then open **http://127.0.0.1:8000** in your browser.

## Corpus workflow (`sources/` → `data/`) — no API, built by Claude

The Gemini pipeline is retired (old scripts kept in `pipeline/legacy/`). Claude reads the scanned
page images itself, writes the raw facts, verifies them and writes the MCQs. Full plan:
[GK_CORPUS_PLAN.md](GK_CORPUS_PLAN.md).

```bash
# Phase 0 — page images + zoomed tiles + page map (free, local)
.venv/bin/python pipeline/01_render_pages.py --subject gk --dpi 200
.venv/bin/python pipeline/crop_columns.py --subject gk          # rendered_pages/gk/crops/page_NNN_{L1,L2,R1,R2}.jpg
#   page map: rendered_pages/gk/page_map.json (parts, chapter start pages, agent batches)

# Phase 1 — Claude transcribes pages → raw_facts/gk/page_NNN.json
#   rules: pipeline/prompts/claude_extract_gk.md
.venv/bin/python pipeline/02b_build_facts.py --subject gk       # → raw_facts/gk/_facts.json

# Phase 2 — verification
.venv/bin/python pipeline/verify_facts.py --subject gk          # → raw_facts/gk/_verify_report.md
#   second independent reading → raw_facts/gk/_check/page_NNN.json, then:
.venv/bin/python pipeline/compare_readings.py --subject gk      # → raw_facts/gk/_diff_report.md

# Phase 3 — MCQs: Claude writes data/gk/_parts/<chapter>__N.json (rules: pipeline/prompts/claude_mcq_gk.md)
.venv/bin/python pipeline/03b_mcq_tools.py prepare  --subject gk   # eligible facts → data/gk/_work/
.venv/bin/python pipeline/03b_mcq_tools.py assemble --subject gk   # parts → data/gk/<chapter>.json
.venv/bin/python pipeline/03b_mcq_tools.py verify   --subject gk   # → data/gk/_mcq_report.md

# Phase 4 — validate all sets and rebuild data/catalog.json
.venv/bin/python pipeline/04_validate_and_index.py
```

### Correcting a fact or question after review

The printed fact text (`raw_text`) is never edited. A departure from the book is recorded on the
fact in `raw_facts/gk/page_NNN.json`, then the four commands above (from `02b_build_facts.py`
onward, skipping `prepare`) are rerun:

| Field | Effect |
| --- | --- |
| `skip_mcq: true` + `skip_mcq_reason` | No question for this fact. |
| `user_note` | Instruction for whoever writes the MCQ. |
| `correction` | Student-facing Bangla text, shown as **সংশোধনী** under the printed fact in the solution panel. The verifier accepts it as an answer source. |

The rewritten question itself goes in the matching `data/gk/_parts/` file. The expert review and
its fixes are in `data/gk/_expert_review_report.md`. Questions whose answer can change over time
end with "(২০২৬ সালের তথ্য অনুযায়ী)"; search for that text once a year.

### Expert review in the web app

On a subject page, **বিশেষজ্ঞ রিভিউ** opens a review section for a subject expert. It shows each
question with its key, explanation, printed fact, সংশোধনী and a link to the scanned book page. The
expert marks each question **ঠিক আছে / ভুল / সন্দেহজনক**, with a comment and, if needed, the answer
it should have.

- Queues: রিভিউ দরকার, সংশোধনী আছে, ভেরিফায়ার ফ্ল্যাগ (from `_mcq_report.md`), সময়নির্ভর (২০২৬), বিগত পরীক্ষা,
  সব প্রশ্ন, or any single set; status filter রিভিউ বাকি / ভুল / সন্দেহজনক / ঠিক আছে / পরিবর্তিত.
- **রিভিউ দরকার** lists the questions in `data/<subject>/_review/needs_review.json`
  (`{"items": {"<question id>": "<reason>"}}`): book answers kept as printed that differ from standard
  textbooks or contradict another fact. The reason shows on each card and in the export. The page
  opens on this queue when it has questions (biology: 39), otherwise on সংশোধনী আছে.
- Verdicts are saved on this computer in `data/<subject>/_review/reviews.json`, with the reviewer's
  name, the time, and a fingerprint of the question. If the question is edited later, its verdict
  becomes "পরিবর্তিত" and the question returns to the queue.
- **রিপোর্ট ডাউনলোড** gives a Markdown file of every ভুল / সন্দেহজনক / পরিবর্তিত question; fixes are
  then made with the workflow above.
- Set `REVIEW_MODE=false` in `.env` to hide the section (and its API) before sharing the app with
  students. Code: `app/expert_review.py`.

### How the GK sets are served

- **Rapid Review** is split into themed sets (`<paper>_rapid_review_1.json`, `_2` …) by table
  number; the groups are `SET_SPLITS` in `pipeline/03b_mcq_tools.py`. Question ids keep the
  original chapter id, so the split can change without breaking saved progress.
- **Page numbers:** `source.page` is the PDF page; `source.book_page` is the printed page, from
  `book_page_rules` in `rendered_pages/gk/page_map.json` (PDF 2–38: +304, PDF 40–64: +303; the
  part dividers, PDF 1 and 39, are unnumbered).
- **Exam filter:** "শুধুমাত্র বিগত পরীক্ষার প্রশ্ন" can be narrowed to BCS / MAT / DAT / অন্যান্য
  (university admission tags such as DU-D, RU-A).

Rules that hold everywhere:
- Printed text only. Handwritten pen corrections are stored as `pen_note` and flagged, never used as an answer.
- Exam tags (`[BCS: …]`, `[MAT: …]`, `[DAT: …]`) stay in the fact text; `facts_builder.py` parses them.
- One MCQ per fact or table row; no outside facts.
