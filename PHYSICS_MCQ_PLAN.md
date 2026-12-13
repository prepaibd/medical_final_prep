# Plan — Physics MCQ creation in 5 sessions

## Context
The physics raw facts are already extracted and verified: `raw_facts/physics/_facts.json` has **3,627 facts in 23 sets** (80 pages, 0 problems, 59 items flagged for review). That is 21 chapters plus 2 Rapid Review sets. The only physics MCQs so far are 8 demo questions in `data/physics/paper1_ch01.json`.
The goal is exam-standard Bengali MAT/DAT MCQs for every fact (1 MCQ per fact or table row), using the same workflow as GK and Chemistry. To save tokens, each session does **at most 5 chapters**: 4 chapter sessions, plus a **5th session** for the last chapter and both Rapid Reviews.

## Corpus summary
| Set | Facts | Set | Facts |
|---|---:|---|---:|
| P1 ch01 ভৌত জগৎ ও পরিমাপ | 151 | P2 ch01 তাপগতিবিদ্যা | 115 |
| P1 ch02 ভেক্টর | 108 | P2 ch02 স্থির তড়িৎ | 117 |
| P1 ch03 গতিবিদ্যা | 85 | P2 ch03 চল তড়িৎ | 118 |
| P1 ch04 নিউটনিয়ান বলবিদ্যা | 129 | P2 ch04 তড়িৎ প্রবাহের চৌম্বক ক্রিয়া ও চুম্বকত্ব | 135 |
| P1 ch05 কাজ, শক্তি ও ক্ষমতা | 111 | P2 ch05 তড়িৎ চৌম্বক আবেশ ও পরিবর্তী প্রবাহ | 74 |
| P1 ch06 মহাকর্ষ ও অভিকর্ষ | 117 | P2 ch06 জ্যামিতিক আলোকবিজ্ঞান | 140 |
| P1 ch07 পদার্থের গাঠনিক ধর্ম | 149 | P2 ch07 ভৌত আলোকবিজ্ঞান | 130 |
| P1 ch08 পর্যাবৃত্ত গতি | 119 | P2 ch08 আধুনিক পদার্থবিজ্ঞানের সূচনা | 105 |
| P1 ch09 তরঙ্গ | 133 | P2 ch09 পরমাণু মডেল ও নিউক্লিয়ার পদার্থবিজ্ঞান | 140 |
| P1 ch10 আদর্শ গ্যাস ও গ্যাসের গতিতত্ত্ব | 157 | P2 ch10 সেমিকন্ডাক্টর ও ইলেকট্রনিক্স | 122 |
| P1 Rapid Review (32 tables in total) | 533 | P2 ch11 জ্যোতির্বিদ্যা | 142 |
| | | P2 Rapid Review | 497 |

Special content: 123 গাণিতিক সমস্যাবলি facts (numerical problems), 88 আপডেট ইনফো facts, 414 facts with exam tags, 59 `pen_note` items (ignored; printed text only, as in GK and Chemistry).

## Session schedule

| Session | Sets (chapter_id) | Facts | Parts (about 150 facts each) |
|---|---|---:|---|
| **1** | Setup + `paper1_ch01` (pilot) → `paper1_ch02`–`ch05` | 584 | 5 × 1 part |
| **2** | `paper1_ch06`–`paper1_ch10` | 675 | 5 × 1 part (ch10 = 157, one part) |
| **3** | `paper2_ch01`–`paper2_ch05` | 559 | 5 × 1 part |
| **4** | `paper2_ch06`–`paper2_ch10` | 637 | 5 × 1 part |
| **5** | `paper2_ch11` + `paper1_rapid_review` + `paper2_rapid_review` | 1,172 | 1 + 4 + 4 parts (split by table, never mid-table) |

Session 5 is about twice as heavy as the others. If it hits the usage limit, finish the missing parts in a short session **5b**. Parts are saved one file each, so work resumes and is never redone.

## Session 1 only: setup (Phase A)
1. **Prompt:** create `pipeline/prompts/mcq_physics.md` from `pipeline/prompts/mcq_chemistry.md`. Keep the source-of-truth, distractor, বহুপদী and answer-balance rules. Replace the chemistry rules with physics ones:
   - Units and symbols in Unicode (m s⁻², N m², Ω, μ, λ, ×10⁻³), never LaTeX. SI units must be exactly as printed.
   - Formula facts: distractors are real confusers (a wrong power, swapped variable, missing factor such as ½, 2π, or √), never invented formulas.
   - গাণিতিক সমস্যাবলি: the key is the printed answer. Distractors are typical calculation traps (wrong unit conversion, a missed square, a sign error). The explanation shows the working step by step.
   - Scientist and discovery facts (Rapid Review T1): distractors are other real scientists from the same table.
   - Author attribution (ইসহাক স্যার etc.) where the books differ, and the twist-box rules, as in chemistry.
