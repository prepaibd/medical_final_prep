# Plan — Biology MCQ creation in 9 sessions

## Context
The biology raw facts are already extracted: `raw_facts/biology/_facts.json` has **5,923 facts in 28 sets** (104 pages, 6 problems, 34 items flagged for review: 30 `uncertain` + 5 `pen_note`). That is 12 botany chapters + Botany Rapid Review (উদ্ভিদবিজ্ঞান = ১ম পত্র) and 14 zoology chapters (ch02 is split into হাইড্রা / ঘাসফড়িং / রুই মাছ) + Zoology Rapid Review (প্রাণিবিজ্ঞান = ২য় পত্র). The only biology MCQs so far are 10 demo questions in `data/biology/botany_ch01.json`.
The goal is exam-standard Bengali MAT/DAT MCQs for every fact (1 MCQ per fact or table row), using the same workflow as GK, Chemistry and Physics. Biology is about 1.6× the size of physics, so it takes **9 sessions** of about 500–750 facts (5–7 parts) each. Botany comes first (S1–S4), then zoology (S5–S9).

## Corpus summary
| Set | Facts | Set | Facts |
|---|---:|---|---:|
| B ch01 কোষ ও এর গঠন | 189 | Z ch01 প্রাণীর বিভিন্নতা ও শ্রেণিবিন্যাস | 191 |
| B ch02 কোষ বিভাজন | 140 | Z ch02_1 প্রাণির পরিচিতি: হাইড্রা | 143 |
| B ch03 কোষ রসায়ন | 161 | Z ch02_2 প্রাণির পরিচিতি: ঘাসফড়িং | 175 |
| B ch04 অণুজীব | 228 | Z ch02_3 প্রাণির পরিচিতি: রুই মাছ | 140 |
| B ch05 শৈবাল ও ছত্রাক | 204 | Z ch03 পরিপাক ও শোষণ | 282 |
| B ch06 ব্রায়োফাইটা ও টেরিডোফাইটা | 124 | Z ch04 রক্ত সংবহন | 260 |
| B ch07 নগ্নবীজী ও আবৃতবীজী উদ্ভিদ | 179 | Z ch05 শ্বসন ও শ্বাসক্রিয়া | 163 |
| B ch08 টিস্যু ও টিস্যুতন্ত্র | 179 | Z ch06 বর্জ্য ও নিষ্কাশন | 181 |
| B ch09 উদ্ভিদ শারীরতত্ত্ব | 270 | Z ch07 চলন ও অঙ্গচালনা | 250 |
| B ch10 উদ্ভিদ প্রজনন | 147 | Z ch08 সমন্বয় ও নিয়ন্ত্রণ | 338 |
| B ch11 জীব প্রযুক্তি | 233 | Z ch09 মানব জীবনের ধারাবাহিকতা | 203 |
| B ch12 জীবের পরিবেশ, বিস্তার ও সংরক্ষণ | 204 | Z ch10 মানবদেহের প্রতিরক্ষা (ইমিউনিটি) | 214 |
| B Rapid Review (17 tables, R1–R17) | 300 | Z ch11 জিনতত্ত্ব ও বিবর্তন | 250 |
| | | Z ch12 প্রাণির আচরণ | 142 |
| | | Z Rapid Review (19 tables, R1–R19; R1 = 111 rows) | 433 |
| **Botany total** | **2,558** | **Zoology total** | **3,365** |

Sections: 4,056 reference-book facts (হাসান স্যার for botany, আজমল স্যার for zoology), 872 extra-writers facts, 83 আপডেট ইনফো, 179 ইনফরমেশন টুইস্ট, 733 Rapid Review table rows, and 680 facts with exam tags. There are **no গাণিতিক সমস্যাবলি**. Instead, the facts that need a teacher check are genetics ratios and crosses, numerical values (chromosome numbers, ATP counts, normal blood values), আপডেট ইনফো and twist boxes.

