# Bangladesh Medical Admission Final Preparation Platform — Implementation Plan

> **Update 2026-12-13:** the Gemini API pipeline (sections 5–7 below: Stage A/B, Batch API, cost estimates) is retired. The corpus is now built by Claude reading the page images, with no API. See [GK_CORPUS_PLAN.md](GK_CORPUS_PLAN.md). The old scripts are in `pipeline/legacy/`.

## 1. Observations from `sources/` PDFs

Inspecting the three PDFs currently in `sources/` reveals a consistent, structured format across all subjects:

| File | Pages | Format | Structure Observed |
| :--- | :---: | :--- | :--- |
| `MEDI Physic .pdf` | 80 | CamScanner image-only PDF | **মেডিকেল Final Touch** (Unmesh) — Paper divider (`পদার্থবিজ্ঞান ১ম পত্র`) → Chapter header (`অধ্যায়-০১ \| ভৌত জগত ও পরিমাপ`) → Reference book (`ইসহাক স্যার`) → 2-column numbered facts (`০১।`–`৬৯।`+) |
| `Medi- Biology .pdf` | 104 | CamScanner image-only PDF | Paper divider (`উদ্ভিদবিজ্ঞান` / Botany, etc.) → Chapter header (`অধ্যায়-০১ \| কোষ ও এর গঠন`) → Reference book (`হাসান স্যার`) → 2-column numbered facts (`০১।`–`১২৭।`+) |
| `মেডি- রসায়ন .pdf` | 76 | CamScanner image-only PDF | Paper divider (`রসায়ন ১ম পত্র`) → Chapter header (`অধ্যায়-০১ \| ল্যাবরেটরির নিরাপদ ব্যবহার`) → Reference book (`হাজারী স্যার`) → 2-column numbered facts (`০১।`–`১১৬।`+) |

**Key technical findings that shape the pipeline:**
1. **100% scanned images**: Running `pdftotext` yields only `"CamScanner"`. There is no embedded text layer.
2. **Mixed content + pen annotations**: Pages contain 2-column Bengali + English terms, chemical/physics formulas (`H₂SO₄`, `ML²T⁻²`, `10⁻¹⁵ m`), `[MAT: 24-25]` / `[DAT: 19-20]` exam tags, plus handwritten ticks/highlights. Traditional OCR (e.g., Tesseract) struggles with formulas and pen marks — **a Multimodal Vision LLM** reading rendered page images is the right extraction engine.
3. **High fact density**: ~55–70 numbered facts per page (~14,000–15,000 facts across the current 260 pages, before adding English, GK, and Manobik Gunaboli).

---

## 2. Project Directory & Tech Stack (No DB, JSON-Driven)

```text
Medical_Final_Prep/
├── .venv/                         # Python virtual environment
├── .env                           # Runtime config (SECONDS_PER_QUESTION=30, marks, API key)
├── .env.example                   # Template for .env
├── requirements.txt               # fastapi, uvicorn, python-dotenv, pydantic, google-genai, httpx
├── README.md                      # Quickstart & pipeline commands
├── IMPLEMENTATION_PLAN.md         # This plan
├── app/
│   ├── main.py                    # FastAPI backend (serves HTML/JS + JSON API + .env config)
│   ├── schemas.py                 # Shared Pydantic schemas for questions, chapters & catalog
│   └── static/
│       ├── index.html             # Multi-view HTML frontend
│       ├── styles.css             # Responsive Bengali-friendly clinical UI styling
│       └── app.js                 # Navigation, Practice Mode, Test Mode, Timer, Scoring & Review
├── pipeline/
│   ├── 01_render_pages.py         # PDF → 180 DPI JPEG page images (via pdftoppm)
│   ├── 02_extract_facts.py        # Stage A: Vision LLM → structured raw facts per page
│   ├── 03_generate_mcqs.py        # Stage B: Chapter raw facts → exam-standard MCQs (single + বহুপদী)
│   ├── 04_validate_and_index.py   # Schema/grounding checks, option balancing & data/catalog.json build
│   └── prompts/
│       ├── extract_facts.txt      # Stage A extraction instructions
│       └── generate_mcqs.txt      # Stage B strict grounding & distractor quality rules
├── raw_facts/                     # Intermediate extracted facts (resumable & auditable)
│   └── <subject>/page_001.json
├── data/                          # Final platform JSON corpus (read directly by the web app)
│   ├── catalog.json               # Master index: subjects → papers → chapters → question counts
│   ├── physics/
│   ├── chemistry/
│   ├── biology/
│   ├── english/
│   ├── gk/
│   └── manobik_gunaboli/
└── sources/                       # Original source PDFs (read-only)
```

