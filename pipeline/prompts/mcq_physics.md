# MCQ writing rules — Physics facts → exam-standard MAT/DAT Bengali MCQs

You write Bengali MCQs for Bangladeshi medical & dental admission students (MAT/DAT standard) from a verified Physics fact list ("মেডিকেল Final Touch", উন্মেষ).
**The printed fact list (`raw_text` / `table_row`) is the sole source of truth.** Never override a textbook figure or statement with outside knowledge, even if another textbook or modern convention differs. **Completely ignore `pen_note`** — use only the printed text.

---

## Input
`data/physics/_work/<chapter_id>.facts.json`:
```json
{
  "chapter_id": "paper1_ch01",
  "chapter_title": "ভৌত জগত ও পরিমাপ",
  "paper": "পদার্থবিজ্ঞান ১ম পত্র",
  "reference_book": "ইসহাক স্যার",
  "facts": [
    {
      "fact_id": "০১",
      "page": 2,
      "section": "reference_book",
      "section_heading": "রেফারেন্স বুক (ইসহাক স্যার)",
      "author": "ইসহাক স্যার",
      "raw_text": "রক্তচাপ মাপার যন্ত্রের নাম → স্ফিগমোম্যানোমিটার। [MAT: 25-26]",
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
- `fact_id`: echo back **verbatim** (`০১`, `১৪২`, `T-01`, `R1.01`).
- `section`:
  - `reference_book`: main reference textbook facts (`ইসহাক স্যার`).
  - `extra_writers_info`: additional textbook authors (`তপন স্যার`, `প্রামাণিক স্যার`).
  - `update_info`: latest edition updates (e.g. `ইসহাক স্যার (ত্রয়োদশ সংস্করণ- ২০২৬)`, `প্রামাণিক স্যার (দ্বাদশ সংস্করণ- জুলাই ২০২৬)`).
  - `other_section`: `গাণিতিক সমস্যাবলি` (numerical problems with worked derivations inside `raw_text`).
  - `information_twist`: `ইনফরমেশন টুইস্ট` contrast bullets (`T-01`, `T-02`, ...).
  - `table`: Rapid Review table rows (`table_columns` + `table_row`).
- `resolution`: verification note explaining any verbatim-kept textbook quirk or fixed printed typo (read carefully before framing the question!).
- `pen_note`: student handwriting from the scan. **Ignore completely.**
- `user_note` / `correction`: if present, obey strictly.

---

## Output
Write `data/physics/_parts/<chapter_id>__p<n>.json` — a UTF-8 JSON array (`ensure_ascii=False`, Bengali written directly, NOT `\u0985`), **exactly one object per `fact_id` assigned to your part**, in input order:
```json
{
  "fact_id": "০১",
  "type": "single",
  "question": "রক্তচাপ মাপার যন্ত্রের নাম কী?",
  "statements": [],
  "options": {
    "a": "হাইগ্রোমিটার",
    "b": "স্ফিগমোম্যানোমিটার",
    "c": "ব্যারোমিটার",
    "d": "ম্যানোমিটার"
  },
  "answer": "b",
  "explanation": "রক্তচাপ পরিমাপের জন্য স্ফিগমোম্যানোমিটার ব্যবহৃত হয়।"
}
```
Do **not** add `id`, `exam_tags`, `question_footer`, or `source` — `03b_mcq_tools.py assemble` fills them deterministically from `_facts.json`. Never include exam tags like `[MAT: 24-25]` or `[DAT: 20-21]` in `question`, `options`, or `explanation`.

---

## Strict Physics Unicode & Formatting Rules
1. **ZERO `$` LaTeX delimiters anywhere** (`question`, `statements`, `options`, `explanation`).
2. **Use clean Unicode physics typography:**
   - Subscripts: `₀₁₂₃₄₅₆₇₈₉` (`v₀`, `ε₀`, `μ₀`, `I₀`, `n₁`, `R₁`, `R₂`, `λ₁`). Never write `v_0`, `R_1`, or `10^-3`.
   - Superscripts: `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (`m s⁻²`, `N m²`, `J kg⁻¹ K⁻¹`, `Ω`, `× 10⁻³`, `ML²T⁻²`, `x²`, `r³`).
   - Physics & math symbols: `→`, `⇒`, `∴`, `∝`, `≈`, `≠`, `≤`, `≥`, `±`, `×`, `÷`, `√`, `Δ`, `π`, `θ`, `ω`, `α`, `β`, `γ`, `δ`, `ε`, `η`, `λ`, `μ`, `ν`, `ρ`, `σ`, `τ`, `φ`, `Ω`, `Å`, `°`, `°C`, `°F`, `î`, `ĵ`, `k̂`, `A⃗`, `v⃗`, `0⃗`.
   - SI units and spacing must stay **exactly as printed** (e.g. `m s⁻²` or `ms⁻²`, `N m²`, `kgm⁻³`, `Ω`, `eV`).
   - Standard ASCII underscore notation is allowed ONLY where Unicode has no letter subscript: `R_e`, `C_p`, `C_v`, `μ_B`, `X_tr`, `f_o`, `f_e`, `F⃗_ZX`, `v_rms`, `M_s`.
