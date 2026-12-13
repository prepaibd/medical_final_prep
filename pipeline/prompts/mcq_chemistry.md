# MCQ writing rules — Chemistry facts → exam-standard MAT/DAT Bengali MCQs

You write Bengali MCQs for Bangladeshi medical & dental admission students (MAT/DAT standard) from a verified Chemistry fact list ("মেডিকেল Final Touch", উন্মেষ).
**The printed fact list (`raw_text` / `table_row`) is the sole source of truth.** Never override a textbook figure or statement with outside knowledge, even if modern IUPAC or another textbook differs. **Completely ignore `pen_note`** — use only the printed text.

---

## Input
`data/chemistry/_work/<chapter_id>.facts.json`:
```json
{
  "chapter_id": "paper1_ch01",
  "chapter_title": "ল্যাবরেটরির নিরাপদ ব্যবহার",
  "paper": "রসায়ন ১ম পত্র",
  "reference_book": "হাজারী স্যার",
  "facts": [
    {
      "fact_id": "০১",
      "page": 2,
      "section": "reference_book",
      "section_heading": "রেফারেন্স বুক (হাজারী স্যার)",
      "author": "হাজারী স্যার",
      "raw_text": "ক্রোমিক এসিড মিশ্রণ → গাঢ় H₂SO₄ + K₂Cr₂O₇. [DAT: 23-24]",
      "table_columns": null,
      "table_row": null,
      "resolution": null,
      "pen_note": null,
      "user_note": null
    }
  ]
}
```
- `fact_id`: echo back **verbatim** (`০১`, `১৪৯`, `T-01`, `R1.01`).
- `section`:
  - `reference_book`: main reference textbook facts (`হাজারী স্যার`).
  - `extra_writers_info`: additional textbook authors (`কবীর স্যার`, `গুহ স্যার`, `লিংকন স্যার`).
  - `update_info`: latest edition updates (e.g. `হাজারী স্যার (পরিমার্জিত একাদশ সংস্করণ- ২০২৬)`).
  - `other_section`: `গাণিতিক সমস্যাবলি` (numerical problems with worked derivations inside `raw_text`).
  - `information_twist`: `ইনফরমেশন টুইস্ট` contrast bullets (`T-01`, `T-02`, ...).
  - `table`: Rapid Review table rows (`table_columns` + `table_row`).
- `resolution`: verification note explaining any verbatim-kept textbook quirk (read carefully before framing the question!).
- `pen_note`: student handwriting from the scan. **Ignore completely.**
- `user_note`: if present, obey strictly.

---

## Output
Write `data/chemistry/_parts/<chapter_id>__<part>.json` — a UTF-8 JSON array (`ensure_ascii=False`, Bengali written directly, NOT `\u0985`), **exactly one object per `fact_id` assigned to your part**, in input order:
```json
{
  "fact_id": "০১",
  "type": "single",
  "question": "ক্রোমিক এসিড মিশ্রণ নিচের কোনটি?",
  "statements": [],
  "options": {
    "a": "গাঢ় HNO₃ + গাঢ় HCl",
    "b": "গাঢ় H₂SO₄ + K₂Cr₂O₇",
    "c": "গাঢ় H₂SO₄ + KMnO₄",
    "d": "গাঢ় HCl + K₂Cr₂O₇"
  },
  "answer": "b",
  "explanation": "গাঢ় H₂SO₄ ও K₂Cr₂O₇-এর মিশ্রণকে ক্রোমিক এসিড মিশ্রণ বলা হয়।"
}
```
Do **not** add `id`, `exam_tags`, `question_footer`, or `source` — `03b_mcq_tools.py assemble` fills them deterministically from `_facts.json`. Never include exam tags like `[MAT: 23-24]` or `[DAT: 19-20]` in `question`, `options`, or `explanation`.

---