### Configuration (`.env`)
```env
SECONDS_PER_QUESTION=30
RIGHT_ANSWER_MARK=1.0
NEGATIVE_MARK=0.25
HOST=127.0.0.1
PORT=8000
GEMINI_API_KEY=
GEMINI_EXTRACT_MODEL=gemini-3.8-flash
GEMINI_EXTRACT_THINKING=low
EXTRACT_MODE=batch
EXTRACT_BUDGET_USD=5
GEMINI_MCQ_MODEL=gemini-3.8-flash
GEMINI_MCQ_THINKING=low
API_DELAY_SECONDS=0
MAX_REQUESTS_PER_RUN=0
```

*(Note: The web platform itself runs 100% locally with zero API calls; `GEMINI_API_KEY` is only needed if running the automated batch extraction scripts in `pipeline/`.)*

---

## 3. Web Platform Design (Phase 1 — Completed)

### Navigation Flow
`Home (6 Subjects)` → `Subject View (Papers & Chapters)` → `Chapter Setup (Practice vs Test Mode + optional question limit, shuffle, MAT/DAT filter)` → `Active Session`

Supported subjects:
1. **Biology** (জীববিজ্ঞান — উদ্ভিদবিজ্ঞান ও প্রাণিবিজ্ঞান)
2. **Chemistry** (রসায়ন — ১ম ও ২য় পত্র)
3. **Physics** (পদার্থবিজ্ঞান — ১ম ও ২য় পত্র)
4. **English** (ইংরেজি)
5. **General Knowledge (GK)** (সাধারণ জ্ঞান)
6. **Manobik Gunaboli** (মানবিক গুণাবলি)

### Mode 1: Practice Mode
- Displays questions with Bengali OMR options (`ক`, `খ`, `গ`, `ঘ`) — supports both standard 4-option MCQs and **বহুপদী সমাপ্তিসূচক** (`i, ii, iii` statements above options).
- Solution/Explanation box stays hidden until an option is selected.
- Selecting an option immediately highlights **Right (Green)** or **Wrong (Red)** and reveals an expandable `<details>` **Solution** panel with explanation, exact source fact from the PDF, and `[MAT/DAT]` tags.

### Mode 2: Test Mode
- **Fixed Sticky Top Bar**: Live countdown timer (`MM:SS`) calculated as `question_count × SECONDS_PER_QUESTION` (default `30` sec/question from `.env`), live answered counter & progress bar, and **Submit** button.
- Students can select, change, or unselect an option (to avoid negative marking).
- **Native Modal Confirmation Popup (`<dialog>`)** on Submit showing Total, Answered, and Unanswered counts (also auto-submits at `00:00`).
- **Score Summary Dashboard**:
  - Total Questions & Total Marks (`N × 1`)
  - Total Answered & Unanswered
  - Total Right Answers & **Right Marks** (`Right × 1.00`)
  - Total Wrong Answers & **Negative Marks** (`Wrong × 0.25`)
  - **Final Net Score** (`Right Marks − Negative Marks`) & Percentage
- **Detailed Question Review (Below Scorecard)**:
  - Filter tabs: **All** | **Right** | **Wrong** | **Unanswered**
  - Clearly highlights student's choice, correct answer, and expandable solution + source reference.

---

## 4. JSON Data Schema (Unified for Both Question Types)

Each chapter file (e.g., `data/biology/botany_ch01.json`) follows a strict Pydantic-validated schema (`app/schemas.py`):