2. **Tooling (`pipeline/03b_mcq_tools.py`):** confirm that `physics` is in `SUBJECT_MAP`. Make the unit normalization and the "chemistry hygiene" checks in `verify` work for physics too (the LATEX, BRACKETS and MATH-EXPL flags). Add any non-testable stubs found in the 59 flagged items to `SKIP_FACTS` with a reason.
3. `prepare --subject physics --balanced --table-aligned` → `data/physics/_work/*.facts.json` for all 23 sets, done once.
4. **Pilot:** `paper1_ch01` alone → assemble + verify → about 25 MCQs sampled for a teacher review → **user checks it in the app**. The 8-question demo file is overwritten. After the user's OK, do ch02–ch05 in the same session.

## How the options are chosen (goes into `mcq_physics.md`)
- **Correct option:** always the printed fact. Nothing comes from outside the book.
- **Wrong options:** 3 real, same-kind confusers, picked first from other facts or rows of the same chapter or table:
  - Instrument or term → real neighbouring instruments (স্ফিগমোম্যানোমিটার ↔ ম্যানোমিটার, ব্যারোমিটার, হাইগ্রোমিটার)
  - Unit or dimension → near dimensions ([ML²T⁻²] ↔ [MLT⁻²], [ML²T⁻³], [ML⁻¹T⁻²])
  - Formula → a classic slip (T = 2π√(l/g) ↔ 2π√(g/l), π√(l/g), 2π(l/g))
  - Constant or value → same unit, a wrong power of ten or a neighbouring constant
  - Numerical problem → calculation traps (forgot the square, cm→m slip, ×2 or ½, sign error)
  - Scientist or discovery → other scientists in the same Rapid Review table
  - Order or comparison → swapped orders of the same series
  - A list of 2–4 items → বহুপদী (i, ii, iii); "কোনটি নয়" → the 3 true items become the distractors
- **Never:** invented items, সবগুলো or কোনোটিই নয়, a distractor that is also true somewhere in the chapter, or another author's differing value (that would make two keys).
- **Checks:** all 4 options have the same unit, format and similar length. The correct letter is spread about 25% each over a/b/c/d. `verify` flags DISTRACTOR?, KEY? and GIVEAWAY?, then a teacher-style review fixes the real problems.

## Steps for every session (the same loop)
1. Read **only** this plan (its tracker) and `pipeline/prompts/mcq_physics.md`. Do not reread the chemistry or GK plans or the reports.
2. Launch one subagent per part, at most 5 at a time. Each one reads `data/physics/_work/<cid>.facts.json` and writes `data/physics/_parts/<cid>__p<n>.json`, then replies with **one line** (count and any doubts). No JSON goes into the chat.
3. `.venv/bin/python pipeline/03b_mcq_tools.py assemble --subject physics --chapter <cid>`, then `verify` for each chapter. Read only the flag lines in `data/physics/_mcq_report.md` (with grep), not the whole report.
4. Fix the real flags in `_parts`, then assemble and verify again. Every numerical problem MCQ and every আপডেট ইনফো MCQ gets a teacher check (arithmetic, units, a single correct key).
5. Run `.venv/bin/python pipeline/04_validate_and_index.py` to rebuild `data/catalog.json`.
6. Update the **progress tracker** below and the project-state memory: sets done, question counts, open questions for the user.

