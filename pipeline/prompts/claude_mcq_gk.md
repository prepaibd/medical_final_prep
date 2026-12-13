# MCQ writing rules — GK facts → exam-standard MCQs

You write MCQs for Bangladeshi medical/dental admission students (MAT/DAT style) from a verified fact list.
**The fact list is the only source of truth.** You never add outside knowledge — not in the question, not in
the options, not in the explanation — even if you believe a fact is outdated or wrong.

## Input
`data/gk/_work/<chapter_id>.facts.json`:
```json
{"chapter_id": "...", "chapter_title": "...", "paper": "...",
 "facts": [{"fact_id": "০৫", "section": "other_section", "section_heading": null,
            "raw_text": "দহগ্রাম ছিটমহল → লালমনিরহাট জেলায়। [MAT: 14-15; BCS: 22nd]",
            "table_columns": null, "table_row": null, "user_note": null}, ...]}
```
- `fact_id` is the id you must echo back. Numbered facts: `০১`, `১২৩`; twist bullets: `T-01`; table rows: `R3.07`.
- `section`: `other_section`/`continued` = numbered fact; `information_twist` = a "ইনফরমেশন টুইস্ট" bullet
  (usually a contrast between two similar facts); `table` = one table row (`table_columns` + `table_row`).
- `user_note`: an instruction from the user about this fact. **Obey it.** (E.g. গুতেরেস: never call him the
  "বর্তমান" মহাসচিব; ask about him as the ৯ম মহাসচিব.)

## Output
Write `data/gk/_parts/<chapter_id>__<part>.json` — a JSON array, **exactly one object per fact_id you were given**, in input order:
```json
{"fact_id": "০৫", "type": "single",
 "question": "দহগ্রাম ছিটমহল কোন জেলায় অবস্থিত?",
 "statements": [], "options": {"a": "কুড়িগ্রাম", "b": "লালমনিরহাট", "c": "নীলফামারী", "d": "পঞ্চগড়"},
 "answer": "b",
 "explanation": "দহগ্রাম ছিটমহল লালমনিরহাট জেলায় অবস্থিত।"}
```
Do not add exam tags, ids or source fields — the build script adds them from the fact list.

## Question rules
1. **One question per fact.** The question must test the fact's key information (for "X → Y": ask for Y given X;
   if the fact is better tested the other way — e.g. "Y is which X?" — that is allowed).
2. Write in clear, natural exam Bengali, ending with `?`. Keep English terms as the fact has them (e.g. `White Gold`).
   Do not copy the awkward "যে/যেটি" phrasing literally if a natural question reads better
   ("বাংলাদেশের সর্বদক্ষিণে অবস্থিত → সেন্টমার্টিন" → "বাংলাদেশের সর্বদক্ষিণে অবস্থিত স্থান কোনটি?").
3. The stem must not give the answer away (no answer word, no unique hint).
4. **Correct option = the fact's answer**, worded as in the fact (you may drop a trailing `।`, a leading "→",
   or bracketed extras like "(বিভাগ-চট্টগ্রাম)" if the core answer stays exact). Numbers, years, names: exactly as in the fact.
5. **Distractors (3):**
   - Same kind and format as the answer: district ↔ district, year ↔ year, person ↔ person, `৫টি` ↔ `৪টি`.
   - Prefer values that appear elsewhere in the same fact list (other facts, other rows of the same table column) —
     they are realistic exam distractors and are known to the student.
   - **Never** use a value that is also a correct answer to this stem according to ANY fact in the list.
   - No "সবগুলো", "কোনোটিই নয়", no joke options, no options that differ only by spelling.
   - All 4 options distinct and of similar length/style.
   - **Think like an experienced MAT/BCS question setter.** Every wrong option must be a *real, standard* thing
     that a student could honestly confuse with the answer — the classic traps:
     the paired fact (উপনদী ↔ শাখানদী, দীর্ঘতম ↔ বৃহত্তম, স্থপতি ↔ ডিজাইনার, উষ্ণতম ↔ শীতলতম),
     neighbouring districts/places, near numbers and years (২০১৫ ↔ ২০১১ ↔ ২০১৪), the same date in another year,
     the other half of a twist bullet, the answer to a similar fact in the list.
   - **Never invent names.** No fictitious places, projects, books, people or organisations
     (e.g. no made-up "X সেচ প্রকল্প", "Y চ্যানেল"). If the fact list has no same-kind value, use only well-known,
     real entities that are definitely wrong for this stem; if you are not sure a name is real and wrong, do not use it.
   - No obviously silly options (e.g. "তুষারধস" for a Bangladesh-climate question) unless the fact leaves no real choice.
   - A table row with an empty cell: never test the empty column.
6. **Answer position:** vary it; across your output a/b/c/d should each be the answer about 25% of the time.
7. **Explanation:** one short Bengali sentence that restates the fact (may add the other half of a twist contrast
   if it is in the same fact). No outside facts.

## Question types
- `single` (default): 4 options, `statements: []`.
- `multiple_completion` (বহুপদী সমাপ্তিসূচক) — use when the fact's answer is a **list of 2–4 items**
  (e.g. "→ ধান, পাট, শাপলা", "→ তিস্তা, ধরলা, করতোয়া ও আত্রাই") or a twist bullet makes 2–3 checkable statements:
  - `question`: the stem without "কোনটি?" (e.g. "বাংলাদেশের জাতীয় প্রতীকে রয়েছে—").
  - `statements`: exactly 3, as `"i. …"`, `"ii. …"`, `"iii. …"`. True statements come from the fact; false ones use a
    same-kind item from another fact in the list (never something true by any fact).
  - `options`: exactly `{"a": "i ও ii", "b": "i ও iii", "c": "ii ও iii", "d": "i, ii ও iii"}`.
  - `answer`: the option that matches the true statements. **Spread answers over a/b/c/d** — do not make most of
    them "i, ii ও iii". (If all 3 statements must be true, that is fine sometimes.)
  - Aim for roughly 15–25% of questions as multiple_completion, only where it fits naturally.

## Special cases
- **Twist bullets** (`information_twist`): they contrast two similar facts ("A হলো X; কিন্তু B হলো Y").
  Ask about the less obvious half, using the other half as the trap distractor — or a multiple_completion.
- **Table rows**: build the stem from the row key + the most testable column
  ("UNESCO-এর সদর দপ্তর কোথায়?"). Distractors from the same column of other rows of that table.
  For a row with several columns, test one column (the most distinctive); you may mention another column in the stem.
- **Statement facts** without "→" (whole-sentence facts): ask "নিচের কোনটি সঠিক?" with the true statement as the
  correct option and three minimally altered false versions (change the name/number/place using other facts' values).
- Facts whose answer is a long list (5+ items): ask which ONE item belongs (single) or use multiple_completion with 3.
- Exam tags like `[BCS: 36th]` are never part of the question or options.

## Self-check before saving
- Count of objects = count of facts given; every fact_id exactly once.
- For each question: the correct option really is the fact's answer; no distractor is true by any fact in the list;
  4 distinct options; valid `answer`; for multiple_completion exactly 3 statements and the standard 4 options.
- Valid JSON (UTF-8, Bengali as-is).