```json
{
  "chapter_id": "botany_ch01",
  "subject_id": "biology",
  "subject_name": "জীববিজ্ঞান",
  "paper": "উদ্ভিদবিজ্ঞান",
  "chapter_no": 1,
  "chapter_title": "কোষ ও এর গঠন",
  "reference_book": "হাসান স্যার",
  "questions": [
    {
      "id": "bio_b_01_003",
      "type": "single",
      "question": "মানবদেহের দীর্ঘতম কোষ কোনটি?",
      "statements": [],
      "question_footer": null,
      "options": {
        "a": "নেফ্রন",
        "b": "পেশিকোষ",
        "c": "নিউরন",
        "d": "লোহিত রক্তকণিকা"
      },
      "answer": "c",
      "explanation": "মানবদেহের দীর্ঘতম কোষ হলো নিউরন (স্নায়ুকোষ)।",
      "exam_tags": ["DAT: 24-25"],
      "source": {
        "pdf": "Medi- Biology .pdf",
        "page": 2,
        "fact_no": "০৫",
        "raw_fact": "মানবদেহের দীর্ঘতম কোষ → নিউরন। [DAT: 24-25]"
      }
    },
    {
      "id": "bio_b_01_005",
      "type": "multiple_completion",
      "question": "কোষের বর্জ্য পদার্থের অন্তর্ভুক্ত কোনগুলো?",
      "statements": [
        "i. রেজিন ও টেনিন",
        "ii. গাম ও উদ্বায়ী তেল",
        "iii. হরমোন ও পিগমেন্ট"
      ],
      "question_footer": "নিচের কোনটি সঠিক?",
      "options": {
        "a": "i ও ii",
        "b": "i ও iii",
        "c": "ii ও iii",
        "d": "i, ii ও iii"
      },
      "answer": "a",
      "explanation": "রেজিন, টেনিন, গাম ও উদ্বায়ী তেল হলো বর্জ্য পদার্থ। অন্যদিকে হরমোন, পিগমেন্ট, এনজাইম ও নেকটার হলো নিঃসৃত পদার্থ।",
      "exam_tags": ["DAT: 09-10"],
      "source": {
        "pdf": "Medi- Biology .pdf",
        "page": 2,
        "fact_no": "১৪",
        "raw_fact": "রেজিন, টেনিন, গাম, উদ্বায়ী তেল → বর্জ্য পদার্থ। [DAT: 09-10]"
      }
    }
  ]
}
```

---

## 5. Corpus Creation Pipeline (Zero Outside Facts, Exam-Standard Options)

```mermaid
flowchart LR
    A["Source PDFs (sources/)"] --> B["01: Render Pages (pdftoppm 180 DPI PNG)"]
    B --> C["02: Stage A - Vision LLM Extraction (raw_facts/)"]
    C --> D["QA Check: Numbering Continuity & Chapter Grouping"]
    D --> E["03: Stage B - Chapter-Aware MCQ Generator (data/)"]
    E --> F["04: Pydantic Validation, Option Shuffling & Catalog Build"]
```

### Stage A — PDF Image → Structured Raw Facts (`raw_facts/`)
1. Render each PDF page to JPEG (quality 90) at 180 DPI using `pdftoppm` (`pipeline/01_render_pages.py`). Same pixels as PNG, ~3× smaller upload.
2. Extract each page with `gemini-3.8-flash` (`low` thinking, high image detail) through the **Gemini Batch API** at half price (`pipeline/02_extract_facts.py`; `--mode direct` for instant full-price calls):
   - Classifies `divider`, `content`, or `other`; reads left column then right column; joins wrapped lines.
   - Returns the page as **blocks in reading order**: `chapter_banner`, `reference_book`, `extra_writers_info` / `update_info` (one block per writer), `information_twist` (➤ bullets), `rapid_review_banner`, `table` (title, columns, rows), `continued`, `other_section` — each with verbatim facts `{ fact_no, raw_text }`.
   - Python extracts `exam_tags` from `raw_text` (only `[MAT: …]` / `[DAT: …]`-style brackets; formula brackets are untouched).
   - Ignores handwritten pen marks, highlights, and CamScanner watermarks.
