# Implementation Plan — Chemistry Raw Facts → MAT/DAT Bengali MCQ Corpus

> **Scope:** Convert the verified Chemistry raw facts corpus ([raw_facts/chemistry/_facts.json](file:///Users/mdsayeddelowar/Downloads/Medical_Final_Prep/raw_facts/chemistry/_facts.json): **3,869 facts across 12 sets**, 76 PDF pages, 0 schema problems) into exam-standard MAT/DAT Bengali MCQs (`data/chemistry/*.json`), validate via upgraded tooling, pass expert teacher QA, and publish to `data/catalog.json` and the FastAPI practice/exam web app.
>
> **Status:** Approved & locked — executing Phase A (tooling + prompt) and Phase B (Pilot: `paper1_ch01` + `paper2_rapid_review` T07–T08 probe).

---

## 1. Corpus & Codebase Audit Summary

### 1.1 Chemistry Corpus Inventory (`raw_facts/chemistry/_facts.json`)

| Set (`chapter_id`) | Paper | Title | Pages | Total | `ref` | `extra` | `upd` | `math` | `twist` | `table` | Exam Tags | `pen_note` | `resolution` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `paper1_ch01` | ১ম পত্র | ল্যাবরেটরির নিরাপদ ব্যবহার | 2–4 | 157 | 116 | 29 | 0 | 4 | 8 | 0 | 33 | 0 | 3 |
| `paper1_ch02` | ১ম পত্র | গুণগত রসায়ন | 5–10 | 326 | 223 | 82 | 2 | 9 | 10 | 0 | 64 | 3 | 3 |
| `paper1_ch03` | ১ম পত্র | মৌলের পর্যায়বৃত্ত ধর্ম ও রাসায়নিক বন্ধন | 11–17 | 444 | 239 | 174 | 15 | 0 | 16 | 0 | 72 | 10 | 9 |
| `paper1_ch04` | ১ম পত্র | রাসায়নিক পরিবর্তন | 18–23 | 298 | 201 | 75 | 0 | 16 | 6 | 0 | 31 | 4 | 8 |
| `paper1_ch05` | ১ম পত্র | কর্মমুখী রসায়ন | 23–26 | 197 | 127 | 62 | 0 | 0 | 8* | 0 | 32 | 0 | 0 |
| `paper1_rapid_review` | ১ম পত্র | Rapid Review (16 tables) | 27–34 | 364 | 0 | 0 | 0 | 0 | 0 | 364 | 0 | 0 | 11 |
| `paper2_ch01` | ২য় পত্র | পরিবেশ রসায়ন | 36–41 | 344 | 226 | 85 | 2 | 19 | 12 | 0 | 77 | 0 | 10 |
| `paper2_ch02` | ২য় পত্র | জৈব রসায়ন | 42–51 | 571 | 339 | 200 | 3 | 0 | 29* | 0 | 103 | 0 | 20 |
| `paper2_ch03` | ২য় পত্র | পরিমাণগত রসায়ন | 52–56 | 236 | 124 | 41 | 0 | 62 | 9 | 0 | 57 | 0 | 9 |
| `paper2_ch04` | ২য় পত্র | তড়িৎ রসায়ন | 57–60 | 225 | 149 | 43 | 0 | 23 | 10 | 0 | 19 | 1 | 12 |
| `paper2_ch05` | ২য় পত্র | অর্থনৈতিক রসায়ন | 61–64 | 230 | 173 | 46 | 0 | 0 | 11 | 0 | 33 | 0 | 7 |
| `paper2_rapid_review` | ২য় পত্র | Rapid Review (20 tables) | 64–76 | 477 | 0 | 0 | 0 | 0 | 0 | 477 | 0 | 0 | 17 |
| **Total** | | **12 sets** | **76** | **3,869** | **1,917** | **837** | **22** | **133** | **119** | **841** | **521** | **18** | **109** |

**Key structural findings from the audit:**
1. **Zero `$` LaTeX** in `_facts.json`, **zero `uncertain`** flags, **zero ID collisions** under `chemistry_{cid}_{ascii_id}`.
2. **Authors present:** `হাজারী স্যার` (1,917 `reference_book` + 19 `update_info`), `গুহ স্যার` (407 `extra` + 3 `update_info`), `লিংকন স্যার` (239), `কবীর স্যার` (191), `None` (1,093 — math, twists, Rapid Review tables).
3. **3 non-testable heading-only `information_twist` stubs** discovered (`*` above):
   - `paper1_ch05 T-02`: `'শীতলীকরণের ক্ষেত্রে,'` (sub-header introducing `T-03` ফ্রিজিং and `T-04` ডিপফ্রিজিং)
   - `paper2_ch02 T-19`: `'শনাক্তকরণঃ'` (sub-header introducing `T-20`–`T-27`)
   - `paper2_ch02 T-28`: `'কিছু পলিমারের ব্যবহারঃ'` (sub-header introducing `T-29`)
   *(These have zero factual content on their own and cannot produce a standalone MCQ — see Open Decision #3.)*
4. **200 non-table facts contain multiple `→` arrows** (chemical reaction equations + final `→` answer, e.g. `A + Ba(NO₃)₂ → সাদা অধঃক্ষেপ —(HCl)→ অদ্রবণীয়; 'A' যৌগে যে মূলকটি বিদ্যমান → SO₄²⁻.`).
5. **46 non-table facts have no `→` arrow** (mostly `information_twist` contrast sentences plus 6 `reference_book` facts using `—` or `-` as separator, e.g. `paper1_ch03 #২৮, #৩১, #৩৯, #৪৩, #৭৪` and `paper2_ch05 #০২`).
6. **6 of the 133 `গাণিতিক সমস্যাবলি` facts are multi-subpart (`i.`, `ii.`, ...):**
   - `paper1_ch04 #২৭৯, #২৮০`; `paper2_ch03 #২০৯, #২১২, #২১৩`; `paper2_ch04 #১৯৪`.
7. **119 facts legitimately use `_` or `^` for non-Unicode subscripts/exponents** (e.g. `K_w`, `K_p`, `K_c`, `K_a`, `K_b`, `K_sp`, `pK_a`, `pK_b`, `E°_cell`, `C_rms`, `S_N1`, `S_N2`, `X_CO₂`, `(RT)^(Δn)`).
8. **9 verbatim-kept `resolution`-annotated edge facts**, including **2 corrupted book-table rows**:
   - `paper1_rapid_review R6.08` (p. 30): `হাইড্রাইডের স্ফুটনাঙ্ক ও গলনাঙ্ক ক্রমান্বয়ে হ্রাসের ক্রম → F⁻ < Cl⁻ < Br⁻ < I⁻` (copy-paste print error from `R6.09`).
   - `paper2_rapid_review R7.06` (p. 71): `রোজেনমুন্ড (আংশিক)বিজারণ → বিকারক: অ্যালডিহাইড...; উৎপাদ: অ্যালকেন` (printed book error; correct Rosenmund reduction is already in `R7.11`).
   - 7 mild textbook quirks (`paper1_ch01 #২৫`, `paper2_ch01 #২৭৩`, `paper2_ch02 #৩৫৩, #৪৯২`, `paper2_ch04 #১৮৪, T-01`, `paper2_rapid_review R3.76`) — all cleanly testable with smart framing (see Section 3.2.8).
9. **Rapid Review table quirks:**
   - **52 `"—"` placeholder cells** across 5 multi-column tables (`paper1`: শিখা 4, কৌটাজাতকরণ 2; `paper2`: গুরুত্বপূর্ণ বিক্রিয়া 10, শনাক্তকারী বিক্রিয়া 19, সমীকরণ 17). Zero rows have all non-key cells as `"—"`.
   - **7 tables contain repeated row keys** (e.g., `Fe²⁺` appears 4× in `দ্রবণে আয়ন শনাক্তকরণ` with different reagents; `অ্যালকাইন-1`, `কার্বক্সিল মূলক`, `ফেনল` appear 3× in `একত্রে সব শনাক্তকারী বিক্রিয়া`). Stems for repeated keys MUST specify the distinguishing column (e.g. reagent or test name) so there is a unique answer.
10. **Existing sample file & app check:**
    - `data/chemistry/paper1_ch01.json` currently holds an 8-question hand-made starter demo (`chem_1_01_001`..`008`). Assembling the `paper1_ch01` pilot will cleanly replace it with all 157 verified MCQs.
    - `app/main.py` L208 has `limit: Optional[int] = Query(default=None, ge=1, le=500)`. The UI works for `paper2_ch02` (571 facts) because "সব" passes `limit=None` and presets are `[10, 25, 50, 100]`, but raising `le=1000` is a 1-line safeguard for direct API callers.

---

## 2. Required Tooling Upgrades (`pipeline/03b_mcq_tools.py` + `app/main.py`)

Before running the pilot, upgrade [pipeline/03b_mcq_tools.py](file:///Users/mdsayeddelowar/Downloads/Medical_Final_Prep/pipeline/03b_mcq_tools.py) so it is fully subject-agnostic and Chemistry-aware (while remaining 100% backwards-compatible with GK):

### 2.1 `cmd_assemble` fixes
1. **Subject-scoped question IDs (L122):**
   - Change `"id": f"gk_{cid}_{ascii_id}"` → `"id": f"{subject}_{cid}_{ascii_id}"` (yields `chemistry_paper1_ch01_01`, `chemistry_paper1_ch01_T01`, `chemistry_paper1_rapid_review_R1_01` — verified 0 collisions across all 3,869 facts).
2. **Dynamic source PDF name (L132):**
   - Replace hardcoded `"pdf": "medi- general knowledge .pdf"` with a helper `resolve_pdf_name(subject)`:
     1. Check `find_pdf_for_subject(BASE_DIR / "sources", subject)` from `pipeline/common.py` (returns `"মেডি- রসায়ন .pdf"` for `chemistry`, `"medi- general knowledge .pdf"` for `gk`).
     2. Fallback to the `"pdf"` field of the first `raw_facts/<subject>/page_*.json` if `sources/` is absent.
3. **Chapter `reference_book` auto-population (L140):**
   - Instead of hardcoded `""`, infer from the most common non-null `author` among `section == "reference_book"` facts in that chapter (`"হাজারী স্যার"` for all 10 numbered Chemistry chapters; `""` for Rapid Review and GK). The frontend (`app/static/app.js` L358, L390) already renders `রেফারেন্স: হাজারী স্যার` when present.
4. **Author-enriched `source.section` (L133):**
   - Keep `reference_book` as `"রেফারেন্স বুক (হাজারী স্যার)"` (author already in heading) and tables as the table heading.
   - For `extra_writers_info` and `update_info`, if `f.get("author")` is set and not already inside `section_heading`, format as `f"{heading} ({author})"` (e.g. `"এক্সট্রা রাইটার'স ইনফো (কবীর স্যার)"`, `"আপডেট ইনফো (হাজারী স্যার (পরিমার্জিত একাদশ সংস্করণ- ২০২৬))"`).
5. **Respect skip list / non-eligible facts:**
   - Allow `eligible(f)` to skip facts marked `uncertain: true` OR `skip_mcq: true` (for the 3 heading-only twist stubs and, if approved, the 2 corrupted Rapid Review table rows).

### 2.2 `cmd_prepare` upgrades
1. **Pass Chemistry metadata into `data/<subject>/_work/<chapter_id>.facts.json`:**
   - Add `"author"`, `"pen_note"`, `"resolution"`, and `"page"` alongside the existing keys (`fact_id`, `section`, `section_heading`, `raw_text`, `table_columns`, `table_row`, `user_note`).
   - Add `"reference_book"` at the chapter top level so writers immediately know who the default reference author is (`হাজারী স্যার`).
2. **Clean part-splitting option (`--parts N` or `--balanced` + `--table-aligned`):**
   - Add optional `--parts N` (divides evenly into `N` parts of sizes differing by at most 1 — zero tiny trailing parts) and `--table-aligned` (for Rapid Review sets, snaps part cuts to `section_heading` boundaries so no table is ever split across two writer agents).
   - Print exact index ranges AND `fact_id` ranges (`p1 [0:134] R1.01…R2.62`) so subagent prompts are unambiguous.

### 2.3 Chemistry-aware `cmd_verify` upgrades
Current `03b_mcq_tools.py` has **4 false-positive / blind-spot issues** on Chemistry data that must be fixed:

| Issue in current `03b_mcq_tools.py` | Root Cause | Concrete Fix |
|---|---|---|
| **Sign-stripping bug in `norm()` (L41)** | Regex strips `-` and `–`, making `-5°C == 5°C` and `-0.76 V == +0.76 V`. | Split into two normalizers: `norm_strict()` (preserves `+`, `-`, `–`, `⁺`, `⁻`, Unicode sub/superscripts, `<`, `>`, `=`, `≡`; normalizes only whitespace, Bengali→ASCII digits, and trailing `।`/`.`) for duplicate/option checks; `norm_match()` (normalizes unit synonyms `gm↔g`, `molar↔M`, `mol/L↔molL⁻¹↔moldm⁻³`, `g/L↔gL⁻¹`, `cm³↔mL`, trailing decimal zeros `0.10↔0.1`) for `KEY?` matching. |
| **Multi-arrow reaction `answer_side()` bug (L67)** | `text.split("→", 1)[1]` splits on the *first* `→`, pulling reaction products from the stem into `answer_side` on 200 Chemistry facts. | Strip exam tags AND trailing `[note]` brackets first; for non-table, non-twist facts use `rsplit("→", 1)[1]` (and for `—` separator facts without `→`, split on `—`). For `information_twist`, mark distractors matching the *other* half of the twist contrast as `TWIST-CONTRAST` (info, not error) when the stem targets one half. |
| **`গাণিতিক সমস্যাবলি` `KEY?` / `DISTRACTOR?` false flags** | `raw_text` holds the full derivation (`w = SMV/1000 = ... = 2.65g`), while the correct option is only the final number + unit (`2.65 g`) and distractors may share intermediate numbers (`100`, `0.1`). | For `section == "other_section"` (`গাণিতিক সমস্যাবলি`): (a) derive `math_answer_side` from the final `=` segment (or final `→` if no `=`); (b) check `KEY?` with `norm_match()` + numeric value equivalence against the final segment or any subpart (`i.`, `ii.`) answer; (c) run `DISTRACTOR?` only against `math_answer_side` (never intermediate derivation constants); (d) add `MATH-EXPL?` check verifying `explanation` contains the derivation (`=` or `→` and length ≥ 25 chars). |
| **Missing Chemistry hygiene checks** | No checks for LaTeX `$`, unbalanced brackets, `"—"` placeholder answers, duplicate normalized options, forbidden options, or answer-length giveaways. | Add 7 automated checks to `cmd_verify`:<br>1. `LATEX`: any `$` in `question`/`statements`/`options`/`explanation`.<br>2. `ASCII-FORMULA`: raw digit sub/superscripts (`H_2`, `O_2`, `10^-`, `^2`, `^3`) while allowing valid non-Unicode notation (`K_w`, `K_p`, `K_c`, `K_a`, `K_b`, `K_sp`, `pK_a`, `pK_b`, `E°_cell`, `C_rms`, `S_N1`, `S_N2`, `X_CO₂`).<br>3. `BRACKETS`: unbalanced `()`, `[]`, `{}` anywhere in the question.<br>4. `PLACEHOLDER`: any option equal to `"—"`, `"-"`, `"–"`, `""`, or testing a `"—"` cell from `table_row`.<br>5. `DUP-OPTION`: fewer than 4 unique options under `norm_strict()`.<br>6. `FORBIDDEN-OPT`: `"সবগুলো"`, `"উপরের সবগুলো"`, `"কোনোটিই নয়"`, `"কোনটিই নয়"` (and warn on `"উভয়ই"` unless `"উভয়ই"` appears in `raw_text`).<br>7. `LENGTH-SKEW` / `ANSWER-SKEW`: warn if correct option > 2.3× mean distractor length (when correct ≥ 15 chars) or if chapter `a/b/c/d` share falls outside 18%–32%. |

### 2.4 Minor App Safeguard (`app/main.py`)
- Raise `le=500` → `le=1000` on `limit` in `api_chapter_questions` (`app/main.py` L208) so `paper2_ch02` (571 MCQs) is never rejected if a caller passes `?limit=571`.

---

## 3. Specification for `pipeline/prompts/mcq_chemistry.md`

Modeled on [pipeline/prompts/claude_mcq_gk.md](file:///Users/mdsayeddelowar/Downloads/Medical_Final_Prep/pipeline/prompts/claude_mcq_gk.md), tailored specifically for Bangladeshi MAT/DAT Chemistry:

### 3.1 Core Source-of-Truth & Chemistry Unicode Rules
- **Source of truth:** `data/chemistry/_work/<chapter_id>.facts.json` is the **sole source of truth** for the correct answer and factual claims. Never override a textbook figure with outside knowledge, even if modern IUPAC or another book differs.
- **Zero `$` LaTeX anywhere** (`question`, `statements`, `options`, `explanation`).
- **Strict Unicode Chemistry typography:**
  - Subscripts: `₀₁₂₃₄₅₆₇₈₉` (`H₂SO₄`, `K₂Cr₂O₇`, `K₄[Fe(CN)₆]`, `Na₂S₂O₃·5H₂O`, `Ca(HCO₃)₂`, `C₆H₅NH₂`).
  - Superscripts & charges: `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (`Fe²⁺`, `Fe³⁺`, `SO₄²⁻`, `Cr₂O₇²⁻`, `10⁻¹⁴`, `mol⁻¹`, `L⁻¹`, `s⁻¹`, `cm³`, `sp³`, `d²sp³`).
  - Reaction & bonding symbols: `→`, `⇌`, `↑`, `↓`, `Δ`, `hν`, `–`, `=`, `≡`, `°C`, `Å`, `±`, `×`, `÷`, `√`, `α`, `β`, `γ`, `λ`, `ν`, `σ`, `π`, `ΔH`, `ΔG`, `E°`.
  - Keep standard ASCII underscore notation where Unicode lacks letters (`K_p`, `K_c`, `K_a`, `K_b`, `K_w`, `K_sp`, `pK_a`, `pK_b`, `E°_cell`, `C_rms`, `S_N1`, `S_N2`).
  - Balanced brackets `()`, `[]`, `{}` everywhere. Never include exam tags (`[MAT: 23-24]`, `[DAT: 19-20]`) in `question`, `options`, or `explanation`.

### 3.2 Category-by-Category Conversion Rules (All 8 Chemistry Fact Types)

1. **Standard Factual & Definition Lines (`reference_book`, `extra_writers_info`, `update_info`):**
   - Rewrite `X → Y` into crisp, natural MAT/DAT Bengali ending with `?`.
   - Eliminate raw copy-paste phrasing (`যেটি`, `যতটুকু`, `কোনটি নয় → X`):
     - E.g. `কাচের পাত্রকে ক্ষয় করে → HF।` → `"নিচের কোন এসিডটি কাচের পাত্রকে ক্ষয় করে?"`
     - Negative-fact lines (`কোনটি ফসফরাসের আকরিক নয় → ফেলস্পার (আকরিক: ফ্লোর অ্যাপাটাইট, ক্লোর অ্যাপাটাইট, ফসফোরাইট)`) → Ask `"নিচের কোনটি ফসফরাসের আকরিক নয়?"` with `ফেলস্পার` as the correct answer and the 3 named real ores as the 3 distractors!
   - Never leak the answer word or unique chemical hint inside the stem.
   - Reverse direction (`"Y কোনটির উদাহরণ/বৈশিষ্ট্য?"`) is allowed when `X → Y` would otherwise be awkward or have weak distractors.

2. **Math Problems (`section == "other_section"` / `গাণিতিক সমস্যাবলি` — 133 facts):**
   - **`question`:** Clean, self-contained exam problem statement (strip `→` and the worked derivation; ensure all given values and target unit are stated clearly, e.g. `"250 mL 0.1 M Na₂CO₃ দ্রবণ প্রস্তুত করতে কত গ্রাম Na₂CO₃ প্রয়োজন?"`).
   - **Correct option:** Final numerical value + exact unit only (e.g. `"2.65 g"`, `"0.10 M"`, `"1250 cm³"`, `"7.36 ppm"`). Standardize spacing cleanly (`2.65 g`, `108 S⁵`).
   - **3 realistic calculation-trap distractors:** Construct by simulating real student arithmetic/chemistry mistakes — never random numbers:
     - Factor-of-2 / factor-of-10 / factor-of-1000 errors (`2.65 g` → `26.5 g`, `5.30 g`, `1.325 g` or `0.265 g`).
     - Wrong molar mass / equivalent factor (e.g. using `Na₂CO₃ = 100` or `n = 1` instead of `n = 2`).
     - Missing `°C → K` (+273) conversion, inverted ratio (`V₁/V₂` swapped), or `pOH` instead of `pH` (`1.7` vs `12.3`).
     - Wrong exponent sign or power (`4S³` vs `27S⁴` vs `108S⁵` vs `4S⁴`; `10⁻¹` vs `2 × 10⁻¹`).
   - **`explanation`:** Include the **step-by-step worked derivation directly from `raw_text`** (formula → substitution → final answer).
   - **Multi-subpart math facts (`i.`, `ii.`, ... — 6 facts):** Either:
     - Frame as `single` testing the most exam-relevant subpart (or asking for both values as a pair, e.g. `"যথাক্রমে 2 ও 0.7"`), with all subparts' derivations briefly preserved in `explanation`; OR
     - Frame as `multiple_completion` where statements `i.`, `ii.`, `iii.` test calculated values from the fact (with 1–2 altered values as false statements).

3. **Chemical Reactions, Reagents, Catalysts & Products:**
   - Test **product**, **reagent**, **catalyst/condition**, or **named reaction** depending on the fact's `→` target.
   - Preserve exact conditions (`গাঢ় H₂SO₄, 170°C`, `অ্যালকোহলীয় KOH`, `শুষ্ক ইথার`, `অনাদ্র AlCl₃`) cleanly in the stem or options.
   - Distractors must be **real, closely confused chemistry reagents/catalysts/products**:
     - Clemmensen (`Zn-Hg / গাঢ় HCl`) ↔ Wolff-Kishner (`NH₂NH₂ / KOH, ইথিলিন গ্লাইকল`) ↔ Rosenmund (`H₂ + Pd / BaSO₄`) ↔ `LiAlH₄`.
     - Sandmeyer (`Cu₂Cl₂ / HCl`) ↔ Gattermann (`Cu চূর্ণ / HCl`) ↔ Friedel-Crafts (`অনাদ্র AlCl₃`).
     - `গাঢ় HNO₃ + গাঢ় H₂SO₄` ↔ `গাঢ় HNO₃ + গাঢ় HCl` ↔ `গাঢ় H₂SO₄ + K₂Cr₂O₇`.
     - `জলীয় KOH` (প্রতিস্থাপন) ↔ `অ্যালকোহলীয় KOH` (অপসারণ).

4. **Orders & Periodic / Organic / Electrochemical Trends (`ক্রম`):**
   - State the direction explicitly in the stem (`বৃদ্ধির ক্রম`, `হ্রাসের ক্রম`, `সঠিক ক্রম`).
   - Distractors use **plausible swapped inequalities** or **adjacent-element swaps** on the *same* chemical series:
     - Correct: `3° > 2° > 1° > CH₃` → Distractors: `1° > 2° > 3° > CH₃`, `2° > 3° > 1° > CH₃`, `3° > 1° > 2° > CH₃`.
     - Correct: `CO₂ > CH₄ > NH₃ > H₂O` → Distractors: `CH₄ > CO₂ > NH₃ > H₂O`, `H₂O > NH₃ > CH₄ > CO₂`, `CO₂ > NH₃ > CH₄ > H₂O`.
   - Double-check direction carefully so no distractor accidentally represents the same order written backwards (e.g., `A > B > C` and `C < B < A` are mathematically identical — NEVER use the reverse-symbol equivalent as a distractor!).

5. **Organic IUPAC Names, Functional Groups, Isomers & Identification Tests (`শনাক্তকারী`/`পার্থক্যকারী পরীক্ষা`):**
   - For functional groups/isomers: use structurally real, closely related isomers/homologs/functional groups (`অ্যালডিহাইড` ↔ `কিটোন` ↔ `এস্টার` ↔ `ইথার`; `অবস্থান সমাণুতা` ↔ `কার্যকরী মূলক সমাণুতা` ↔ `মেটামারিজম` ↔ `টটোমারিজম`).
   - For identification/color/precipitate tests: pair classic MAT color/reagent traps:
     - Precipitate colors: `সাদা অধঃক্ষেপ` ↔ `হালকা হলুদ অধঃক্ষেপ` ↔ `গাঢ় হলুদ অধঃক্ষেপ` ↔ `লালচে বাদামি অধঃক্ষেপ` ↔ `গাঢ় নীল অধঃক্ষেপ`.
     - Classic test reagents: `টলেন বিকারক` ↔ `ফেলিং দ্রবণ` ↔ `লুকাস বিকারক` ↔ `২,৪-DNPH` ↔ `নেসলার বিকারক` ↔ `বেয়ার পরীক্ষা` ↔ `আয়োডোফরম পরীক্ষা`.

6. **`ইনফরমেশন টুইস্ট` Bullets (`section == "information_twist"` — 119 facts):**
   - Most twist bullets contrast two easily confused facts (`A → X; কিন্তু B → Y`, e.g., `ভ্যানিশিং ক্রিম O/W ইমালশন কিন্তু কোল্ড ক্রিম W/O ইমালশন` or `K₂Cr₂O₇ কমলা হলেও K₂CrO₄ হলুদ`).
   - **Preferred pattern A (`single`):** Ask about one specific half (usually the less obvious / trap half) and include the **other half's value** as the prime distractor! Explain *both* halves concisely in `explanation`.
   - **Preferred pattern B (`multiple_completion`):** Turn multi-part twists (like `paper1_ch01 T-08` measuring precisions or `paper1_ch02 T-01` isotope/isotone/isobar) into 3 crisp checkable statements (`i.`, `ii.`, `iii.`), swapping one attribute on the false statement(s).

7. **Multi-Column Rapid Review Tables (`paper1_rapid_review`, `paper2_rapid_review` — 841 rows):**
   - **Never test a `"—"` placeholder cell** as the answer or put `"—"` as an option.
   - Choose the **most distinctive, exam-testable non-blank column** as the answer; include the row key (and, whenever the row key repeats in the same table, a second disambiguating column such as reagent or test name!) in the stem.
     - Example (repeated key `Fe²⁺` in `দ্রবণে আয়ন শনাক্তকরণ`): `"Fe²⁺ আয়ন শনাক্তকরণে K₄[Fe(CN)₆] বিকারক যোগ করলে কী বর্ণের অধঃক্ষেপ পড়ে?"` → `"হালকা নীল"`.
     - Example (`একত্রে সব গুরুত্বপূর্ণ বিক্রিয়া` where `প্রভাবক == "—"`): test `উৎপাদ` or `বিকারক` or reaction `নাম` — never `প্রভাবক`.
   - Draw distractors primarily from the **same column of other rows in the same table**, verifying no distractor is also true for the same key in another row.

8. **Author-Attributed Differences, `update_info`, `pen_note`, & Verbatim-Kept Quirks:**
   - **NEVER put author/writer names inside `question` or `statements`:** Real MAT/DAT exam questions do not write `"কবীর স্যারের মতে"` or `"হাজারী স্যারের মতে"` in stems. Writer attribution is carried via `source.author` and exposed as a **writer badge & writer filter** in the web UI. When two textbooks give different figures (e.g., `1570°C` vs `1600°C`, `NaHSO₄` vs `H₂SO₄`), ask the clean question directly and **exclude the competing author's value from the 3 distractors** so the answer remains 100% unambiguous.
   - **`update_info` (22 facts):** Treat the updated figure as authoritative without mentioning the author/edition name in the stem (the edition badge is carried in `source.section`).
   - **`pen_note` (18 facts):** Ignore completely — strict printed text only.
   - **Verbatim-kept `resolution` facts (9 facts):**
     - Read the `resolution` note carefully before writing!
     - For `paper2_ch02 #৩৫৩` (`জৈব যৌগ নয় → CaC₂, CO, CO₂, CH, Na₂CO₃`) and `#৪৯২` (`CH₃C = CH₃` typo in prompt list): test the valid chemistry (`CaC₂`/`Na₂CO₃` or `CH₃C ≡ CH`) without putting the printed typo token (`CH` or `CH₃C = CH₃`) into any option.
     - For `paper2_rapid_review R3.76` (corrupted verb `চাপশক্তি করতে`): test the clean reverse direction (`"ইঞ্জিনের কার্ব্যুরেটরে জ্বালানি-গ্যাসের চাপ নিয়ন্ত্রণে/কার্যকারিতায় কোন ধাতুসংকরের ন্যানো কণা ব্যবহৃত হয়?"` → `"নিকেল-ক্রোমিয়াম (Ni–Cr)"`).
     - For the 2 corrupted book-table rows (`paper1_rapid_review R6.08` and `paper2_rapid_review R7.06`): skipped via `SKIP_FACTS`.

### 3.3 Distractor Quality Bar (Zero Compromise)
- **Strictly real chemistry only:** Every distractor must be a real compound, ion, formula, reagent, scientist, temperature, or valid calculation-trap number. **Zero invented compounds or impossible valences** (e.g. no `NaCl₂`, `CaCl₃`, `H₃SO₄`) unless the stem explicitly asks which formula/compound is invalid.
- **Same category, unit, and format:** formula ↔ formula, ion ↔ ion (with matching/plausible charge style), `°C` ↔ `°C`, `g` ↔ `g`, reaction name ↔ reaction name, color ↔ color.
- **Cross-checked against the entire chapter/table:** Writers MUST read the full `<chapter_id>.facts.json` file before writing their part, so no distractor is accidentally also true under another fact or author in that chapter.
- **Forbidden options:** Never use `"সবগুলো"`, `"উপরের সবগুলো"`, `"কোনোটিই নয়"`, `"কোনটিই নয়"`, joke/silly options, or spelling-only variants.
- **Length parity:** Keep all 4 options similar in length and grammatical form (no dead-giveaway verbose correct answer).

### 3.4 Question Type & Answer Balance Targets
- **`single` (75–85%):** Default for definitions, formulas, single-value facts, math problems, reactions, orders, and 2-column table lookups.
- **`multiple_completion` / বহুপদী সমাপ্তিসূচক (15–25%):** Use ONLY where natural — facts whose answer is a list of 2–4 items (e.g. primary standards, hygroscopic substances, non-transition d-block elements, allotropes, reagent sets) or multi-clause `information_twist` bullets.
  - Exact 3 statements (`"i. ..."`, `"ii. ..."`, `"iii. ..."`), `question` ending with `—` (no `"কোনটি?"`), exact options `{"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}`.
  - Spread `multiple_completion` answers across `a / b / c / d` — do **not** default to `"d"` (`i, ii ও iii`).
- **Overall answer balance:** Each of `a`, `b`, `c`, `d` should be ~25% (within **21%–29%**) per part and per chapter.

---

## 4. Execution & Quality-Assurance Plan

### 4.1 Phase A — Tooling & Prompt Prep (Pre-Pilot)
1. Apply the approved upgrades to `pipeline/03b_mcq_tools.py` (and `app/main.py` `le=1000`).
2. Create `pipeline/prompts/mcq_chemistry.md` implementing Section 3 verbatim.
3. If approved in Open Decision #3, mark the 3 heading-only twist stubs (`paper1_ch05 T-02`, `paper2_ch02 T-19`, `paper2_ch02 T-28`) and 2 corrupted book-table rows (`paper1_rapid_review R6.08`, `paper2_rapid_review R7.06`) as skipped/excluded cleanly (leaving **3,864 testable facts**, or keep all 3,869 if requested).
4. Run `.venv/bin/python pipeline/03b_mcq_tools.py prepare --subject chemistry --balanced --table-aligned` to verify all 12 work files in `data/chemistry/_work/`.

### 4.2 Phase B — Pilot Run & Gate Review (`paper1_ch01` — 157 facts)
**Why `paper1_ch01` (`ল্যাবরেটরির নিরাপদ ব্যবহার`, 157 facts) is the ideal pilot:**
- Right-sized for 1 single part (157 facts) — fast end-to-end verification.
- Exercises 4 distinct section types: `reference_book` (116, হাজারী স্যার), `extra_writers_info` (29 across all 3 extra authors: কবীর স্যার 10, গুহ স্যার 13, লিংকন স্যার 6), `গাণিতিক সমস্যাবলি` (4 worked numerical problems), and `information_twist` (8, including author-split contrast `T-03`), plus 33 exam tags and verbatim-kept resolution `#২৫`.
- **Optional Mini-Probe (recommended):** Run a tiny 36-row probe on `paper2_rapid_review` tables `T07 + T08` (`R7.01–R8.18`, named reactions + identification tests with 29 `"—"` cells and repeated keys) alongside the pilot so Rapid Review multi-column table rules are ALSO proven before Wave 1!

**Pilot Exit Gate (must pass 100% before scaling):**
1. `assemble --subject chemistry --chapter paper1_ch01` → 157 questions, 0 schema errors, `id` = `chemistry_paper1_ch01_*`, `pdf` = `মেডি- রসায়ন .pdf`, `reference_book` = `হাজারী স্যার`.
2. `verify --subject chemistry --chapter paper1_ch01` → 100% coverage, 0 `LATEX`/`BRACKETS`/`DUP-OPTION`/`PLACEHOLDER`/`FORBIDDEN-OPT` flags, every `KEY?`/`DISTRACTOR?`/`GIVEAWAY?` flag reviewed and resolved to 0 genuine issues.
3. Manual expert-teacher review of **25+ sampled MCQs** across all 4 sections (100% of the 4 math problems + 8 twists + sample of extra-writer and reference facts).
4. User spot-check & go-ahead for the full parallel run.

### 4.3 Phase C — Full Corpus Part Splits & Parallel Wave Schedule

Target part size: **~95–150 facts per part** (denser than GK because of chemical formulas, math derivations, and reaction equations), **zero tiny trailing parts**, and **zero split tables** in Rapid Review.

| Set (`chapter_id`) | Facts | Parts | Exact Part Ranges (Fact IDs & Counts) | Assigned Wave |
|---|---:|---:|---|---|
| `paper1_ch01` | 157 | 1 | `p1`: 157 (`০১`…`T-08`) | **Pilot (Wave 0)** |
| `paper1_ch02` | 326 | 3 | `p1`: 109 (`০১`…`১০৯`), `p2`: 109 (`১১০`…`২১৮`), `p3`: 108 (`২১৯`…`T-10`) | **Wave 1** |
| `paper1_ch03` | 444 | 3 | `p1`: 148 (`০১`…`১৪৮`), `p2`: 148 (`১৪৯`…`২৯৬`), `p3`: 148 (`২৯৭`…`T-16`) | **Wave 1** |
| `paper1_ch04` | 298 | 2 | `p1`: 149 (`০১`…`১৪৯`), `p2`: 149 (`১৫০`…`T-06`) | **Wave 1** |
| `paper1_ch05` | 197 (196*) | 2 | `p1`: 99 (`০১`…`৯৯`), `p2`: 98 (`১০০`…`T-08`) | **Wave 2** |
| `paper1_rapid_review` | 364 (363*) | 3 | `p1`: 134 (`R1.01`…`R2.62`, T01–T02), `p2`: 134 (`R3.01`…`R8.25`, T03–T08), `p3`: 96 (`R9.01`…`R16.17`, T09–T16) | **Wave 2** |
| `paper2_ch01` | 344 | 3 | `p1`: 115 (`০১`…`১১৫`), `p2`: 115 (`১১৬`…`২৩০`), `p3`: 114 (`২৩১`…`T-12`) | **Wave 2** |
| `paper2_ch02` | 571 (569*) | 4 | `p1`: 143 (`০১`…`১৪৩`), `p2`: 143 (`১৪৪`…`২৮৬`), `p3`: 143 (`২৮৭`…`৪২৯`), `p4`: 142 (`৪৩০`…`T-29`) | **Wave 3** |
| `paper2_ch03` | 236 | 2 | `p1`: 118 (`০১`…`১১৮`), `p2`: 118 (`১১৯`…`T-09` — includes 62 math facts) | **Wave 3** |
| `paper2_ch04` | 225 | 2 | `p1`: 113 (`০১`…`১১৩`), `p2`: 112 (`১১৪`…`T-10` — includes 23 math facts) | **Wave 3** |
| `paper2_ch05` | 230 | 2 | `p1`: 115 (`০১`…`১১৫`), `p2`: 115 (`১১৬`…`T-11`) | **Wave 4** |
| `paper2_rapid_review` | 477 (476*) | 4 | `p1`: 94 (`R1.01`…`R2.51`, T01–T02), `p2`: 100 (`R3.01`…`R4.19`, T03–T04), `p3`: 150 (`R5.01`…`R9.06`, T05–T09), `p4`: 133 (`R10.01`…`R20.06`, T10–T20) | **Wave 4** |
| **Total** | **3,869 (3,864*)** | **31** | **1 Pilot + 30 Full-Run Parts** | **4 Waves (max 8 concurrent)** |

*\*Counts in parentheses reflect skipping the 3 heading-only twist stubs + 2 corrupted book-table rows if approved.*

**Concurrency & Resumability Rules:**
- **Safe concurrency cap:** **At most 8 parallel subagents per wave** (Wave 1 = 8, Wave 2 = 8, Wave 3 = 8, Wave 4 = 6) — respects the 8–10 rate/usage-limit ceiling observed during GK.
- **Wave checkpointing:** After each wave finishes, immediately run `assemble` + `verify` on the completed chapters of that wave and fix any structural/coverage errors before launching the next wave.
- **Idempotent resumption:** Each part writes exclusively to `data/chemistry/_parts/<cid>__p<n>.json`. If interrupted, resume only missing part files; never overwrite completed, verified parts.

### 4.4 Phase D — Automated Verification, Expert Teacher QA & Publication
1. **Full assemble & verify:**
   ```bash
   .venv/bin/python pipeline/03b_mcq_tools.py assemble --subject chemistry
   .venv/bin/python pipeline/03b_mcq_tools.py verify --subject chemistry
   ```
   - Require **100% coverage** of eligible facts across all 12 sets, **0 schema errors**, **0 `LATEX`/`BRACKETS`/`PLACEHOLDER`/`DUP-OPTION`/`FORBIDDEN-OPT`** flags.
   - Audit every remaining `KEY?`, `DISTRACTOR?`, `GIVEAWAY?`, `MATH-EXPL?`, `LENGTH-SKEW`, and `ANSWER-SKEW` line in `data/chemistry/_mcq_report.md`, fix all real issues in `_parts/*.json`, and re-assemble/re-verify until clean.
2. **Targeted Expert MAT/DAT Chemistry Teacher QA Pass (parallel reviewer subagents):**
   - **100% review of high-risk subsets:**
     - All **133 `গাণিতিক সমস্যাবলি`** MCQs (verify arithmetic, unit consistency, calculation-trap distractors, and worked step-by-step explanations).
     - All **22 `update_info`** + **18 `pen_note`** + **9 verbatim-kept `resolution`** MCQs.
     - All **multi-column Rapid Review tables** with `"—"` cells or repeated keys (`শিখা`, `আয়ন শনাক্তকরণ`, `কৌটাজাতকরণ`, `গুরুত্বপূর্ণ বিক্রিয়া`, `শনাক্তকারী বিক্রিয়া`, `সমীকরণ`).
   - **~10–15% stratified spot-check** across every remaining chapter, with extra focus on `paper2_ch02` (`জৈব রসায়ন` — IUPAC names, named reactions, isomers, reagents) and `paper1_ch03` (`পর্যায়বৃত্ত ধর্ম` — trends, bond angles, hybridizations).
   - Verify: chemically accurate answer keys, zero accidentally-true distractors, no invented formulas, author attribution where textbooks differ, and balanced `a/b/c/d` distribution.
3. **Final validation & catalog rebuild:**
   ```bash
   .venv/bin/python pipeline/04_validate_and_index.py
   ```
   *(Only use `--shuffle-options --seed 42` if any chapter's `a/b/c/d` balance drifts outside 21%–29%; otherwise preserve balanced writer ordering.)*
4. **Live Web App Smoke Test:**
   - Start `.venv/bin/uvicorn app.main:app --port 8001`.
   - Verify `GET /api/catalog` lists all 12 Chemistry sets cleanly under `রসায়ন ১ম পত্র` (Ch 1–5 + Rapid Review) and `রসায়ন ২য় পত্র` (Ch 1–5 + Rapid Review) with `reference_book: "হাজারী স্যার"` on numbered chapters and accurate total/single/বহুপদী/exam-tagged counts.
   - Spot-check in Practice & Test modes: `paper1_ch01` (pilot), `paper2_ch02` (571-question large chapter + organic Unicode), `paper2_ch03` (math derivations in explanation), and `paper2_rapid_review` (multi-column table source attribution).

---

## 5. Approved Design Decisions (Locked)

All 5 design decisions are finalized and locked for execution:

1. **Pilot scope:** Run `paper1_ch01` (157 facts) **plus** a 35-row Rapid Review mini-probe (`paper2_rapid_review` tables `T07–T08`: named reactions & identification tests, `R7.01`–`R8.18` excluding skipped `R7.06`).
2. **Rapid Review grouping:** Keep as **2 sets** (`paper1_rapid_review`, `paper2_rapid_review`, `chapter_no = 91`) throughout Phase 3; any table-level filtering is deferred to Phase 4 UI.
3. **5 non-testable / book-corrupted rows:** Skip all 5 cleanly via `SKIP_FACTS` in `pipeline/03b_mcq_tools.py` (**3,864 clean MCQs total**), logged transparently in `_mcq_report.md`:
   - 3 heading-only twist stubs: `paper1_ch05 T-02`, `paper2_ch02 T-19`, `paper2_ch02 T-28`
   - 2 corrupted Rapid Review rows: `paper1_rapid_review R6.08`, `paper2_rapid_review R7.06`
4. **18 `pen_note` items:** Ignore `pen_note` completely — strict printed text only as sole source of truth (matching GK).
5. **Existing 8-question demo (`data/chemistry/paper1_ch01.json`):** Overwrite directly during the `paper1_ch01` pilot (no archive JSON left in `data/chemistry/`).