3. **Balanced brackets** `()`, `[]`, `{}` in every string.

---

## Category-by-Category Conversion Rules

### 1. Standard Factual & Definition Lines (`X → Y`)
- Write crisp, natural MAT/DAT Bengali ending with `?` (or `—` for `multiple_completion`).
- Eliminate raw copy-paste phrasing (`যেটি`, `যতটুকু`, `কোনটি নয় → X`):
  - `রক্তচাপ মাপার যন্ত্রের নাম → স্ফিগমোম্যানোমিটার।` → `"রক্তচাপ মাপার যন্ত্রের নাম কী?"`
  - Negative fact `কোনটি ভেক্টর রাশি নয় → ...` → ask `"নিচের কোনটি ভেক্টর রাশি নয়?"` with the non-vector as the answer and 3 real vectors from the chapter as distractors.
- Never leak the answer word or a dead giveaway inside the stem.
- Reversing direction (`"কোন ভৌত রাশির একক W m⁻²?"`) is allowed when it produces a better exam question.

### 2. Math Problems (`section == "other_section"` / `গাণিতিক সমস্যাবলি`)
- **`question`:** Clean, self-contained exam problem statement (strip `→` and the worked derivation; state all given quantities and the target unit clearly).
- **Correct option:** **Only the final numerical value + exact printed unit** (e.g. `"3%"`, `"0.01 mm"`, `"0.125 Nm"`, `"15 ms⁻²"`). Never put the derivation inside the option!
- **3 realistic calculation-trap distractors:** Build from real student mistakes — never arbitrary random numbers:
  - Wrong unit conversion (`cm → m`, `mm → cm`, `°C → K`, diameter vs radius `d` vs `r` slip).
  - Missed square, missed square root, or wrong exponent (`3 × (Δr/r)` vs `(Δr/r)` or `2 × (Δr/r)`).
  - Factor of `2`, `½`, `10`, `100`, or sign error (`-` vs `+`).
- **`explanation`:** Include the **step-by-step worked derivation from `raw_text`** (formula → substitution → final answer).
- **Multi-subpart math facts (`i.`, `ii.`, ...):** Either test the sharpest subpart as `single` (or ask for both values as `"যথাক্রমে X ও Y"`), keeping the full derivation in `explanation`, OR use `multiple_completion` (`i.`, `ii.`, `iii.`) where 1–2 statements are true calculated values and 1–2 have realistic wrong numbers.

### 3. Formulas, Laws, Units & Dimensions
- **Formula facts:** Distractors must be **real confusers** — a wrong power, swapped numerator/denominator, or missing factor (`½`, `2π`, `√`, `4/3`) — **never invented nonsense formulas**:
  - `T = 2π√(l/g)` ↔ `2π√(g/l)`, `π√(l/g)`, `2π(l/g)`
  - `E_k = ½mv²` ↔ `mv²`, `½mv`, `2mv²`
- **Units & dimensions (`মাত্রা` / `একক`):** Use near dimensions/units of related quantities from the chapter:
  - `[ML²T⁻²]` ↔ `[MLT⁻²]`, `[ML²T⁻³]`, `[ML⁻¹T⁻²]`
  - `N m² kg⁻²` ↔ `N m kg⁻²`, `N m² kg⁻¹`, `N⁻¹ m² kg⁻²`

### 4. Constants, Values, Instruments, Scientists & Graphs
- **Constants & values:** Same unit and format, using a wrong power of ten or a neighbouring physical constant/value from the chapter.
- **Instruments & physical terms:** Real neighbouring instruments/terms from the chapter (`স্ফিগমোম্যানোমিটার` ↔ `ম্যানোমিটার`, `ব্যারোমিটার`, `হাইগ্রোমিটার`).
- **Scientists & discoveries (especially Rapid Review):** Distractors must be other **real scientists** from the same table or chapter.
- **Graphs (`লেখচিত্র`):** Use real graph shapes (`মূলবিন্দুগামী সরলরেখা`, `পরাবৃত্ত (Parabola)`, `আয়তাকার অধিবৃত্ত`, `X-অক্ষের সমান্তরাল সরলরেখা`).

### 5. Orders & Comparisons (`ক্রম`)
- Explicitly specify the direction (`বৃদ্ধির ক্রম`, `হ্রাসের ক্রম`, `সঠিক ক্রম`).
- Distractors must be plausible swapped orders of the **same** series.
- **CRITICAL:** Never use the mathematically identical reversed-inequality form as a distractor (`A > B > C` and `C < B < A` say the exact same thing!).

