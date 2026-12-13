Continue the GK corpus project in this folder (read GK_CORPUS_PLAN.md and the memory notes first). Phases 0–2 are done and the Phase 3 pilot (bangladesh_ch01, 276 MCQs, data/gk/bangladesh_ch01.json) is done and approved. Do NOT redo bangladesh_ch01. Now run the **full Phase 3 MCQ run for the other 27 sets using parallel subagents**.

**Setup**
1. Run `.venv/bin/python pipeline/03b_mcq_tools.py prepare --subject gk` and note the part split it prints for each set (default 150 facts per part). If a set's last part is very small (< ~20 facts), re-run prepare for that set with a larger `--part-size` so it is one part.
2. Read `pipeline/prompts/claude_mcq_gk.md` yourself, especially rule 5 (exam-standard distractors: real, commonly confused items; never invented names; no silly options; never test an empty table cell) and the `user_note` rule (গুতেরেস: never "বর্তমান" মহাসচিব, ask as ৯ম মহাসচিব).

**Parallel run**
3. Launch general-purpose subagents in the background, **one per part, at most 8–10 running at a time** (a past run with ~19 parallel agents hit the 5-hour usage limit). When one batch finishes, launch the next. Parts are saved per file, so if the limit is hit, resume only the missing parts; never redo finished ones.
4. Each agent's prompt (fill in <cid>, <n>, and the exact fact_id range or index range of its part):
   > You are writing Bengali MCQs for a medical-admission GK question bank. Working dir: /Users/mdsayeddelowar/Downloads/Medical_Final_Prep. Read pipeline/prompts/claude_mcq_gk.md first and follow it exactly — think like an experienced MAT/BCS question setter: every wrong option must be a real, standard item a student could honestly confuse with the answer. Input: data/gk/_work/<cid>.facts.json. Your part is part <n> = facts <range> (in array order). Read the whole file so you can take distractors from other facts of the set and avoid any option that is true by another fact. Write exactly one MCQ per fact of your part to data/gk/_parts/<cid>__<n>.json (one JSON array, UTF-8, Bengali not escaped; build it in chunks with a script if needed). Table rows: stem from row key + one column, distractors from the same column of other rows; never test an empty cell. Obey user_note. Check the count with python before finishing. Do not run assemble. Report: count, type split, answer split, facts that were hard, and any contradictions between facts.

**After all parts exist**
5. `.venv/bin/python pipeline/03b_mcq_tools.py assemble --subject gk` then `... verify --subject gk`. Every set must have 100% coverage; fix any missing/extra fact_ids (re-run only that part).
6. Review data/gk/_mcq_report.md: check every flag (KEY?, DISTRACTOR?, GIVEAWAY?, multiple_completion format) and fix real problems in the part files, then re-assemble.
7. Teacher review: for each set, read ~10% of the questions (all of them for the two Rapid Review table sets' first 30) as an expert MAT/BCS teacher: correct key, exam-standard confusing distractors, no invented names, no outside facts in explanations. Fix weak ones in the part files and re-assemble/verify.
8. Rebuild the index: `.venv/bin/python pipeline/04_validate_and_index.py` (all answers are already balanced; use `--shuffle-options --seed 42` only if a/b/c/d is badly skewed).
9. Test in the app: `.venv/bin/uvicorn app.main:app --reload --port 8001`, check /api/catalog lists all 28 GK sets (Recent = chapter_no 90, Rapid Review = 91 show their titles) and open one বাংলাদেশ and one আন্তর্জাতিক set.
10. Update the memory progress note, then give me a summary: questions per set, type and answer split, the flags fixed, the contradictions in the book the agents found, and anything that needs my decision.

Afterwards (Phase 4, ask me first): consider splitting the large Rapid Review sets (379 and 290) by table heading in the app, show the printed book page (~PDF page + 304) instead of the PDF page, and update the README.
