# Plan — GK PDF → raw facts → verified → MCQ corpus → web platform (no Gemini)

## Context
The user is dropping the Gemini API pipeline (`02_extract_facts.py`, `03_generate_mcqs.py`) for good.
From now on Claude does the work: it reads the scanned page images itself, writes the raw facts,
verifies them, writes the MCQs, and updates the web app. The first source is
`sources/medi- general knowledge .pdf`:
- 64 CamScanner pages with no text layer (book pages ~৩০৬–৩৬৭, "মেডিকেল Final Touch", Unmesh).
- p1 is the divider "সাধারণ জ্ঞান — বাংলাদেশ বিষয়াবলি". The **বাংলাদেশ বিষয়াবলি** part has
  chapters (`অধ্যায়-০১ | বাংলাদেশ পরিচিতি` …). The **আন্তর্জাতিক বিষয়াবলি** part follows (at least p63–64).
- Two content styles:
  1. Two columns of numbered facts (`০১।` … `২১৩।`, "প্রশ্ন → উত্তর", tags like `[BCS: 36th]`, `[MAT: 15-16]`, `[DAT: 19-20]`, `[DU-D: 02-03]`).
  2. `◈ heading:` sections with tables (side-by-side tables, multi-column tables, bullet cells), for example p33, p34, p63, p64.
- Handwritten pen marks (ticks, circles, underlines, some written corrections such as "বর্তমান 2025").

**User decisions:** 1 MCQ per fact/table row · parallel subagents for reading pages · printed text only,
with pen corrections recorded as a `pen_note` and flagged for review · no outside facts.

## Phase 0 — Setup (local, free)
0. Save this plan in the project as `GK_CORPUS_PLAN.md` and record the "no Gemini" decision in memory (update `project-state.md`).
1. Render pages at 200 DPI: `.venv/bin/python pipeline/01_render_pages.py --subject gk` (reuse the existing script; it matches the GK PDF via `common.py` `SUBJECT_PATTERNS["gk"]`).
2. Make left/right column crops of every numbered page (`rendered_pages/gk/crops/page_NNN_L.jpg` / `_R.jpg`, with a small overlap) using a small helper `pipeline/crop_columns.py` (Pillow). Half-page crops read far more accurately than the full page for small Bengali text.
3. Write a **page map**: view all 64 pages at low resolution (header and banners only) and record `rendered_pages/gk/page_map.json`, which gives per page: part (বাংলাদেশ / আন্তর্জাতিক), chapter banners, content style (numbered / table / mixed / divider). This decides how the pages are split into batches and gives the chapter list.
4. Mark the Gemini pipeline as retired: remove the Gemini sections from README/IMPLEMENTATION_PLAN and drop `google-genai` from `requirements.txt`. Leave the old scripts in `pipeline/legacy/`.

## Phase 1 — Raw fact extraction (parallel subagents)
- **Output format:** the same per-page JSON that `pipeline/facts_builder.py` already reads (`raw_facts/gk/page_NNN.json`: `page_type`, `paper`, `blocks[]` with `chapter_banner` / `other_section` / `table`, `facts[{fact_no, raw_text, exam_tags}]`, `columns`, `rows`). This lets the builder be reused as-is. New optional fact fields: `pen_note`, `uncertain` (true when a word is unreadable), `uncertain_reason`.
- **Rules given to every agent** (written once in `pipeline/prompts/claude_extract_gk.md`):
  - Transcribe verbatim; keep Bengali digits and `→`. Read the left column top→bottom, then the right column. Join wrapped lines.
  - Keep exam-tag brackets in `raw_text`. `facts_builder.parse_exam_tags` fills `exam_tags`, so tags are not hand-typed twice.
  - Tables: one block per table. `heading` = the `◈` title (plus a sub-title such as "জাতিসংঘের বিশেষায়িত সংস্থা"). `columns` = header row. One `row` per data row. Side-by-side tables become two blocks. Merged cells are repeated into each row they cover (e.g. "যুক্তরাষ্ট্র" for several airlines). Bullet cells are kept as one cell joined with "; ".
  - Ignore pen ticks, circles, underlines and the CamScanner watermark. Put written pen text in `pen_note` and never in `raw_text`.
  - Never guess: an unclear glyph gets `uncertain: true`.
- **Batching:** ~6 Explore/general-purpose agents run in parallel, each on ~10 consecutive pages (split at chapter borders from the page map). Each agent reads the full page plus the column crops and writes its own `page_NNN.json` files.
- Then run `.venv/bin/python pipeline/02b_build_facts.py --subject gk`, a thin CLI around `facts_builder.build_subject`, which writes `raw_facts/gk/_facts.json`.
- **Builder fix needed:** `facts_builder.slugify_paper` returns `"main"` for both GK parts, so the chapter ids would collide. Add `বাংলাদেশ → bangladesh` and `আন্তর্জাতিক → international` (chapter ids such as `bangladesh_ch01` and `international_ch03`). For table-only `◈` sections with no chapter banner, the builder keeps them under the current chapter, which is correct.

## Phase 2 — Verification
1. **Automatic checks** (`pipeline/verify_facts.py`, local):
   - The builder's numbering continuity (gaps and repeats per chapter) and page gaps.
   - Every numbered fact has `→` or is a full statement; no empty table cells; tag brackets parse.
   - Counts per page compared with the page map (the last fact number on each page).
   - Writes the report to `raw_facts/gk/_verify_report.md`: problems, `uncertain` facts, and `pen_note` facts.
