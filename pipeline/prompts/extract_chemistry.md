# Transcription rules — Chemistry PDF page → `raw_facts/chemistry/page_NNN.json`

You are transcribing scanned pages of a Bangladeshi medical-admission Chemistry book ("মেডিকেল Final Touch", উন্মেষ).
The JSON you write is the **single source of truth** for every MCQ built later. Accuracy beats speed.
DO NOT generate questions or MCQs. Only transcribe the raw facts faithfully from the scanned page images.

## Images to look at (per page NNN, zero-padded to 3 digits)
- Full page: `/Users/mdsayeddelowar/Downloads/Medical_Final_Prep/rendered_pages/chemistry/page_NNN.jpg` (for layout: paper header, `book_page`, banners, sections, authors, tables).
- Zoomed tiles, which you MUST read all 4 of for every non-divider page:
  - `rendered_pages/chemistry/crops/page_NNN_L1.jpg` (left column top)
  - `rendered_pages/chemistry/crops/page_NNN_L2.jpg` (left column bottom)
  - `rendered_pages/chemistry/crops/page_NNN_R1.jpg` (right column top)
  - `rendered_pages/chemistry/crops/page_NNN_R2.jpg` (right column bottom)
- Tiles overlap by ~8%, so the same line may appear in two tiles. Transcribe it ONCE.
- For full-width tables or boxes, read L1+R1 together (same height band), then L2+R2.

## Reading order
Left column top→bottom, then right column top→bottom.
A full-width element (chapter banner, section ribbon like `এক্সট্রা রাইটার'স ইনফো`, `গাণিতিক সমস্যাবলি`, `আপডেট ইনফো`, `ইনফরমেশন টুইস্ট` box, full-width table) is placed where it sits vertically: everything above it (both columns) comes first.

## Output file format (exact)
Save to `/Users/mdsayeddelowar/Downloads/Medical_Final_Prep/raw_facts/chemistry/page_NNN.json`:
```json
{
  "subject": "chemistry",
  "pdf": "মেডি- রসায়ন .pdf",
  "page": 2,
  "book_page": "১০৩",
  "page_type": "content",
  "paper": "রসায়ন ১ম পত্র",
  "blocks": [ ... ]
}
```
- `subject`: always `"chemistry"`.
- `pdf`: always `"মেডি- রসায়ন .pdf"` (note the space before `.pdf`!).
- `page`: integer PDF page number (`1`–`76`).
- `page_type`: `"content"`, `"divider"` (a paper title divider page such as page 1 or page 35 with `blocks: []` and `book_page: null`), or `"other"`.
- `paper`: `"রসায়ন ১ম পত্র"` (pages 1–34) or `"রসায়ন ২য় পত্র"` (pages 35–76) — verify from the top-right header box (or divider circle).
- `book_page`: printed page number in the footer, in Bengali digits (e.g. `"১০৩"`, `"১৩৬"`, `"১৭৬"`), or `null` on divider pages.

### Block kinds
Every block MUST have all 8 keys (unused ones are `null` / `[]`):
`kind, heading, author, chapter_no, chapter_title, facts, columns, rows`.

| kind | when | fill |
|---|---|---|
| `chapter_banner` | pink `অধ্যায়-০১  ল্যাবরেটরির নিরাপদ ব্যবহার` bar | `chapter_no` (int), `chapter_title` |
| `rapid_review_banner` | `Rapid Review` banner | nothing else |
| `set_banner` | standalone non-chapter banner whose numbering restarts at ০১ | `chapter_title` = banner text |
| `reference_book` | `রেফারেন্স বুক (হাজারী স্যার)` (or `হাজারী-নাগ স্যার`) ribbon | `heading`: exact ribbon text, `author`: exact author inside parentheses (e.g. `"হাজারী স্যার"`), `facts` |
| `extra_writers_info` | `এক্সট্রা রাইটার'স ইনফো` ribbon (one block per author bar, e.g. `কবীর স্যার`, `গুহ স্যার`, `লিংকন স্যার`, `সঞ্জিত কুমার গুহ স্যার`, `আহসানুল কবির স্যার`) | `heading`: `"এক্সট্রা রাইটার'স ইনফো"`, `author`: exact author bar text, `facts` |
| `update_info` | `আপডেট ইনফো` ribbon (one block per author/edition bar, e.g. `হাজারী স্যার (পরিমার্জিত দ্বাদশ সংস্করণ- ২০২৬)`) | `heading`: `"আপডেট ইনফো"`, `author`: exact edition bar text, `facts` |
| `other_section` | other named numbered sections like `গাণিতিক সমস্যাবলি` | `heading`: section name (e.g. `"গাণিতিক সমস্যাবলি"`), `author`: `null` (or author if shown), `facts` |
| `information_twist` | boxed `ইনফরমেশন টুইস্ট` bullets (`➤`) | `heading`: `"ইনফরমেশন টুইস্ট"`, `facts` (`fact_no`: `null`, one per `➤` bullet) |
| `table` | any table (under `◈` heading, pink ribbon heading, or in Rapid Review) | `heading`, `columns`, `rows` |
| `continued` | facts at the very top of a page continuing the previous page's section before any new banner/ribbon/author bar | `facts` (`heading`: `null`, `author`: `null`) |