## Progress tracker (updated at the end of each session)
- [x] S1: setup + pilot ch01 (151 Qs) done. S1b DONE 2026-12-13: P1 ch02–05 = 433 Qs (ch02 108, ch03 85, ch04 129, ch05 111; 1 part each), 100% coverage, 368 single / 65 বহুপদী, answers a108 b108 c108 d109. verify: 0 LATEX/BRACKETS/PLACEHOLDER/DUP-OPTION; 20 soft flags all false positives (paraphrase/spelling KEY?). Teacher check: all 41 গাণিতিক + 21 আপডেট ইনফো Qs re-worked, all OK. Fixed: ch03 ২৩ vague distractor (→ "সর্বোচ্চ উচ্চতায় পৌঁছানো পর্যন্ত অনুভূমিক দূরত্ব"); ch02 ৪৫ stem giveaway reworded. catalog rebuilt.
  - Book answer kept as printed (no corrections, per user rule): ch03 ৩৭ Newton + গিনি-পালক = ১ম সূত্র; ch02 ৪১ ∇⃗×(φA⃗)=φ∇⃗×A⃗ (∇⃗φ×A⃗ term kept out of options); ch04 ২৪ (ক্ষুদ্র ভর/ক্ষুদ্র ত্বরণ), ২৫ (গতি ও দ্রুতির জন্য বল); ch04 ২০ vs ১১২/১১৪ conflicting force ratios — no cross-fact values used as distractors; ch05 ১০২ মহাকর্ষ বলের কাজ সর্বদা ঋণাত্মক; ch05 ০২/৭৩ differ on the 0° case (neither used as the other's distractor); ch05 ১১/১০৩ duplicate fact (2mgR/3) → two similar Qs.
- [x] S2: P1 ch06–10 DONE 2026-12-13 — 675 Qs (ch06 117, ch07 149, ch08 119, ch09 133, ch10 157; 1 part each), 100% coverage, 564 single / 111 বহুপদী, answers a170 b167 c170 d168. verify: 0 LATEX/BRACKETS/PLACEHOLDER/DUP-OPTION; 30 soft flags all false positives (paraphrase KEY?, intentional sign/half traps). Teacher check: all 32 গাণিতিক + 37 আপডেট ইনফো Qs re-worked, all OK. Fixed: ch08 ১০০ (invented sinθ(r)/(λ) distractors → sinθ(x), sinθ(x, t), cosθ(x)). catalog rebuilt.
  - RESOLVED by the user 2026-12-13: always keep the book's answer (the admission committee follows the book); no `correction` notes. Items kept as printed: ch07 T-04 সমপ্রবাহ/স্থির প্রবাহ definitions reversed vs usual convention; ch07 ১১২ "তৈল ও রং" zero viscosity (probably তৈলরং, cf. ১২২); ch06 ৫৪ triangle CG = angle-bisector point (standard: medians); ch06 ৬১ polar satellite best for phone calls (ভূ-স্থির kept out of options); ch08 ৭৫ pendulum path সরলরৈখিক; ch10 ১৩৬/১৩৭ (linear triatomic 7, CO₂ DOF 6) conflict with ১৩৪/T-05 = 5 — only the non-conflicting halves are tested.
  - (ch02–05 catch-up done in S1b, see S1 line.)
- [x] S3: P2 ch01–05 DONE 2026-12-13 — 559 Qs (ch01 115, ch02 117, ch03 118, ch04 135, ch05 74; 1 part each), 100% coverage, 469 single / 90 বহুপদী, answers a139 b141 c141 d138. verify: 0 LATEX/BRACKETS/PLACEHOLDER/DUP-OPTION; 14 soft flags = 13 false positives (paraphrase/spelling KEY?) + 1 real GIVEAWAY (fixed, below). Teacher check: all 21 গাণিতিক + 12 আপডেট ইনফো Qs re-worked, all OK. Fixed: P2 ch01 ৫৩ giveaway ("বাষ্পীয় ইঞ্জিনে" → "স্টিম ইঞ্জিনে"). catalog rebuilt (physics total 1,818).
  - Book answer kept as printed: P2 ch01 ৬৭ (ΔS = 0 for slow isothermal + adiabatic), ১০০ (Joule's statement = special form of সমোষ্ণ); ch01 ৫৫/১০২ engine efficiency 30% vs 50% (neither used as the other's distractor); ch02 ০৮ (উত্তল তলে), ৬৫ (σ/(2ε₀)); ch02 ১০৯ vs T-02 (অভ্র vs তড়িৎ বিশ্লেষক ধারক — kept apart; T-02 tests only কাগজ ধারক), T-06 tests only vacuum = 1.00 (air value differs by author); ch03 ১০৯ α = 0.001°C⁻¹ (exact 0.00111), ১১১ ধ্রুব কারেন্ট উৎস, ৯৮ CGS conductivity Ω⁻¹; ch03 ১০৫/১০৭ and ৭১/৮৮ duplicate facts → two differently worded Qs; ch04 ৪৬/১০৫ axis angle 18° vs 11.5°, ১১৭/T-04 domain size, ৯৯/১০০ tape-ribbon magnet (ভিকালয় vs সিরামিক) — conflicting values never used as each other's distractors; ch04 ২৯ tests only I, A, N (book also lists B); ch05 ২৩ (২টি সূত্র; "৩টি" kept out because of ৬২), ৬৫ (90%), ৬৬ (হ্রাস পায়), ১৩ (বামাবর্তী).
- [x] S4: P2 ch06–10 DONE 2026-12-13 — 637 Qs (ch06 140, ch07 130, ch08 105, ch09 140, ch10 122; 1 part each), 100% coverage, 524 single / 113 বহুপদী, answers a158 b160 c159 d160. verify: 0 flags across all 5 chapters (6 expected TWIST-CONTRAST info notes). Teacher check: all 23 গাণিতিক + 8 আপডেট ইনফো Qs re-worked, all OK. catalog rebuilt (physics total 2,455 in 20 sets).
  - Book answer kept as printed / cross-fact conflicts kept non-overlapping: ch06 ৯৯ (1.8 গুণ verbatim), ৩০/৩১/১৩১ per verified resolutions, ৭১ vs ৯৬ & ১১৭ vs ১১৮ kept distinct without cross-distractors; ch07 ৪৪ (অপবর্তন ← ব্যতিচার), ৫৮ (সাদা আলোর উৎস), ৩৫/৭৮/১১৫ vs ১০০ (তরঙ্গ তত্ত্ব vs তড়িৎ চুম্বকীয় তত্ত্ব), ১৫/১৭ overlapping ranges kept apart; ch08 ০১/১২ distinct angles & ৬৫/৬৬ non-overlapping; ch09 ১০৪ (ভরহীন vs 1.78×10⁻³⁷ kg), ১১৮ vs ১৩৩ (Pu vs ইউরেনিয়াম), ৮২ vs ১৩৪/T-03 (ভারী পানি vs গ্রাফাইট), ২৪ vs T-01 (Na vs Na ও Au); ch10 ১০ vs ১৫ (অন্তরক vs কুপরিবাহী), ৬৬ vs ১০৫ (অ্যামপ্লিফায়ার/সুইচ vs স্পন্দক), ৯৬ vs T-02 (6.0 eV vs 6–15 eV), ১১৩ resolution (β = 99).
- [x] S5 (S5 + S5b DONE 2026-12-13) — 1,172 Qs across 3 sets (`paper2_ch11` 142, `paper1_rapid_review` 533 in 4 parts, `paper2_rapid_review` 497 in 4 parts), 100% coverage, 944 single / 228 বহুপদী, answers a295 b293 c291 d293.
  - `paper2_ch11`: 142 Qs (120 single / 22 বহুপদী, a35 b36 c35 d36), verify 0 flags (2 expected TWIST-CONTRAST notes). Teacher check: 2 গাণিতিক (`১৩০`, `১৩১`; book calculation kept verbatim) + 4 আপডেট ইনফো (`১৩২`–`১৩৫`) all OK.
  - `paper1_rapid_review`: 533 Qs (430 single / 103 বহুপদী, a133 b133 c134 d133), verify 0 flags, 0 `"—"` options, 0 author names in stems.
  - `paper2_rapid_review` (S5b): 497 Qs (394 single / 103 বহুপদী, a127 b124 c122 d124), verify 23 soft flags all false positives (2 opposite-category DISTRACTOR? on R3.08/R3.14; 2 `⋯` vs `...........` KEY? on R5.112/R5.141; 19 table-header unit K/eV/MeV KEY? on R13/R15/R17/R18), 0 `"—"` options, 0 author names in stems.
- [x] Final DONE 2026-12-13: `verify --subject physics` across all 23 sets = **3,627 Qs** (2,993 single / 634 বহুপদী, answers a908 b907 c907 d905, 0 LATEX/BRACKETS/PLACEHOLDER/DUP-OPTION/COVERAGE/BALANCE flags, 87 soft flags all benign false positives, 18 info notes). `04_validate_and_index.py` rebuilt `data/catalog.json` (75 chapters, 10,901 Qs total). Live app on port 8001 verified: `/api/catalog` lists all 23 physics sets (পদার্থবিজ্ঞান ১ম পত্র: 11 sets / 1,792 Qs; পদার্থবিজ্ঞান ২য় পত্র: 12 sets / 1,835 Qs); spot-checked `paper2_ch11`, `paper1_ch04` (numerical-heavy), and `paper2_rapid_review` (all HTTP 200, clean Unicode & worked derivations).

## Files
- New: `pipeline/prompts/mcq_physics.md`
- Changed: `pipeline/03b_mcq_tools.py` (physics support, SKIP_FACTS)
- Output: `data/physics/_work/`, `data/physics/_parts/`, `data/physics/<cid>.json`, `data/catalog.json`

## Verification
- Per chapter: `verify` shows 100% coverage (questions = eligible facts), 0 LATEX, BRACKETS, PLACEHOLDER or DUP-OPTION flags, and an a/b/c/d answer balance within 21–29%.
- After session 5: `verify --subject physics` across all sets, then `04_validate_and_index.py`. Start `.venv/bin/uvicorn app.main:app --port 8001` and check that `/api/catalog` lists 23 physics sets under পদার্থবিজ্ঞান ১ম পত্র and ২য় পত্র. Try one chapter, one numerical-heavy chapter and one Rapid Review set in Practice and Test modes.

## Kickoff line to paste at the start of each session
`Physics MCQ session N: follow PHYSICS_MCQ_PLAN.md, do only the sets listed for session N, and update its tracker at the end.`