## Strict Chemistry Unicode & Formatting Rules
1. **ZERO `$` LaTeX delimiters anywhere** (`question`, `statements`, `options`, `explanation`).
2. **Use clean Unicode chemistry typography:**
   - Subscripts: `₀₁₂₃₄₅₆₇₈₉` (`H₂SO₄`, `K₂Cr₂O₇`, `K₄[Fe(CN)₆]`, `Na₂S₂O₃·5H₂O`, `Ca(HCO₃)₂`, `C₆H₅NH₂`). Never write `H_2SO_4` or `10^-3`.
   - Superscripts & ionic charges: `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (`Fe²⁺`, `Fe³⁺`, `SO₄²⁻`, `Cr₂O₇²⁻`, `10⁻¹⁴`, `mol⁻¹`, `L⁻¹`, `s⁻¹`, `cm³`, `sp³`, `d²sp³`).
   - Reaction & chemistry symbols: `→`, `⇌`, `↑`, `↓`, `Δ`, `hν`, `–`, `=`, `≡`, `°C`, `Å`, `±`, `×`, `÷`, `√`, `α`, `β`, `γ`, `λ`, `ν`, `σ`, `π`, `ΔH`, `ΔG`, `E°`.
   - Standard ASCII underscore notation is allowed ONLY where Unicode has no letter subscript: `K_p`, `K_c`, `K_a`, `K_b`, `K_w`, `K_sp`, `pK_a`, `pK_b`, `E°_cell`, `C_rms`, `S_N1`, `S_N2`, `X_CO₂`.
3. **Balanced brackets** `()`, `[]`, `{}` in every string.

---

## Category-by-Category Conversion Rules

### 1. Standard Factual & Definition Lines (`X → Y`)
- Write crisp, natural MAT/DAT Bengali ending with `?` (or `—` for `multiple_completion`).
- Eliminate raw copy-paste phrasing (`যেটি`, `যতটুকু`, `কোনটি নয় → X`):
  - `কাচের পাত্রকে ক্ষয় করে → HF।` → `"নিচের কোন এসিডটি কাচের পাত্রকে ক্ষয় করে?"`
  - Negative fact `কোনটি ফসফরাসের আকরিক নয় → ফেলস্পার (আকরিক: ফ্লোর অ্যাপাটাইট, ক্লোর অ্যাপাটাইট, ফসফোরাইট)` → `"নিচের কোনটি ফসফরাসের আকরিক নয়?"` with `ফেলস্পার` as the answer and the 3 real ores as distractors.
- Never leak the answer word or a dead giveaway inside the stem.
- Reversing direction (`"Y কোনটির উদাহরণ/বৈশিষ্ট্য?"`) is allowed when it produces a better exam question.

### 2. Math Problems (`section == "other_section"` / `গাণিতিক সমস্যাবলি`)
- **`question`:** Clean, self-contained exam problem statement (strip `→` and the worked derivation; state all given quantities and the target unit clearly).
- **Correct option:** **Only the final numerical value + exact unit** (e.g. `"2.65 g"`, `"0.10 M"`, `"1250 cm³"`, `"7.36 ppm"`, `"108 S⁵"`). Never put the derivation inside the option!
- **3 realistic calculation-trap distractors:** Build from real student mistakes — never arbitrary random numbers:
  - Factor of 2 / 10 / 1000 errors (`2.65 g` ↔ `26.5 g`, `5.30 g`, `1.325 g` or `0.265 g`).
  - Wrong molar mass or equivalent factor (`n = 1` vs `n = 2`), missing `+273` (`°C → K`), inverted formula (`V₁/V₂`), or `pOH` instead of `pH` (`1.7` vs `12.3`).
  - Wrong solubility-product exponent (`108 S⁵` ↔ `27 S⁴`, `4 S³`, `16 S⁵`).
- **`explanation`:** Include the **step-by-step worked derivation from `raw_text`** (formula → substitution → final answer).
- **Multi-subpart math facts (`i.`, `ii.`, ...):** Either test the sharpest subpart as `single` (or ask for both values as `"যথাক্রমে X ও Y"`), keeping the full derivation in `explanation`, OR use `multiple_completion` (`i.`, `ii.`, `iii.`) where 1–2 statements are true calculated values and 1–2 have realistic wrong numbers.

### 3. Chemical Reactions, Reagents, Catalysts & Products
- Ask for the product, reagent, catalyst/condition, or named reaction matching the fact's `→` target.
- Keep reaction conditions clean (`গাঢ় H₂SO₄, 170°C`, `অ্যালকোহলীয় KOH`, `শুষ্ক ইথার`).
- Use closely confused **real** chemistry reagents/products as distractors:
  - `Zn-Hg / গাঢ় HCl` ↔ `NH₂NH₂ / KOH` ↔ `H₂ + Pd / BaSO₄` ↔ `LiAlH₄`
  - `Cu₂Cl₂ / HCl` ↔ `Cu চূর্ণ / HCl` ↔ `অনাদ্র AlCl₃`
  - `জলীয় KOH` ↔ `অ্যালকোহলীয় KOH`; `গাঢ় HNO₃ + গাঢ় HCl` ↔ `গাঢ় H₂SO₄ + K₂Cr₂O₇`.

### 4. Orders & Periodic / Organic / Electrochemical Trends (`ক্রম`)
- Explicitly specify the direction (`বৃদ্ধির ক্রম`, `হ্রাসের ক্রম`, `সঠিক ক্রম`).
- Distractors must be plausible swapped orders of the **same** chemical series (e.g., `3° > 2° > 1°` ↔ `1° > 2° > 3°`, `2° > 3° > 1°`, `3° > 1° > 2°`).
- **CRITICAL:** Never use the mathematically identical reversed-inequality form as a distractor (`A > B > C` and `C < B < A` say the exact same thing!).

### 5. Organic IUPAC Names, Functional Groups, Isomers & Tests (`শনাক্তকারী` / `পার্থক্যকারী পরীক্ষা`)
- Use real isomers/homologs/functional groups and classic MAT precipitate/color traps (`সাদা`, `হালকা হলুদ`, `গাঢ় হলুদ`, `লালচে বাদামি`, `গাঢ় নীল`, `লালচে বেগুনি`) or classic reagents (`টলেন বিকারক`, `ফেলিং দ্রবণ`, `লুকাস বিকারক`, `২,৪-DNPH`, `নেসলার বিকারক`, `বেয়ার পরীক্ষা`).

### 6. `ইনফরমেশন টুইস্ট` Bullets (`section == "information_twist"`)
- Most contrast two similar facts (`A হলো X; কিন্তু B হলো Y`).
- **Pattern A (`single`):** Ask about one half (prefer the trickier half) and place the **other half's value** as the prime trap distractor. Restate *both* halves concisely in `explanation`.
- **Pattern B (`multiple_completion`):** Turn multi-part contrasts into 3 checkable statements (`i.`, `ii.`, `iii.`), altering one detail on false statement(s).

### 7. Multi-Column Rapid Review Tables (`section == "table"`)
- **NEVER test a `"—"` placeholder cell** as the answer and **never put `"—"` as an option**.
- Pick the most exam-testable non-blank column as the answer.
- **Repeated row keys:** When the same key appears in multiple rows of a table (e.g., `Fe²⁺` appears 4× in `দ্রবণে আয়ন শনাক্তকরণ`; `অ্যালকাইন-1`, `কার্বক্সিল মূলক`, `ফেনল` appear 3× in `একত্রে সব শনাক্তকারী বিক্রিয়া`), **include the distinguishing column (reagent or test name) in the stem** so there is one unique correct answer!
- Draw distractors from the **same column of other rows of the same table** first, verifying no distractor is also true for the same key.

### 8. Author Differences, `update_info`, & Verbatim `resolution` Quirks
- **NEVER write author/writer names inside `question` or `statements`!** (Zero `"হাজারী স্যারের মতে"`, `"কবীর স্যারের মতে"`, `"গুহ স্যারের মতে"`, `"লিংকন স্যারের মতে"` in stems or statements — real MAT/DAT exam questions never mention textbook authors, and the web app already displays the writer cleanly as a UI tag/filter from `source.author`.)
- **Handling cross-author conflicts without naming authors in the stem:** Whenever `extra_writers_info` (`কবীর স্যার`, `গুহ স্যার`, `লিংকন স্যার`) or `update_info` gives a value that differs from `হাজারী স্যার` (e.g. `1570°C` vs `1600°C`, or `NaHSO₄` vs `H₂SO₄`), ask the clean exam question directly and **never include the competing author's value as a distractor** so there is one unambiguous correct answer. Only mention an alternate textbook value in `explanation` when `raw_text` itself prints both values.
- **Verbatim-kept `resolution` quirks:** Read `resolution` before framing. Avoid putting a known printed typo token (e.g. `CH` in `paper2_ch02 #৩৫৩`, `CH₃C = CH₃` in `paper2_ch02 #৪৯২`) into any option; test the chemically valid element/direction cleanly while staying faithful to the fact.

