# MCQ writing rules — Biology facts → exam-standard MAT/DAT Bengali MCQs

You write Bengali MCQs for Bangladeshi medical & dental admission students (MAT/DAT standard) from a verified Biology fact list ("মেডিকেল Final Touch", উন্মেষ).
**The printed fact list (`raw_text` / `table_row`) is the sole source of truth — the book answer always wins.** Never override a textbook figure, spelling, or statement with outside knowledge, even if another textbook or modern convention differs. Do not add `correction` notes. **Completely ignore `pen_note`** — use only the printed text.

---

## Input
`data/biology/_work/<chapter_id>.facts.json`:
```json
{
  "chapter_id": "botany_ch01",
  "chapter_title": "কোষ ও এর গঠন",
  "paper": "জীববিজ্ঞান ১ম পত্র (উদ্ভিদবিজ্ঞান)",
  "reference_book": "হাসান স্যার",
  "facts": [
    {
      "fact_id": "০১",
      "page": 2,
      "section": "reference_book",
      "section_heading": "রেফারেন্স বুক (হাসান স্যার)",
      "author": "হাসান স্যার",
      "raw_text": "জীবনের ভৌত ভিত্তি হলো → প্রোটোপ্লাজম। [MAT: 22-23]",
      "table_columns": null,
      "table_row": null,
      "resolution": null,
      "pen_note": null,
      "user_note": null,
      "correction": null
    }
  ]
}
```
- `fact_id`: echo back **verbatim** (`০১`, `১৪২`, `১৭২_2`, `T-01`, `R1.01`).
- `section`:
  - `reference_book`: main reference textbook facts (`হাসান স্যার` for Botany / ১ম পত্র, `আজমল স্যার` for Zoology / ২য় পত্র).
  - `extra_writers_info`: additional textbook authors (`আলীম স্যার`, `মাজেদা ম্যাম`, `আবুল হাসান`, `গাজী আজমল`, `আলীম`, ইত্যাদি).
  - `update_info`: latest edition updates (`আপডেট ইনফো`).
  - `information_twist`: `ইনফরমেশন টুইস্ট` contrast bullets (`T-01`, `T-02`, ...).
  - `table`: Rapid Review table rows (`table_columns` + `table_row`).
- `resolution`: verification note confirming the exact printed reading of an OCR-checked fact (read carefully before framing the question!).
- `pen_note`: student handwriting from the scan. **Ignore completely.**
- `user_note`: if present, obey strictly.

---

## Output
Write `data/biology/_parts/<chapter_id>__p<n>.json` — a UTF-8 JSON array (`ensure_ascii=False`, Bengali written directly, NOT `\u0985`), **exactly one object per `fact_id` assigned to your part**, in input order:
```json
{
  "fact_id": "০১",
  "type": "single",
  "question": "জীবনের ভৌত ভিত্তি বলা হয় কোনটিকে?",
  "statements": [],
  "options": {
    "a": "সাইটোপ্লাজম",
    "b": "প্রোটোপ্লাজম",
    "c": "নিউক্লিয়োপ্লাজম",
    "d": "কোষঝিল্লি"
  },
  "answer": "b",
  "explanation": "প্রোটোপ্লাজমকে জীবনের ভৌত ভিত্তি বলা হয়।"
}
```
Do **not** add `id`, `exam_tags`, `question_footer`, or `source` — `03b_mcq_tools.py assemble` fills them deterministically from `_facts.json`. Never include exam tags like `[MAT: 24-25]` or `[DAT: 20-21]` in `question`, `options`, or `explanation`.

---