**Important for `extra_writers_info` across pages:**
- If the top of a page continues facts from the previous page's author WITHOUT a new pink author bar, use `kind: "continued"`, `heading: null`, `author: null`.
- If a NEW pink author bar (e.g., `লিংকন স্যার`, `গুহ স্যার`, `কবীর স্যার`) appears WITHOUT repeating the `এক্সট্রা রাইটার'স ইনফো` ribbon above it, start a new `kind: "extra_writers_info"` block with `heading: "এক্সট্রা রাইটার'স ইনফো"` and `author: "<exact author bar text>"`.

### Facts
```json
{"fact_no": "০১", "raw_text": "ক্রোমিক এসিড মিশ্রণ → গাঢ় H₂SO₄ + K₂Cr₂O₇. [DAT: 23-24]"}
```
- `fact_no`: printed Bengali digits without `।` (e.g. `"০১"`, `"১২৩"`). `information_twist` bullets use `null`.
- `raw_text`: **verbatim printed text**. Join wrapped lines with one space. Keep `→`, Bengali/English spelling, punctuation, quotes.
- Keep exam-tag brackets verbatim inside `raw_text`: `[MAT: 25-26]`, `[DAT: 19-20]`, `[MAT: 24-25; DAT: 20-21]`, `[MAT: 25-26, DAT: 23-24]`. Do NOT add an `exam_tags` field.
- Note: Chemical complex brackets (`K₄[Fe(CN)₆]`, `[Cu(NH₃)₄]²⁺`), concentration brackets (`[H⁺]`, `[OH⁻]`), and Bengali notes in square brackets (`[যখন মাঝখানে শূন্য দাগ থাকে]`) are preserved verbatim and MUST be balanced.

### Chemistry Unicode conventions (strict — NO `$` LaTeX delimiters!)
- **Chemical subscripts & superscripts / ions:**
  - Subscripts: `₀₁₂₃₄₅₆₇₈₉` (e.g. `H₂SO₄`, `K₂Cr₂O₇`, `K₄[Fe(CN)₆]`, `Na₂S₂O₃·5H₂O`, `Ca(HCO₃)₂`, `C₆H₅NH₂`).
  - Superscripts & ionic charges: `⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻` (e.g. `Fe²⁺`, `Fe³⁺`, `SO₄²⁻`, `Cr₂O₇²⁻`, `CO₃²⁻`, `PO₄³⁻`, `HPO₄²⁻`, `HSO₄⁻`, `ClO₃⁻`, `NH₄⁺`, `NO₃⁻`, `O₂⁺`, `N₂⁺`, `e⁻`, `H⁺`, `OH⁻`, `10⁻²³`, `mol⁻¹`, `L⁻¹`, `K⁻¹`, `cm³`, `m³`, `g·mol⁻¹`).
  - Free radicals & reactive intermediates: `R₃C• (3°)`, `R₂CH• (2°)`, `RCH₂• (1°)`, `CH₃•`; carbocations `R₃C⁺ (3°)`, `R₂CH⁺ (2°)`, `RCH₂⁺ (1°)`, `CH₃⁺`; carbanions `CH₃⁻`, `RCH₂⁻ (1°)`, `R₂CH⁻ (2°)`, `R₃C⁻ (3°)`.
- **Reactions & equilibria:**
  - Reaction arrows & symbols: `→`, `⇌`, `↑`, `↓`, `Δ`, `hν`, `⇒`.
  - Reaction conditions written cleanly inline:
    - Simple condition over arrow: `(NH₄)₂CO₃ —(Δ)→ 2NH₃ + CO₂ + H₂O`
    - Multiple conditions: `CH₃CH₂OH —(গাঢ় H₂SO₄, 170°C)→ CH₂=CH₂ + H₂O`
    - Reversible reaction: `NH₃ + H₂O ⇌ NH₄⁺ + OH⁻`