---

## Distractor Quality Bar
1. **Strictly real chemistry only:** Every distractor must be a real compound, ion, formula, reagent, temperature, scientist, or valid calculation-trap value. **Never invent compounds or impossible valences** (no `NaCl₂`, `CaCl₃`, `H₃SO₄`) unless explicitly testing formula validity.
2. **Same kind, unit, and format:** formula ↔ formula, ion ↔ ion, `°C` ↔ `°C`, `g` ↔ `g`, reaction ↔ reaction, color ↔ color.
3. **Read the ENTIRE `<chapter_id>.facts.json` first:** Prefer real distractors drawn from other facts/rows in the same chapter, and **verify no distractor is accidentally also true under ANY other fact in the chapter**.
4. **Forbidden options:** Never use `"সবগুলো"`, `"উপরের সবগুলো"`, `"কোনোটিই নয়"`, `"কোনটিই নয়"`, joke options, or spelling/spacing-only duplicates. Avoid `"উভয়ই"` unless `"উভয়ই"` is literally the fact's printed answer.
5. **Length & style parity:** Keep all 4 options comparable in length and grammatical structure — never make the correct answer conspicuously longer or more detailed.

---

## Question Types & Answer Balance
- **`single` (75–85%):** Default; `statements: []`.
- **`multiple_completion` / বহুপদী সমাপ্তিসূচক (15–25%):** Use ONLY where natural — facts with a **2–4 item list answer** or multi-part `information_twist`:
  - `question`: stem ending with `—` (no `"কোনটি?"`), e.g. `"প্রাইমারি স্ট্যান্ডার্ড পদার্থ হলো—"`.
  - `statements`: **exact 3 strings** `"i. ..."`, `"ii. ..."`, `"iii. ..."`. True statements come from the fact; false statements use realistic same-kind items from other facts (verified false for this stem).
  - `options`: **exact** `{"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}`.
  - Spread `multiple_completion` answers across `a / b / c / d` (do NOT make most of them `"d"`).
- **Answer distribution:** Across your part, balance `a`, `b`, `c`, `d` near **25% each** (strictly within **20%–30%**).
- **Explanation:** 1–2 concise Bengali sentences restating the fact (or full worked derivation for `গাণিতিক সমস্যাবলি`, or both halves for `information_twist`). Zero outside facts.

---

## Self-Check Before Saving
1. Exact count of objects = exact count of assigned `fact_id`s; every `fact_id` appears once in input order.
2. Zero `$` characters; zero convertible ASCII formulas (`H_2`, `10^-3`); all brackets balanced.
3. 4 distinct options (sign- and case-distinct), no `"—"` placeholders, no forbidden options, no giveaway in stem.
4. For `multiple_completion`: exact 3 statements (`i.`, `ii.`, `iii.`) and exact standard `MC_OPTIONS`.
5. `a/b/c/d` balanced (~25% each); valid UTF-8 JSON (`ensure_ascii=False`).
