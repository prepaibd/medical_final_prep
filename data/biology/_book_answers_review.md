# Biology: book answers kept as printed (for user review)

Decision (user, 2026-12-14): keep the book's information as the answer key; review these later.
Each question uses the printed fact as its key. Where the book contradicts itself or
standard science, the competing value is **never** offered as an option, so every question still has one key.

**In the app:** these questions (39) are the **রিভিউ দরকার** queue of the biology বিশেষজ্ঞ রিভিউ page
(list + reasons: `data/biology/_review/needs_review.json`). Mark each ঠিক আছে / ভুল / সন্দেহজনক there,
then use রিপোর্ট ডাউনলোড. (zoology_ch07 skull ২৯ / vertebrae ৩৩ are standard values, so they are not in the queue.)

To change one after review: add `user_note` / `correction` / `skip_mcq` on the fact in
`raw_facts/biology/page_NNN.json` → `02b_build_facts.py` → fix the MCQ in `data/biology/_parts/` →
`03b_mcq_tools.py assemble` + `verify` → `04_validate_and_index.py`.

## Book differs from standard textbooks
| Set | Fact | Book says (key) | Usual textbook value |
|---|---|---|---|
| zoology_ch09 | ১৯৩ | বৃক্কের মেডুলা ← ভ্রূণীয় এক্টোডার্ম | mesoderm (fact ১২১ also says বৃক্ক ← mesoderm) |
| zoology_ch09 | ১৯৮ | অগ্র পিটুইটারি, জনন গ্রন্থি ← এন্ডোডার্ম | anterior pituitary ← ectoderm; gonads ← mesoderm (fact ১২১) |
| zoology_ch12 | ০২ | ইথোলজির জনক → নিকোলাস টিনবার্জেন | often Konrad Lorenz |
| zoology_ch12 | ৪০ | বিদ্যুৎ স্পর্শে মানুষ → ঋণাত্মক থিগমোট্যাক্সিস | galvanotaxis |
| zoology_ch12 | ৮২ | অন্যকে খেতে দেখে লালা ক্ষরণ → অনপেক্ষ প্রতিবর্ত | usually a conditioned (সাপেক্ষ) reflex |
| zoology_ch12 | ৯২ | ফেরোমন নির্গত হয় → রাণী মৌমাছি থেকে | (narrow: other bees also release pheromones) |
| zoology_ch08 | ২৩৪, ২৪৯, ২৬৮, ২৮৮, ৩২৯ | book keys (নরএপিনেফ্রিন → গ্লাইকোজেনেসিস, goitre/cretinism, epidural, ATPase) | flagged by the writer as differing from other facts or standard science |
| zoology_ch07 | — | skull ২৯ bones, vertebrae ৩৩, ৯৭% Ca in bone | 22 / 26 / 99% appear only as wrong options |
| zoology_rapid_review | R2.13 | ডিওডেনাম → "U" আকৃতির | "C"-shaped |
| zoology_rapid_review | R2.18 | লোহিত রক্তকণিকা → ডিম্বাকার | biconcave disc (mammal) |
| zoology_rapid_review | R11.07 | বৃহত্তম মাংসাশী → অস্ট্রেলিয়ার ভাল্লুক | polar bear / Kodiak bear |
| zoology_rapid_review | R11.13 | বৃহত্তম/দীর্ঘতম পেশি → সারটোরিয়াস | longest = sartorius; largest = gluteus maximus |
| zoology_rapid_review | R13.04 | ক্ষুদ্রতম পর্ব → পরিফেরা | depends on source |
| zoology_rapid_review | R13.05 | ক্ষুদ্রতম বানর → গিবন | pygmy marmoset |

## Book contradicts itself (each written separately; neither value used as the other's distractor)
| Set | Facts | Conflict |
|---|---|---|
| zoology_ch06 | ৮১ / ৮২ / T-04 | most water reabsorbed in PCT (৬০%) vs Henle's loop (৭০%) vs DCT |
| zoology_ch06 | ৮৬ / ৮৮ | active secretion in PCT vs DCT |
| zoology_ch07 | ২১১, ২৪৩ / ২১৬ | bones at birth ~২৭০ vs ৩০০ |
| zoology_ch09 | ১৮ / ১৯০ | epididymis ৪-৬ m vs ৫-৬ m |
| zoology_ch09 | ১২৭, ১২৯ / ১৭৫ | gestation ৩৮ / ৩৮-৪০ vs ৩৪-৪০ weeks |
| zoology_ch09 | ১৬৫ / ১৮৯ | sperm/day: 10 million per testis vs 100–200 million per pair |
| zoology_ch10 | ১৪১ / ২০৪ | plague vaccine killed vs live attenuated |
| zoology_ch10 | ১২৫ / ১৩১ | complement activation by IgG and IgM |
| zoology_ch11 | ১৯৩ / ৬৬ | "এপিস্ট্যাটিক" ratio ১৩:৩ vs dual recessive epistasis ৯:৭ |

## Printed spellings / units kept
- zoology_rapid_review R19.05 `Annnelida` (question stem spells Annelida); R15.05 `থেরাসিক ডাক্ট`.
- zoology_ch12 ১৩২ `অভিপ্রয়ান`; zoology_ch08 ৩২৬ shortest axon `১ মিলি` (unit unclear); zoology_ch07 ১৮৮ `656` → ৬৫৬টি.
- Earlier sessions' verbatim spellings are listed in the S1–S6 lines of `BIOLOGY_MCQ_PLAN.md`.