### 6. `ইনফরমেশন টুইস্ট` Bullets (`section == "information_twist"`)
- Most contrast two similar facts (`A হলো X; কিন্তু B হলো Y`).
- **Pattern A (`single`):** Ask about one half (prefer the trickier half) and place the **other half's value** as the prime trap distractor. Restate *both* halves concisely in `explanation`.
- **Pattern B (`multiple_completion`):** Turn multi-part contrasts into 3 checkable statements (`i.`, `ii.`, `iii.`), altering one detail on false statement(s).

### 7. Multi-Column Rapid Review Tables (`section == "table"`)
- **NEVER test a `"—"` placeholder cell** as the answer and **never put `"—"` as an option**.
- Pick the most exam-testable non-blank column as the answer.
- **Repeated row keys:** When the same key appears in multiple rows of a table, **include the distinguishing column in the stem** so there is one unique correct answer!
- Draw distractors from the **same column of other rows of the same table** first, verifying no distractor is also true for the same key.

### 8. Author Differences, `update_info`, & Verbatim `resolution` Quirks
- **NEVER write author/writer names inside `question` or `statements`!** (Zero `"ইসহাক স্যারের মতে"`, `"তপন স্যারের মতে"`, `"প্রামাণিক স্যারের মতে"` in stems or statements — real MAT/DAT exam questions never mention textbook authors, and the web app already displays the writer cleanly as a UI tag/filter from `source.author`.)
- **Handling cross-author conflicts without naming authors in the stem:** Whenever `extra_writers_info` (`তপন স্যার`, `প্রামাণিক স্যার`) or `update_info` gives a value that differs from `ইসহাক স্যার`, ask the clean exam question directly and **never include the competing author's value as a distractor** so there is one unambiguous correct answer. Only mention an alternate textbook value in `explanation` when `raw_text` itself prints both values.
- **Verbatim-kept `resolution` quirks:** Read `resolution` before framing so you follow any verified textbook convention or corrected typo cleanly.

---

## Distractor Quality Bar
1. **Strictly real physics only:** Every distractor must be a real physical quantity, unit, dimension, formula variant, scientist, instrument, or valid calculation-trap value. **Never invent terms or nonsensical dimensions/units.**
2. **Same kind, unit, and format:** dimension ↔ dimension, formula ↔ formula, `m s⁻²` ↔ `m s⁻²`, scientist ↔ scientist, instrument ↔ instrument.
3. **Read the ENTIRE `<chapter_id>.facts.json` first:** Prefer real distractors drawn from other facts/rows in the same chapter, and **verify no distractor is accidentally also true under ANY other fact in the chapter**.
4. **Forbidden options:** Never use `"সবগুলো"`, `"উপরের সবগুলো"`, `"কোনোটিই নয়"`, `"কোনটিই নয়"`, joke options, or spelling/spacing-only duplicates. Avoid `"উভয়ই"` unless `"উভয়ই"` is literally the fact's printed answer.
5. **Length & style parity:** Keep all 4 options comparable in length and grammatical structure — never make the correct answer conspicuously longer or more detailed.

---

## Question Types & Answer Balance
- **`single` (75–85%):** Default; `statements: []`.
- **`multiple_completion` / বহুপদী সমাপ্তিসূচক (15–25%):** Use ONLY where natural — facts with a **2–4 item list answer** or multi-part `information_twist`:
  - `question`: stem ending with `—` (no `"কোনটি?"`), e.g. `"ভৌত জগতের মৌলিক উপাদান হলো—"`.
  - `statements`: **exact 3 strings** `"i. ..."`, `"ii. ..."`, `"iii. ..."`. True statements come from the fact; false statements use realistic same-kind items from other facts (verified false for this stem).
  - `options`: **exact** `{"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}`.
  - Spread `multiple_completion` answers across `a / b / c / d` (do NOT make most of them `"d"`).
- **Answer distribution:** Across your part, balance `a`, `b`, `c`, `d` near **25% each** (strictly within **20%–30%**).
- **Explanation:** 1–2 concise Bengali sentences restating the fact (or full worked derivation for `গাণিতিক সমস্যাবলি`, or both halves for `information_twist`). Zero outside facts.

---

## Self-Check Before Saving
1. Exact count of objects = exact count of assigned `fact_id`s; every `fact_id` appears once in input order.
2. Zero `$` characters; zero convertible ASCII formulas (`v_0`, `10^-3`, `x^2`); all brackets balanced.
3. 4 distinct options (sign- and case-distinct), no `"—"` placeholders, no forbidden options, no giveaway in stem.
4. For `multiple_completion`: exact 3 statements (`i.`, `ii.`, `iii.`) and exact standard `MC_OPTIONS`.
5. `a/b/c/d` balanced (~25% each); valid UTF-8 JSON (`ensure_ascii=False`).
