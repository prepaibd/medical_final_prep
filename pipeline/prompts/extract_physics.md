# Transcription rules — Physics PDF page → `raw_facts/physics/page_NNN.json`

You are transcribing scanned pages of a Bangladeshi medical-admission Physics book ("মেডিকেল Final Touch", উন্মেষ).
The JSON you write is the **single source of truth** for every MCQ built later. Accuracy beats speed.
DO NOT generate questions. Only transcribe the raw facts faithfully from the scanned page images.

## Images to look at (per page NNN, zero-padded to 3 digits)
- Full page: `/Users/mdsayeddelowar/Downloads/Medical_Final_Prep/rendered_pages/physics/page_NNN.jpg` (for layout: banners, sections, authors, tables).
- Zoomed tiles, which you MUST read the text from:
  - `rendered_pages/physics/crops/page_NNN_L1.jpg` (left column top)
  - `rendered_pages/physics/crops/page_NNN_L2.jpg` (left column bottom)
  - `rendered_pages/physics/crops/page_NNN_R1.jpg` (right column top)
  - `rendered_pages/physics/crops/page_NNN_R2.jpg` (right column bottom)
- Tiles overlap by ~8%, so the same line may appear in two tiles. Transcribe it ONCE.
- For full-width tables or boxes, read L1+R1 together (same height band), then L2+R2.

## Reading order
Left column top→bottom, then right column top→bottom.
A full-width element (chapter banner, section ribbon like `এক্সট্রা রাইটার'স ইনফো`, `গাণিতিক সমস্যাবলি`, `আপডেট ইনফো`, `ইনফরমেশন টুইস্ট` box, full-width table) is placed where it sits vertically: everything above it (both columns) comes first.

## Output file format (exact)
Save to `/Users/mdsayeddelowar/Downloads/Medical_Final_Prep/raw_facts/physics/page_NNN.json`:
```json
{
  "subject": "physics",
  "pdf": "MEDI Physic .pdf",
  "page": 2,
  "book_page": "১৭৭",
  "page_type": "content",
  "paper": "পদার্থবিজ্ঞান ১ম পত্র",
  "blocks": [ ... ]
}
```
- `page_type`: `"content"`, `"divider"` (a paper title divider page with `blocks: []` and `book_page: null`), or `"other"`.
- `paper`: `"পদার্থবিজ্ঞান ১ম পত্র"` or `"পদার্থবিজ্ঞান ২য় পত্র"` (from the top-right header box, or divider title).
- `book_page`: printed page number in the footer, in Bengali digits (e.g. `"১৭৭"`), or `null` on divider pages.

### Block kinds
Every block MUST have all 8 keys (unused ones are `null` / `[]`):
`kind, heading, author, chapter_no, chapter_title, facts, columns, rows`.

| kind | when | fill |
|---|---|---|
| `chapter_banner` | pink `অধ্যায়-০১  ভৌত জগৎ ও পরিমাপ` bar | `chapter_no` (int), `chapter_title` |
| `rapid_review_banner` | `Rapid Review` banner | nothing else |
| `set_banner` | standalone non-chapter banner whose numbering restarts at ০১ | `chapter_title` = banner text |
| `reference_book` | `রেফারেন্স বুক (ইসহাক স্যার)` ribbon | `heading`: full ribbon text, `author`: `"ইসহাক স্যার"`, `facts` |
| `extra_writers_info` | `এক্সট্রা রাইটার'স ইনফো` ribbon (one block per author bar, e.g. `তপন স্যার`, `প্রামাণিক স্যার`) | `heading`: `"এক্সট্রা রাইটার'স ইনফো"`, `author`: author name, `facts` |
| `update_info` | `আপডেট ইনফো` ribbon (one block per author/edition bar) | `heading`: `"আপডেট ইনফো"`, `author`: exact edition bar text, `facts` |
| `other_section` | other named numbered sections like `গাণিতিক সমস্যাবলি` | `heading`: section name (e.g. `"গাণিতিক সমস্যাবলি"`), `author`: `null` (or author if shown), `facts` |
| `information_twist` | boxed `ইনফরমেশন টুইস্ট` bullets (`➤`) | `heading`: `"ইনফরমেশন টুইস্ট"`, `facts` (`fact_no`: `null`, one per `➤` bullet) |
| `table` | any table (under `◈` heading or in Rapid Review) | `heading`, `columns`, `rows` |
| `continued` | facts at the very top of a page continuing the previous page's section before any new banner/ribbon | `facts` (`heading`: `null`, `author`: `null`) |