- **Organic, bonding, thermo & physical chemistry symbols:**
  - Bonds: `–` (or `-`), `=`, `≡` (e.g. `CH₃–CO–CH₃`, `CH₂=CH₂`, `HC≡CH`).
  - Hybridization & orbitals: `sp³`, `sp²`, `sp`, `sp³d`, `sp³d²`, `d²sp³`, `σ`, `π`.
  - Constants & notation: `°`, `°C`, `Å`, `±`, `≥`, `≤`, `≠`, `∝`, `×`, `÷`, `∴`, `√`, `α`, `β`, `γ`, `λ`, `ν`, `ν̄`, `μ`, `ρ`, `η`, `ε`, `π`, `ΔH`, `ΔG`, `ΔS`, `ΔE`, `E°`, `K_p`, `K_c`, `K_a`, `K_b`, `K_w`, `K_sp`, `pK_a`, `pK_b`, `pH`, `pOH`, `X_CO₂`, `c̄`, `t₁/₂`.
  - Isotopes: `¹⁴₆C`, `²³⁵₉₂U`, `¹₁H`, `²₁H`, `³₁H`, `¹⁶₈O`.
  - Fractions in equations: inline with `/` and parentheses for clarity, e.g. `d = PM/RT`, `M = dRT/P`, `S = (m × 1000)/(M × V)`, `X_CO₂ = (0.573/44) / (1.032/32 + 0.573/44) = 0.2876`, `c̄ = √(8RT/(πM))`.
- **In `information_twist`:** if a `➤` bullet contains numbered sub-items or multi-line items, keep them inside that single bullet's `raw_text` joined cleanly with `; ` or space (do NOT split unless there is a separate `➤`).
- **Optional review flags (add ONLY when applicable):**
  - `"pen_note": "..."`: meaningful handwritten text written by a student next to a fact. Copy what is written; NEVER put handwritten text into `raw_text`.
  - `"uncertain": true, "uncertain_reason": "..."`: when a word/symbol/formula/number is blurry or appears to be a printed typo in the book (e.g., `(NH₄)CO₃` missing subscript `2`, or `H² > N² > CO²` instead of `H₂ > N₂ > CO₂`, or `10¹⁸` instead of `10⁻¹⁸`). Transcribe what is printed and explain briefly.

### Tables
- `heading`: title without leading `◈` or trailing `:`/`ঃ` (applies to both `◈ ...` headings and pink ribbon table titles like `একত্রে সব গুরুত্বপূর্ণ বিক্রিয়া`).
- `columns`: header row list. If a table has no printed header row (e.g. `একত্রে সকল ধ্রুবক/মান` or `একত্রে সব গুরুত্বপূর্ণ সমীকরণ`), supply clean descriptive headers like `["বিষয়", "মান"]` or `["সমীকরণ", "পরিচয়/ব্যাখ্যা"]`.
- `rows`: list of lists, each **strictly the same length as `columns`**, with **ZERO empty cells**.
- **Paired 4-column tables** (`বিষয় | তথ্য | বিষয় | তথ্য`, `ঘটনা | তাপমাত্রা | ঘটনা | তাপমাত্রা`, `টয়লেট্রিজ/প্রসাধনী সামগ্রী | মূল উপাদান | টয়লেট্রিজ/প্রসাধনী সামগ্রী | মূল উপাদান`, etc.):
  - **Unfold into a single 2-column table** (e.g. `columns: ["বিষয়", "তথ্য"]`), putting all left-half rows top→bottom first, then all right-half rows top→bottom! Skip any blank trailing slot on the right half.
- **Intentionally blank cells in multi-column tables** (e.g., blank catalyst or blank description column): fill with `"—"` so no cell is empty.
- **Merged cells spanning multiple rows**: repeat the merged value in every row it covers.
- **Leading decorative diamond bullets (`✦`, `♦`) inside table cells**: strip them cleanly.
- **Table continuing at the top of a page from the previous page** (no new `◈` or ribbon heading above it, even if column headers repeat): set `"heading": null` and use the **exact same `columns` array** as the previous page's table so `facts_builder.py` merges it seamlessly.
- **Side-by-side distinct tables** → separate `table` blocks, left first.
- A row with pen notes or uncertain text → `{"cells": [...], "pen_note": "..."}` or `{"cells": [...], "uncertain": true, "uncertain_reason": "..."}`.

## Ignore
Pen ticks (`✓`), circles, slashes/cross-outs on numbers, underlines, highlights, stars; CamScanner logo; page header/footer ("মেডিকেল Final Touch", "উন্মেষ ...", "সংস্পর্শে স্বপ্নের বিকাশ..."); vertical side tab (`রসায়ন ১ম পত্র` / `রসায়ন ২য় পত্র`); decorative quotes at the bottom of pages.

## Never
- Never guess or silently "fix" a printed typo from your own knowledge during transcription; transcribe what is printed and set `"uncertain": true` + `"uncertain_reason"`.
- Never skip a fact. Every printed number must appear in sequence.
- Never use `$` LaTeX delimiters anywhere.
- Never create MCQs or questions.

## Self-check before finishing each page
1. Printed fact numbers run continuously without gaps or missing numbers.
2. Every block has all 8 required keys (`kind, heading, author, chapter_no, chapter_title, facts, columns, rows`).
3. Every table row length matches `columns` and has no empty cells.
4. No `$` LaTeX delimiters anywhere.
5. Brackets `()` and `[]` are balanced in every fact/cell (unless literally printed unbalanced, in which case flag `uncertain: true`).
6. Valid UTF-8 JSON with `ensure_ascii=False` (Bengali written directly, not `\u0985`).