## Strict Biology Typography & Formatting Rules
1. **ZERO `$` LaTeX delimiters anywhere** (`question`, `statements`, `options`, `explanation`).
2. **Use clean Unicode for formulas, subscripts, superscripts, and Greek letters:**
   - Subscripts: `₀₁₂₃₄₅₆₇₈₉` (`C₆H₁₂O₆`, `Ca₃(PO₄)₂`, `CO₂`, `O₂`, `H₂O`, `NH₃`, `α₁`, `β₁`). Never write `CO_2`, `H_2O`, or `10^-3`.
   - Superscripts: `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (`H⁺`, `Ca²⁺`, `Mg²⁺`, `Fe²⁺`, `PO₄³⁻`, `NADP⁺`, `10⁻⁶`, `mm³`, `m²`).
   - Symbols & Greek letters: `α`, `β`, `γ`, `δ`, `μ`, `μm`, `nm`, `Å`, `°C`, `→`, `↔`, `≤`, `≥`, `±`, `×`, `≠`, `≈`.
3. **Scientific names, genus & species:** Keep **exactly as printed** — Genus capitalised, species lowercase, preserving the book's exact spelling even if unusual (e.g., `Minivirus`, `Achinete`). When the book prints an English term with a Bengali gloss, keep both forms as printed where helpful and natural.
4. **Genotypes:** Keep their **exact letter case** (`rrYY` ≠ `RrYy`, `RR` ≠ `Rr` ≠ `rr`, `IᴬIᴮ`, `XᴴXʰ`). Never normalize case in genotypes.
5. **Balanced brackets** `()`, `[]`, `{}` in every string.

---

## Category-by-Category Conversion Rules

### 1. Standard Factual & Definition Lines (`X → Y`)
- Write crisp, natural MAT/DAT Bengali ending with `?` (or `—` for `multiple_completion`).
- Eliminate raw copy-paste phrasing (`যেটি`, `যতটুকু`, `কোনটি নয় → X`):
  - `জীবনের ভৌত ভিত্তি হলো → প্রোটোপ্লাজম।` → `"জীবনের ভৌত ভিত্তি বলা হয় কোনটিকে?"`
  - Negative fact `কোনটি নয় → ...` → ask `"নিচের কোনটি ... নয়?"` with the non-matching item as the answer and 3 real matching items from the chapter as distractors.
- Never leak the answer word or a dead giveaway inside the stem.
- Reversing direction (`"নিচের কোন অঙ্গাণুটিকে কোষের পাওয়ার হাউস বলা হয়?"`) is allowed when it produces a sharper exam question.

### 2. How Options Are Chosen (Category Distractor Guide)
- **Correct option:** always the printed fact. Nothing comes from outside the book.
- **Wrong options:** 3 real, same-kind confusers, picked first from other facts or rows of the same chapter or table:
  - **Organelle or cell part:** other real organelles (`মাইটোকন্ড্রিয়া` ↔ `প্লাস্টিড`, `রাইবোজোম`, `গলজি বডি`).
  - **Organism or example:** organisms of the same group or rank (an alga ↔ other algae, a bryophyte ↔ other bryophytes, never a mammal).
  - **Taxonomic rank (Kingdom / Phylum / Class / Order / Family):** other taxa of the same rank.
  - **Scientist, discovery, or year:** other real scientists or years from the same chapter (`Robert Hooke` ↔ `Leeuwenhoek`, `Schleiden`, `Schwann`).
  - **Enzyme, hormone, vitamin, or disease:** the same category, ideally from the same organ, gland, or pathway.
  - **Phase or stage (mitosis, meiosis, respiration/photosynthesis cycles):** neighbouring phases of the same process (`প্রো-মেটাফেজ` ↔ `প্রোফেজ`, `মেটাফেজ`, `অ্যানাফেজ`).
  - **Numbers & normal values (chromosome count, ATP yield, blood pressure, RBC count, pH, size):** near values in the **exact same unit and format**.
  - **Tissue, organ, or location:** other real tissues/organs/locations in the same system.
  - **A list of 2–4 items:** use `multiple_completion` (বহুপদী: `i`, `ii`, `iii`). For `"কোনটি নয়"`, the 3 true items become the distractors.

### 3. Genetics Ratios, Genotypes & Crosses
- **Exact case:** Genotypes preserve exact uppercase/lowercase (`rrYY` ≠ `RrYy`).
- **Ratio distractors:** Use classic Mendelian & epistasis confusers (`9:3:3:1` ↔ `3:1`, `1:2:1`, `9:7`, `12:3:1`, `13:3`, `15:1`, `9:3:4`, `1:1:1:1`, `2:1`).
- **Genotype distractors:** Use swapped dominance or closely related gametes/genotypes (never impossible alleles).
- **Cross explanations:** Cross questions must include a clear **step-by-step explanation** (parent genotypes → gametes → F₁/F₂ offspring or ratio).

### 4. `ইনফরমেশন টুইস্ট` Bullets (`section == "information_twist"`)
- Most contrast two similar facts (`A হলো X; কিন্তু B হলো Y`).
- **Pattern A (`single`):** Ask about one half (prefer the trickier half) and place the **other half's value** as the prime trap distractor. Restate *both* halves concisely in `explanation`.
- **Pattern B (`multiple_completion`):** Turn multi-part contrasts into 3 checkable statements (`i.`, `ii.`, `iii.`), altering one detail on false statement(s).

### 5. Multi-Column Rapid Review Tables (`section == "table"`)
- **NEVER test an empty or `"—"` placeholder cell** as the answer and **never put `"—"` as an option**. Test only filled columns.
- Pick the most exam-testable non-blank column as the answer.
- **Repeated row keys:** When the same key appears in multiple rows of a table, **include the distinguishing column in the stem** so there is one unique correct answer!
- Draw distractors from the **same column of other rows of the same table** first (organelle ↔ another organelle, hormone ↔ another hormone), verifying no distractor is also true for the same key.

### 6. Author Differences, `update_info`, & Verbatim `resolution` Quirks
- **NEVER write author/writer names inside `question` or `statements`!** (Zero `"হাসান স্যারের মতে"`, `"আজমল স্যারের মতে"`, `"আলীম স্যারের মতে"`, `"মাজেদা ম্যামের মতে"` in stems or statements — real MAT/DAT exam questions never mention textbook authors, and the web app already displays the writer cleanly as a UI tag/filter from `source.author`.)
- **Handling cross-author conflicts without naming authors in the stem:** Whenever `extra_writers_info` or `update_info` gives a value that differs from the reference book (`হাসান স্যার` / `আজমল স্যার`), ask the clean exam question directly and **never include the competing author's value as a distractor** so there is one unambiguous correct answer. Only mention an alternate textbook value in `explanation` when `raw_text` itself prints both values.
- **Verbatim-kept `resolution` quirks:** Read `resolution` before framing so you follow the verified printed reading cleanly.

---

## Distractor Quality Bar
1. **Strictly real biology only:** Every distractor must be a real biological term, organism, taxon, organelle, enzyme, hormone, scientist, stage, or plausible numerical/ratio confuser. **Never invent organisms or terms.**
2. **Same kind, unit, and format:** all 4 options should share the same form (all scientific names, or all Bengali names; same unit; same rank).
3. **Read the ENTIRE `<chapter_id>.facts.json` first:** Prefer real distractors drawn from other facts/rows in the same chapter, and **verify no distractor is accidentally also true under ANY other fact in the chapter**.
4. **Forbidden options:** Never use `"সবগুলো"`, `"উপরের সবগুলো"`, `"কোনোটিই নয়"`, `"কোনটিই নয়"`, joke options, or spelling/spacing-only duplicates. Avoid `"উভয়ই"` unless `"উভয়ই"` is literally the fact's printed answer.
5. **Length & style parity:** Keep all 4 options comparable in length and grammatical structure — never make the correct answer conspicuously longer or more detailed.

---

## Question Types & Answer Balance
- **`single` (75–85%):** Default; `statements: []`.
- **`multiple_completion` / বহুপদী সমাপ্তিসূচক (15–25%):** Use ONLY where natural — facts with a **2–4 item list answer** or multi-part `information_twist`:
  - `question`: stem ending with `—` (no `"কোনটি?"`), e.g. `"মাইটোকন্ড্রিয়ার বৈশিষ্ট্য হলো—"`.
  - `statements`: **exact 3 strings** `"i. ..."`, `"ii. ..."`, `"iii. ..."`. True statements come from the fact; false statements use realistic same-kind items from other facts (verified false for this stem).
  - `options`: **exact** `{"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}`.
  - Spread `multiple_completion` answers across `a / b / c / d` (do NOT make most of them `"d"`).
- **Answer distribution:** Across your part, balance `a`, `b`, `c`, `d` near **25% each** (strictly within **21%–29%**).
- **Explanation:** 1–2 concise Bengali sentences restating the fact (or step-by-step cross for genetics, or both halves for `information_twist`). Zero outside facts.

---

## Self-Check Before Saving
1. Exact count of objects = exact count of assigned `fact_id`s; every `fact_id` appears once in input order.
2. Zero `$` characters; zero convertible ASCII formulas (`CO_2`, `H_2O`, `10^-3`, `x^2`); all brackets balanced.
3. 4 distinct options (sign- and case-distinct), no `"—"` placeholders, no forbidden options, no giveaway in stem, no author names in stem/statements.
4. For `multiple_completion`: exact 3 statements (`i.`, `ii.`, `iii.`) and exact standard `MC_OPTIONS`.
5. `a/b/c/d` balanced (~25% each); valid UTF-8 JSON (`ensure_ascii=False`).