Known problems in the source (handled in the S1 setup):
- `botany_ch09`: printed fact number ১৭২ appears twice (both facts are kept; the second one gets a distinct `fact_no`).
- `botany_ch01` ১১: unbalanced brackets (`i) ii) iii)` list markers, which is a false positive).
- `botany_rapid_review` R12.11, R12.13, R12.17, R12.18: a table cell is empty. Test only the filled columns and never write "—" as an option.
- 30 `uncertain` facts (OCR doubts, for example মনেলিন, ≤ ১০ টি, β-অ্যামাইলেজ, গুয়ান-18, <১%, পেলোফিলাস/হেলোফিলাস, the Rh genotypes, rrYY) and 5 `pen_note`s (pen notes are ignored; printed text only).

## Session schedule
Part size is 150 (`--balanced`). Rapid Review is split by table (`--table-aligned`), never in the middle of a table. Run at most 5 subagents at a time. A session with 6–7 parts runs in two waves.

| Session | Sets (chapter_id) | Facts | Parts |
|---|---|---:|---|
| **1** | Setup + `botany_ch01` (pilot) → `botany_ch02`, `botany_ch03` | 490 | 2 + 1 + 2 = 5 |
| **2** | `botany_ch04`–`botany_ch07` | 735 | 2 + 2 + 1 + 2 = 7 |
| **3** | `botany_ch08`–`botany_ch10` | 596 | 2 + 2 + 1 = 5 |
| **4** | `botany_ch11`, `botany_ch12`, `botany_rapid_review` | 737 | 2 + 2 + 2 = 6 |
| **5** | `zoology_ch01`, `zoology_ch02_1`, `zoology_ch02_2`, `zoology_ch02_3` | 649 | 2 + 1 + 2 + 1 = 6 |
| **6** | `zoology_ch03`–`zoology_ch05` | 705 | 2 + 2 + 2 = 6 |
| **7** | `zoology_ch06`–`zoology_ch08` | 769 | 2 + 2 + 3 = 7 |
| **8** | `zoology_ch09`–`zoology_ch11` | 667 | 2 + 2 + 2 = 6 |
| **9** | `zoology_ch12` + `zoology_rapid_review` + final checks | 575 | 1 + 3 = 4 |

The exact part counts come from `prepare`. If it gives a different split, follow the `_work` files, not this table. If a session hits the usage limit, finish the missing parts in a short session **Nb**. Parts are saved one file each, so work resumes and is never redone.