### Facts
```json
{"fact_no": "০১", "raw_text": "রক্তচাপ মাপার যন্ত্রের নাম → স্ফিগমোম্যানোমিটার। [MAT: 25-26]"}
```
- `fact_no`: printed Bengali digits without `।` (e.g. `"০১"`, `"১২৩"`). `information_twist` bullets use `null`.
- `raw_text`: **verbatim printed text**. Join wrapped lines with one space. Keep `→`, Bengali/English spelling, punctuation, quotes.
- Keep exam-tag brackets verbatim inside `raw_text`: `[MAT: 25-26]`, `[DAT: 19-20]`, `[MAT: 24-25; DAT: 20-21]`. Do NOT add an `exam_tags` field.
- Physics formulas & symbols (use clean Unicode, NO `$` LaTeX delimiters):
  - Powers: Unicode superscripts `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (e.g. `ML²T⁻²`, `Nm⁻¹`, `10⁻¹⁸m`, `kgms⁻²`).
  - Subscripts: Unicode subscripts `₀₁₂₃₄₅₆₇₈₉` where available, or `_` for letters without Unicode subscripts (e.g. `V_C`).
  - Fractions: inline with `/` and parentheses for clarity (e.g. `A = π(d/2)² m²`, `1/683 W`, `1/6 πd³`, `2Δx/x`).
  - Vectors: combining arrow `⃗` (`A⃗`, `B⃗`, `P⃗`, `Q⃗`, `R⃗`, `r⃗`, `F⃗`, `v⃗`, `ω⃗`, `τ⃗`, `∇⃗`, `0⃗`) and unit vectors `î`, `ĵ`, `k̂`, `â`, `η̂`.
  - Greek & math symbols: `×`, `÷`, `±`, `∴`, `π`, `Δ`, `θ`, `φ`, `ω`, `τ`, `ρ`, `ν`, `μ`, `λ`, `α`, `β`, `γ`, `σ`, `ε`, `Ω`, `Å`, `°`, `≥`, `≤`, `≠`, `∝`, `∞`, `√`, `→`.
- In `information_twist`: if a `➤` bullet contains numbered sub-items (1., 2., 3. ...), keep them inside that single bullet's `raw_text` joined cleanly with ` ` or `; ` (do NOT split sub-items into separate facts unless they have their own `➤`).
- Optional review flags (add ONLY when applicable):
  - `"pen_note": "..."`: meaningful handwritten text written by a student next to a fact. Copy what is written; NEVER put handwritten text into `raw_text`.
  - `"uncertain": true, "uncertain_reason": "..."`: when a word/symbol/number is blurry or appears to be a printed typo in the book. Transcribe what is printed and explain briefly.

### Tables
- `heading`: title without `◈` or trailing `:`.
- `columns`: header row list. `rows`: list of lists, each same length as `columns`.
- Side-by-side tables → separate `table` blocks, left first.
- Merged cells → repeat value in every row it covers.
- A row with pen notes or uncertain text → `{"cells": [...], "pen_note": "..."}` or `{"cells": [...], "uncertain": true, "uncertain_reason": "..."}`.

## Ignore
Pen ticks (✓), circles, underlines, highlights, stars; CamScanner logo; page header/footer ("মেডিকেল Final Touch", "উন্মেষ ...", "সংস্পর্শে স্বপ্নের বিকাশ..."); vertical side tab; decorative quotes.

## Never
- Never guess or silently "fix" a printed typo from your own knowledge; transcribe what is printed and set `uncertain: true` + `uncertain_reason`.
- Never skip a fact. Every printed number must appear in sequence.
- Never create MCQs or questions.

## Self-check before finishing each page
1. Check printed fact numbers run continuously without gaps or missing numbers.
2. Check every block has all 8 required keys.
3. Check brackets `()` and `[]` are balanced (avoid unbalanced brackets unless literally printed that way, in which case note it).
4. Valid UTF-8 JSON with `ensure_ascii=False` (Bengali written directly, not `\u0985`).
