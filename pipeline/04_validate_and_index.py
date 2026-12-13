#!/usr/bin/env python3
"""Stage 04: Validate all chapter JSON files, optionally balance option keys, and rebuild data/catalog.json.

Usage:
  .venv/bin/python pipeline/04_validate_and_index.py
  .venv/bin/python pipeline/04_validate_and_index.py --shuffle-options --seed 42
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.main import DATA_DIR, SUBJECT_REGISTRY, build_catalog_from_disk  # noqa: E402
from app.schemas import ChapterFile, OptionsMap  # noqa: E402


def shuffle_single_options(chapter: ChapterFile, rng: random.Random) -> bool:
    changed = False
    for q in chapter.questions:
        if q.type != "single":
            continue
        items = list(q.options.as_dict().items())
        correct_text = q.options.as_dict()[q.answer]
        texts = [text for _, text in items]
        rng.shuffle(texts)
        keys = ["a", "b", "c", "d"]
        new_map = dict(zip(keys, texts))
        new_answer = next(k for k, v in new_map.items() if v == correct_text)
        q.options = OptionsMap(**new_map)
        q.answer = new_answer
        changed = True
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate JSON corpus and build data/catalog.json.")
    parser.add_argument(
        "--shuffle-options",
        action="store_true",
        help="Randomize option order for single-choice questions to balance a/b/c/d answers.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Random seed for deterministic shuffling")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    errors: list[str] = []
    answer_dist = Counter()
    type_dist = Counter()
    total_q = 0
    total_ch = 0

    for subj in SUBJECT_REGISTRY:
        subj_dir = DATA_DIR / subj["id"]
        if not subj_dir.exists():
            continue
        for json_path in sorted(subj_dir.glob("*.json")):
            if json_path.name == "manifest.json":
                continue
            try:
                raw = json.loads(json_path.read_text(encoding="utf-8"))
                chap = ChapterFile.model_validate(raw)
            except Exception as exc:
                errors.append(f"{json_path.relative_to(BASE_DIR)}: {exc}")
                continue

            # Duplicate ID check within chapter
            ids = [q.id for q in chap.questions]
            if len(ids) != len(set(ids)):
                errors.append(f"{json_path.relative_to(BASE_DIR)}: duplicate question IDs detected")

            if args.shuffle_options and shuffle_single_options(chap, rng):
                json_path.write_text(
                    json.dumps(chap.model_dump(), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

            total_ch += 1
            for q in chap.questions:
                total_q += 1
                answer_dist[q.answer] += 1
                type_dist[q.type] += 1

    if errors:
        print("VALIDATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)

    catalog = build_catalog_from_disk()
    catalog_path = DATA_DIR / "catalog.json"
    catalog_path.write_text(
        json.dumps(catalog.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Validated {total_ch} chapter(s), {total_q} question(s).")
    print(f"Types: {dict(type_dist)}")
    print(f"Answer distribution: {dict(sorted(answer_dist.items()))}")
    print(f"Catalog written to {catalog_path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
