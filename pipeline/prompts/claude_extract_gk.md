# Transcription rules — GK PDF page → `raw_facts/gk/page_NNN.json`

You are transcribing scanned pages of a Bangladeshi medical-admission GK book ("মেডিকেল Final Touch").
The JSON you write is the **single source of truth** for every MCQ built later. Accuracy beats speed.

## Images to look at (per page NNN, zero-padded to 3 digits)
- Full page: `rendered_pages/gk/page_NNN.jpg` (for layout: banners, sections, tables).
- Zoomed tiles, which you MUST read the text from: `rendered_pages/gk/crops/page_NNN_L1.jpg` (left column top),
  `_L2` (left bottom), `_R1` (right top), `_R2` (right bottom). The tiles overlap by ~8%, so the same line can
  appear in two tiles. Transcribe it once.
- For table pages the column split may cut tables. Use L1/R1 together (same height band), then L2/R2.

## Reading order
Left column top→bottom, then right column top→bottom. A full-width element (chapter banner, ইনফরমেশন টুইস্ট box,
full-width table) is placed where it sits vertically: everything above it (both columns) comes first.

## Output file format (exact)
```json
{
  "subject": "gk",
  "pdf": "medi- general knowledge .pdf",
  "page": 2,
  "book_page": "৩০৬",
  "page_type": "content",
  "paper": "বাংলাদেশ বিষয়াবলি",
  "blocks": [ ... ]
}
```
- `page_type`: `content`, `divider` (a part title page, with `blocks: []`) or `other`.
- `paper`: the header text in the top-right box, which is `বাংলাদেশ বিষয়াবলি` or `আন্তর্জাতিক বিষয়াবলি`.
- `book_page`: the printed page number in the footer, in Bengali digits.

### Block kinds
Every block has all of these keys (unused ones are `null` / `[]`):
`kind, heading, author, chapter_no, chapter_title, facts, columns, rows`.

| kind | when | fill |
|---|---|---|
| `chapter_banner` | the pink `অধ্যায়-০১  বাংলাদেশ পরিচিতি` bar | `chapter_no` (int), `chapter_title` |
| `set_banner` | a pink banner that is NOT a chapter, e.g. `সাম্প্রতিক তথ্যাবলি` | `chapter_title` = banner text |
| `rapid_review_banner` | the `Rapid Review` banner | nothing else |
| `other_section` | numbered facts (`০১।`, `০২।` …) | `facts` |
| `information_twist` | the boxed `ইনফরমেশন টুইস্ট` bullets (➤) | `heading`: "ইনফরমেশন টুইস্ট", `facts` (one per bullet, `fact_no`: null) |
| `table` | any table, usually under a `◈ heading:` line | `heading`, `columns`, `rows` |
| `continued` | numbered facts at the top of a page that continue the previous page's list | `facts` |

Use `other_section` for numbered facts (also right after a chapter banner). Use `continued` only for
facts at the very top of a page before any banner. A twist box split across pages: on the second page use
`information_twist` again.

### Facts
```json
{"fact_no": "০৫", "raw_text": "দহগ্রাম ছিটমহল → লালমনিরহাট জেলায়। [MAT: 14-15; BCS: 22nd, 14th, 13th]"}
```
- `fact_no`: the printed number exactly, in Bengali digits without `।` (e.g. `"০৫"`, `"১২৩"`). Twist bullets use `null`.
- `raw_text`: **verbatim printed text**. Join wrapped lines with one space. Keep `→`, Bengali/English
  spelling, punctuation, quotes, superscripts written plainly (`22nd`, `14th`, `11th`).
- Keep the exam-tag brackets exactly as printed, inside `raw_text`: `[BCS: 36th]`, `[MAT: 15-16]`,
  `[DAT: 19-20]`, `[DU-D: 02-03]`, `[CU-D: 20-21]`. Do NOT add an `exam_tags` field (the build script parses it).
  Write tags as `[BCS: 22nd, 14th]`: the code, a colon, a space, then the values.
- Optional review flags (add only when they apply):
  - `"pen_note": "…"`: handwritten text written by a student next to this fact (e.g. a correction such as
    "বর্তমান 2025"). Copy what is written. NEVER put pen text into `raw_text`.
  - `"uncertain": true, "uncertain_reason": "…"`: when a word or number cannot be read with confidence. Write your
    best reading in `raw_text` and say which word is uncertain.

### Tables
```json
{"kind": "table", "heading": "বাংলাদেশকে স্বীকৃতি প্রদানকারী দেশ",
 "columns": ["স্বীকৃতি দানকারী", "দেশ", "তারিখ"],
 "rows": [["প্রথম দেশ/প্রথম এশীয় দেশ", "ভুটান, (দ্বিতীয় দেশ ভারত)", "৬ ডিসেম্বর ১৯৭১"]]}
```
- `heading`: the `◈` title without `◈` or the trailing `:` (if a table has its own sub-title, e.g.
  "জাতিসংঘের (বিশেষায়িত) সংস্থা", use `"◈ title — sub-title"`, i.e. `"সংস্থা — জাতিসংঘের (বিশেষায়িত) সংস্থা"`).
- `columns`: the header row. `rows`: one list per data row, the same length as `columns`.
- The **first column must be the row's key** (the thing the row is about), as printed.
- Side-by-side tables (two tables next to each other) → two separate `table` blocks, the left one first.
  If the right one has no own `◈` title, give it the same heading.
- A table whose header repeats in the middle with a new section (e.g. রচয়িতা | উপন্যাস, then রচয়িতা | প্রবন্ধ)
  → split into separate blocks, one per header.
- Merged cells: repeat the value in every row it covers (e.g. "যুক্তরাষ্ট্র" for several airlines).
- A cell with several bullets (•) → keep in one cell, bullets joined with `"; "`.
- A list-style box (only bullets, no grid) under a `◈` heading → a `table` with `columns: ["বিষয়", "তথ্য"]` if
  it has sub-labels; otherwise an `other_section` with one fact per bullet (`fact_no`: null).
- A row with pen notes or an uncertain cell → write the row as an object:
  `{"cells": [...], "pen_note": "…"}` or `{"cells": [...], "uncertain": true, "uncertain_reason": "…"}`.

## Ignore
Pen ticks, circles, underlines, highlight, stars; the CamScanner logo; page header/footer
("মেডিকেল Final Touch", "উন্মেষ …", "সংস্পর্শে স্বপ্নের বিকাশ…"); the vertical side tab; decorative quotes at the bottom.

## Never
- Never guess or "correct" a fact from your own knowledge, even if it looks outdated or wrong. Transcribe
  what is printed; if it looks like a typo, set `uncertain` and explain.
- Never skip a fact. Every printed number must appear. Check the sequence before you save: numbers
  must run without gaps (a chapter restarts at ০১).

## Before saving each page: self-check
1. Count of numbered facts = last number − first number + 1 (unless a chapter starts mid-page).
2. Every table row has as many cells as `columns`.
3. Valid JSON (UTF-8, `ensure_ascii` off — write Bengali as-is).
