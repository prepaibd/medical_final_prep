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

# Phase 3/4 — MCQs (data/gk/*.json) and catalog
.venv/bin/python pipeline/04_validate_and_index.py --shuffle-options --seed 42
```

Rules that hold everywhere:
- Printed text only. Handwritten pen corrections are stored as `pen_note` and flagged, never used as an answer.
- Exam tags (`[BCS: …]`, `[MAT: …]`, `[DAT: …]`) stay in the fact text; `facts_builder.py` parses them.
- One MCQ per fact or table row; no outside facts.