2. **Second-reader pass (independent):** a separate set of agents re-reads every page from the crops *without* seeing the first transcription, producing `raw_facts/gk/_check/page_NNN.json`. A diff script normalises both versions (whitespace, digits, punctuation) and lists the facts that differ.
3. **Adjudication:** Claude looks at each disputed fact in the image and fixes `page_NNN.json`, recording the result in `_verify_report.md` with status `fixed` / `confirmed`.
4. **User checkpoint:** the user spot-checks about 3 pages plus every flagged `pen_note` / `uncertain` fact before any MCQs are written.

## Phase 3 — MCQ corpus (1 per fact)
- **Input:** `raw_facts/gk/_facts.json` only. **Output:** one chapter file per chapter, `data/gk/<chapter_id>.json`, in the existing `ChapterFile` schema (`app/schemas.py`).
- **Writing:** parallel agents, one chapter (or ~150 facts) each, following written rules in `pipeline/prompts/claude_mcq_gk.md`:
  - Every fact or table row gives exactly 1 question; `source.fact_no` and verbatim `source.raw_fact` come from `_facts.json`; `exam_tags` are copied over.
  - `single` is the default. A fact whose answer is a list (e.g. "ধান, পাট, শাপলা", "তিস্তা, ধরলা, করতোয়া ও আত্রাই") becomes `multiple_completion` (i/ii/iii). Its statements come from the fact plus wrong items taken from *other facts in the same chapter*, and its answer is spread across ক/খ/গ/ঘ.
  - Distractors: same type (district↔district, year↔year, person↔person). Take them from other facts or rows of the same chapter or table first. Never use a distractor that is also a true answer to the stem.
  - Table rows: the stem comes from the row's key and the column ("UNESCO-এর সদর দপ্তর কোথায়?"), and distractors come from other rows of the same column.
  - A short Bengali explanation restates the fact only, with no outside facts. Facts with `pen_note` or `uncertain` are left out (or added only after the user confirms them).
  - IDs: `gk_<chapter_id>_<fact_no|Rx.yy>`.
- **Automatic MCQ checks** (`pipeline/verify_mcqs.py`):
  - Pydantic validation and duplicate ids.
  - Coverage: every eligible fact in `_facts.json` has exactly 1 question.
  - Answer-key check: the correct option text appears in the fact's answer side (after `→`, or in the row cell). For বহুপদী, every true statement is checked against the fact.
  - Distractors do not appear in the source fact.
  - a/b/c/d balance (then run `04_validate_and_index.py --shuffle-options` for `single` questions).
- **Spot review:** Claude re-reads ~10% of the questions and every question the checker flagged, and fixes them.

## Phase 4 — Web platform update
- Run `.venv/bin/python pipeline/04_validate_and_index.py --shuffle-options --seed 42` to rebuild `data/catalog.json` (GK grouped by `paper` = বাংলাদেশ বিষয়াবলি / আন্তর্জাতিক বিষয়াবলি; the grouping in `app/static/app.js` ~L331 already works this way).
- Solution panel (`app/static/app.js`): also show the `◈` section/table heading and the source page number. Add this as an optional `section` field on `QuestionSource` in `app/schemas.py`.
- Chapter list: show the question count and exam-tagged count (these already exist in `ChapterSummary`). Add an exam filter for **BCS** tags next to MAT/DAT, because GK is mostly BCS-tagged. Check the setup-screen filter code in `app.js`.
- Remove the GK placeholder `.gitkeep`. Delete or keep the 26 hand-made sample questions for the other subjects (keep them; they are untouched).
- README: a new "Corpus workflow (Claude, no API)" section with the phase commands.

## Critical files
- New: `pipeline/crop_columns.py`, `pipeline/02b_build_facts.py`, `pipeline/verify_facts.py`, `pipeline/verify_mcqs.py`, `pipeline/prompts/claude_extract_gk.md`, `pipeline/prompts/claude_mcq_gk.md`
- Modify: `pipeline/facts_builder.py` (slugify for the GK parts, `pen_note`/`uncertain` passthrough), `app/schemas.py`, `app/static/app.js`, `README.md`, `IMPLEMENTATION_PLAN.md`, `requirements.txt`
- Reuse: `pipeline/01_render_pages.py`, `facts_builder.build_subject` / `parse_exam_tags` / `row_to_text`, `pipeline/04_validate_and_index.py`, `app/main.py` `build_catalog_from_disk`
- Data: `raw_facts/gk/*.json`, `data/gk/*.json`, `data/catalog.json`

## Verification (end-to-end)
1. `verify_facts.py` shows 0 numbering gaps, and every second-reader diff is resolved.
2. `verify_mcqs.py` shows 100% coverage of eligible facts, 0 answer-key failures, and a balanced a/b/c/d split.
3. `04_validate_and_index.py` passes; `catalog.json` lists the GK chapters with counts.
4. `uvicorn app.main:app --reload` → open GK → check one বাংলাদেশ chapter and one আন্তর্জাতিক chapter in Practice mode (solution shows source fact and page) and in Test mode (timer, scoring, review filters, BCS filter).
5. Hand the user a list of the flagged facts (`pen_note` / `uncertain`) to decide.

## Order and checkpoints
Phase 0 → Phase 1 pilot (pages 2–4 only, checked by the user) → the full Phase 1 → Phase 2 (user checkpoint) → Phase 3 pilot (chapter 1) → the full Phase 3 → Phase 4.