## Session 1 only: setup (Phase A)
1. **Prompt:** create `pipeline/prompts/mcq_biology.md` from `pipeline/prompts/mcq_physics.md`. Keep the source-of-truth, distractor, বহুপদী, answer-balance, author-attribution and twist-box rules, and the **book answer wins** rule (no corrections, no `correction` notes). Replace the physics rules with biology ones:
   - Scientific names, genus and species, exactly as printed (Genus capitalised, the book's spelling even if unusual, e.g. `Minivirus`, `Achinete`). English terms with a Bengali gloss keep both forms as printed.
   - Formulas, subscripts and Greek letters in Unicode (C₆H₁₂O₆, Ca₃(PO₄)₂, CO₂, α₁, β), never LaTeX.
   - Genetics: genotypes keep their exact letter case (rrYY ≠ RrYy). Ratio distractors are the classic Mendelian confusers (9:3:3:1 ↔ 3:1, 1:2:1, 9:7, 12:3:1, 1:1:1:1). Cross questions get a step-by-step explanation.
   - Rapid Review tables: distractors come from other rows of the same table (an organelle ↔ another organelle, a hormone ↔ another hormone).
   - There are no numerical problems. Remove the গাণিতিক section and keep the "values in the same unit" rule for normal values (blood pressure, RBC count, pH, chromosome numbers).
2. **Tooling (`pipeline/03b_mcq_tools.py`):** confirm that `biology` works in `prepare`, `assemble` and `verify`. Check the paper labels (উদ্ভিদবিজ্ঞান / প্রাণিবিজ্ঞান, or জীববিজ্ঞান ১ম/২য় পত্র to match physics), the `chapter_no` and order of `zoology_ch02_1/2/3`, and the question id prefix. Make the duplicate ১৭২ in `botany_ch09` get unique ids. Run the hygiene checks (LATEX, BRACKETS, unit/subscript normalisation) for biology too.
3. **Resolve the flagged facts:** for each of the 30 `uncertain` facts, look at `rendered_pages/biology/page_NNN.jpg` and add a `resolution` with the printed reading, or add `skip_mcq` with a reason if it cannot be read. Otherwise `prepare` drops them as not eligible. Put any non-testable stubs into `SKIP_FACTS` with a reason. Then rebuild `_facts.json` with `02b_build_facts.py`.
4. `prepare --subject biology --balanced --table-aligned` → `data/biology/_work/*.facts.json` for all 28 sets, done once.
5. **Pilot:** `botany_ch01` alone → assemble + verify → about 25 MCQs sampled for a teacher review → **the user checks it in the app**. The 10-question demo file is overwritten. After the user's OK, do ch02–ch03 in the same session.

## How the options are chosen (goes into `mcq_biology.md`)
- **Correct option:** always the printed fact. Nothing comes from outside the book.
- **Wrong options:** 3 real, same-kind confusers, picked first from other facts or rows of the same chapter or table:
  - Organelle or cell part → other real organelles (মাইটোকন্ড্রিয়া ↔ প্লাস্টিড, রাইবোজোম, গলজি বডি)
  - Organism or example → organisms of the same group or rank (an alga ↔ other algae, never a mammal)
  - Taxonomic rank (Kingdom/Phylum/Class/Order) → other taxa of the same rank
  - Scientist, discovery or year → other scientists or years from the same chapter (Robert Hooke ↔ Leeuwenhoek, Schleiden, Schwann)
  - Enzyme, hormone, vitamin or disease → the same category, ideally from the same organ or gland
  - Phase or stage (mitosis, meiosis, cycles) → neighbouring phases of the same process (প্রো-মেটাফেজ ↔ প্রোফেজ, মেটাফেজ, অ্যানাফেজ)
  - Number (chromosome count, ATP yield, normal value) → near values in the same unit
  - Genetics ratio or genotype → classic Mendelian confusers or a swapped dominance
  - Tissue, organ or location → other real locations in the same system
  - A list of 2–4 items → বহুপদী (i, ii, iii). "কোনটি নয়" → the 3 true items become the distractors.
- **Never:** invented organisms or terms, সবগুলো or কোনোটিই নয়, a distractor that is also true somewhere in the chapter, or another author's differing value (that would give two keys).
- **Checks:** all 4 options have the same kind, format and similar length (all scientific names, or all Bengali names). The correct letter is spread about 25% each over a/b/c/d. `verify` flags DISTRACTOR?, KEY? and GIVEAWAY?, then a teacher-style review fixes the real problems.

## Steps for every session (the same loop)
1. Read **only** this plan (its tracker) and `pipeline/prompts/mcq_biology.md`. Do not reread the physics, chemistry or GK plans or the reports.
2. Launch one subagent per part, at most 5 at a time. Each one reads `data/biology/_work/<cid>.facts.json` (its own part) and writes `data/biology/_parts/<cid>__p<n>.json`, then replies with **one line** (count and any doubts). No JSON goes into the chat.
3. `.venv/bin/python pipeline/03b_mcq_tools.py assemble --subject biology --chapter <cid>`, then `verify` for each chapter. Read only the flag lines in `data/biology/_mcq_report.md` (with grep), not the whole report.
4. Fix the real flags in `_parts`, then assemble and verify again. Every আপডেট ইনফো MCQ, every twist-box MCQ and every genetics ratio or cross MCQ gets a teacher check (a single correct key, the printed value, no cross-fact conflicts).
5. Run `.venv/bin/python pipeline/04_validate_and_index.py` to rebuild `data/catalog.json`.
6. Update the **progress tracker** below and the project-state memory: sets done, question counts, book answers kept as printed, and open questions for the user.

## Progress tracker (updated at the end of each session)
- [x] S1: setup (`mcq_biology.md`, `03b_mcq_tools.py` biology authors, all 30 `uncertain` visually resolved, `botany_ch09` dup `১৭২` → `১৭২_২`, `_facts.json` rebuilt & all 28 sets prepared) + `botany_ch01` (189), `botany_ch02` (140), `botany_ch03` (161) — **490 MCQs, 0 flags** (`single: 394, বহুপদী: 96`; `a=123, b=123, c=119, d=125`). Book spellings kept verbatim (`মন্যালেলিন`, `পুরস্কা` → stem `'পুরস্কার'`, `৪ - ১০ টি`, `নাভিরজ্জু ও থলির মাঝে`, `[DAT: 09-08]`).
- [x] S2: `botany_ch04` (228), `botany_ch05` (204), `botany_ch06` (124), `botany_ch07` (179) — **735 MCQs, 0 real flags** (`single: 596, বহুপদী: 139`; `a=185, b=187, c=180, d=183`; 11 heuristic false positives in `botany_ch07` on negative/multi-value stems). Book spellings kept verbatim (`Minivirus`, `Achinete (অ্যাকাইনিটি)`, `পোডোজেনেসিসে`, `উদ্ভিদে উদ্ভিদে` → stem `'উদ্ভিদে'`, `ধুতুরা`/`সরিষা`, `উপপত্রমুক্ত`). Catalog rebuilt (`81` chapters, `12,116` questions).
- [x] S3: `botany_ch08` (179), `botany_ch09` (270), `botany_ch10` (147) — **596 MCQs, 0 real flags** (`single: 479, বহুপদী: 117`; `a=150, b=151, c=145, d=150`; heuristic-only `KEY?`/stoichiometry notes). Book spellings kept verbatim (`Anisocyte`, `M.F.X Bichat`, `সমপার্শ্বীয় বদ্ধ` for sunflower, `টিস্যুর ক্লোরোপ্লাস্টে`, `১৭২_২`, `NADPH₂` in ETS, `20 kcal` in glycolysis, `Ca⁺⁺`, `B-10`, `Peperomia` 16-nucleate).
- [x] S4: `botany_ch11` (233), `botany_ch12` (204), `botany_rapid_review` (300) — **737 MCQs, 0 real flags** (`single: 602, বহুপদী: 135`; `a=188, b=184, c=181, d=184`; all 4 empty-cell rows `R12.11`/`R12.13`/`R12.17`/`R12.18` tested filled columns only). Book spellings kept verbatim (`Human α antitrypsin`, `ওয়ান-18`, `অ্যামনিওসিস পদ্ধতি`, `C12 esterase inhibitor`, `১%`, `পোলোকিলাস উদ্ভিদ`, `হোলোবিলাস উদ্ভিদ`, `আর্মাডিলো → আফ্রিকা`, `Miosis`, `পেকটিন`). **All Botany complete (2,558 MCQs).** Catalog rebuilt (`87` chapters, `13,449` questions).
- [x] S5: `zoology_ch01` (191), `zoology_ch02_1` (143), `zoology_ch02_2` (175), `zoology_ch02_3` (140) — **649 MCQs, 0 real flags** (`single: 517, বহুপদী: 132`; `a=166, b=161, c=160, d=162`; phrasing-only `KEY?` heuristics; `zoology_ch02_1` `১১৩` rephrased to remove `GIVEAWAY?` flag; `১৩৫` tested printed symbiosis types/signs/examples only).
- [x] S6: `zoology_ch03` (282), `zoology_ch04` (260), `zoology_ch05` (163) — **705 MCQs, 0 real flags** (`single: 570, বহুপদী: 135`; `a=175, b=180, c=174, d=176`; `zoology_ch04` `১০০` fixed to remove `GIVEAWAY?`; heuristic-only `KEY?`/`DISTRACTOR?`/`GIVEAWAY?` false positives on contrast/substring items). Catalog rebuilt (`94` chapters, `14,803` questions).
- [x] S7: `zoology_ch06` (181), `zoology_ch07` (250), `zoology_ch08` (338) — **769 MCQs, 0 real flags** (`single: 635, বহুপদী: 134`; `a=195, b=192, c=191, d=191`; soft flags = reworded keys and deliberate "নয়"/trap items). Book conflicts kept off each other's options: water reabsorption PCT 60% (৮১) vs Henle 70% (৮২) vs DCT (T-04); bones at birth ২৭০ (২১১/২৪৩) vs ৩০০ (২১৬); skull ২৯, vertebrae ৩৩, Ca ৯৭% as printed; `১ মিলি` shortest axon, `656` → ৬৫৬টি; `ch08` ২৩৪/২৪৯/২৬৮/২৮৮/৩২৯ book keys kept.
- [x] S8: `zoology_ch09` (203), `zoology_ch10` (214), `zoology_ch11` (250) — **667 MCQs, 0 real flags** (`single: 554, বহুপদী: 113`; `a=169, b=166, c=167, d=165`). Genetics/update/twist teacher check done: all ratio keys printed (৯:৭ complementary & dual recessive, ১৩:৩ dominant epistasis, ১:২:১ incomplete & co-dominance), 13:3 kept out of the 9:7 item; `ch11` T-02 distractor `TT × tt` → `TT × TT` (avoid 2nd key). Book keys kept: renal medulla ← এক্টোডার্ম (১৯৩), gonads ← এন্ডোডার্ম (১৯৮), plague vaccine live (২০৪) vs killed (১৪১), epididymis ৫-৬ m vs ৪-৬ m.
- [x] S9: `zoology_ch12` (142), `zoology_rapid_review` (433, 3 table-aligned parts) — **575 MCQs, 0 real flags** (`single: 467, বহুপদী: 108`). Book keys kept: Tinbergen father of ethology, ঋণাত্মক থিগমোট্যাক্সিস, `অভিপ্রয়ান`, R2.13 duodenum "U", R2.18 oval RBC, R15.05 `থেরাসিক ডাক্ট`, R19.05 `Annnelida` (stem spelled Annelida), Porifera smallest phylum, Sartorius largest muscle, gibbon smallest monkey. **Final:** `verify --subject biology` = **5,923 Qs = 5,923 facts** across 28 sets (`single: 4,814, বহুপদী: 1,109`; `a=1496, b=1487, c=1461, d=1479`), 0 LATEX/BRACKETS/PLACEHOLDER/DUP; 196 soft flags (142 `KEY?` rewordings, 50 `DISTRACTOR?` on "নয়"/trap items, 4 old `GIVEAWAY?` in botany_ch09/zoology_ch03). Catalog rebuilt (`102` chapters, `16,814` questions). Port-8001 check: `/api/catalog` lists 28 biology sets (13 botany, 15 zoology); `botany_ch03`, `zoology_ch11`, `zoology_rapid_review` load via the chapter API (Practice/Test UI not clicked through). **All Biology complete.** Book-vs-standard and self-contradicting facts: user decided (2026-12-14) to keep the book answers; listed for later review in `data/biology/_book_answers_review.md`, and as the **রিভিউ দরকার** queue (39 questions, reason on each card) in the app's বিশেষজ্ঞ রিভিউ page (`data/biology/_review/needs_review.json`).

## Files
- New: `pipeline/prompts/mcq_biology.md`
- Changed: `pipeline/03b_mcq_tools.py` (biology support, SKIP_FACTS), `raw_facts/biology/*` (`resolution` / `skip_mcq` on flagged facts)
- Output: `data/biology/_work/`, `data/biology/_parts/`, `data/biology/<cid>.json`, `data/catalog.json`

## Verification
- Per chapter: `verify` shows 100% coverage (questions = eligible facts), 0 LATEX, BRACKETS, PLACEHOLDER or DUP-OPTION flags, and an a/b/c/d answer balance within 21–29%.
- After session 9: `verify --subject biology` across all 28 sets, then `04_validate_and_index.py`. Start `.venv/bin/uvicorn app.main:app --port 8001` and check that `/api/catalog` lists 28 biology sets (13 botany, 15 zoology). Try one botany chapter, one genetics-heavy chapter (`zoology_ch11`) and one Rapid Review set in Practice and Test modes.

## Kickoff line to paste at the start of each session
`Biology MCQ session N: follow BIOLOGY_MCQ_PLAN.md, do only the sets listed for session N, and update its tracker at the end.`