3. `pipeline/facts_builder.py` walks all pages in order and writes `raw_facts/<subject>/_facts.json`: chapter per fact (handles mid-page chapter starts), inherited section/writer for continued sections, Twist ids `T-01…` and table-row ids `R1.01…` per chapter, Rapid Review as a separate set per paper; warns about missing/repeated fact numbers, page gaps and duplicate chapter ids.
4. Numbering-continuity check per page; per-page JSON so runs are resumable. Batch jobs are tracked in `raw_facts/<subject>/_batch_jobs/`, spend in `raw_facts/<subject>/_usage.json`.
5. Cost safety: 10-page pilot required before larger runs, `EXTRACT_BUDGET_USD` guard, cost report with projection after every run.

### Stage B — Raw Facts → Exam-Standard MCQs (`data/`)
1. Groups extracted pages into full chapters (`pipeline/03_generate_mcqs.py`) so the generator sees same-chapter vocabulary when crafting distractors.
2. Enforces strict grounding & quality rules:
   - **Zero outside questions**: Every MCQ must match a valid `fact_no` and embed verbatim `raw_fact` in `source`.
   - **Auto-routing**: Atomic facts → `single` (4 options); multi-item / list / multi-property facts → `multiple_completion` (`i, ii, iii` + standard board combo options).
   - **Exam-standard distractors**: Same semantic category, unit, and grammatical form as the correct answer; no throwaway options.
3. Validation & Indexing (`pipeline/04_validate_and_index.py`):
   - Validates all chapter JSON files against Pydantic schemas, checks duplicate IDs, optionally shuffles `single` options for balanced `a/b/c/d` distribution, and rebuilds `data/catalog.json`.

---

## 6. Estimated API Cost Reference (4 PDFs = 324 pages)

Prices are estimates ($0.75 / 1M input, $3.75 / 1M output + thinking for `gemini-3.8-flash`) — verify on Google's pricing page. Paid API key; Batch mode = 50% of the normal price.

| Stage | Normal price | Batch price |
| :--- | :---: | :---: |
| Stage A — extract facts (~2K input + ~6.4K output/thinking tokens per page) | ~$8 | **~$4** (budget $5) |
| Stage B — generate MCQs (not reworked yet) | ~$25 | ~$12, ~$8–10 with shorter output |

The real cost per page is measured by the Stage A pilot (`02_extract_facts.py --report`).

---

## 7. Execution Roadmap

- [x] **Step 1 — Platform MVP**: FastAPI backend, HTML/CSS/JS frontend (Practice + Timed Test Mode, scorecard, filtered review), 26 hand-written sample questions, 4 pipeline scripts.
- [x] **Step 2a — Stage A rework**: Batch mode (half price), `gemini-3.8-flash` for extraction, Python-side exam-tag parsing, budget guard, cost report & projection.
- [ ] **Step 2b — Stage A pilot**: Biology pages 1–5; compare saved facts with the PDF; read the real cost per page from `--report`.
- [ ] **Step 3 — Stage A full run**: all 324 pages (Physics, Chemistry, Biology, GK) within the $5 budget.
- [ ] **Step 4 — Stage B fixes (future)**, before generating any MCQs:
  - Strip only `[MAT/DAT: …]` tags from fact text (the current regex deletes formula brackets like `K₄[Fe(CN)₆]`).
  - Verify answer keys against the source fact (single: correct option appears after `→`; বহুপদী: statement-level check).
  - Report and retry facts the model skipped or that were rejected, instead of moving past them.
  - Spread বহুপদী answers across ক/খ/গ/ঘ (avoid "i, ii ও iii" bias).
  - Read facts from `raw_facts/<subject>/_facts.json` (chapter per fact, sections, Twist, Rapid Review) instead of the per-page files; stop if `_facts.json` reports a duplicate `chapter_id`.
  - Information Twist → tricky contrast questions; Rapid Review tables → one practice set per paper, distractors taken from other rows of the same table.
  - Batch mode + explanations only for বহুপদী questions to cut cost.
- [ ] **Step 5 — Stage B pilot & full run**, then English and Manobik Gunaboli PDFs.
