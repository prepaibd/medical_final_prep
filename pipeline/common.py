"""Shared helpers: subject → PDF lookup, pricing/cost estimates, thinking levels, rate pacing, token tracking."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

# ---------------------------------------------------------------------------
# Subjects & source PDFs
# ---------------------------------------------------------------------------

# Filename fragments used to find each subject's PDF in sources/ (case-insensitive).
SUBJECT_PATTERNS: dict[str, list[str]] = {
    "physics": ["physic", "পদার্থ"],
    "biology": ["biology", "জীববিজ্ঞান", "উদ্ভিদ", "প্রাণি"],
    "chemistry": ["chem", "রসায়ন"],
    "english": ["english", "ইংরেজি"],
    "gk": ["general knowledge", "gk", "সাধারণ জ্ঞান"],
    "manobik_gunaboli": ["manobik", "gunaboli", "মানবিক"],
}


def find_pdf_for_subject(sources_dir: Path, subject: str) -> Path | None:
    patterns = SUBJECT_PATTERNS.get(subject, [subject])
    if not sources_dir.exists():
        return None
    for pdf in sorted(sources_dir.glob("*.pdf")):
        lower = pdf.name.lower()
        if any(p.lower() in lower for p in patterns):
            return pdf
    return None


def pdf_page_count(pdf: Path) -> int | None:
    """Page count via poppler's pdfinfo (None if unavailable)."""
    if shutil.which("pdfinfo") is None:
        return None
    try:
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError:
        return None
    m = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------
# Pricing (USD per 1M tokens). These are ESTIMATES — check Google's pricing page and
# override with PRICE_INPUT_PER_M / PRICE_OUTPUT_PER_M in .env if they differ.
# Thinking tokens are billed at the output rate.
# ---------------------------------------------------------------------------

MODEL_PRICING_2026: dict[str, tuple[float, float]] = {
    "gemini-3.8-flash": (0.75, 3.75),
    "gemini-3.7-flash": (0.50, 3.00),
    "gemini-3.5-flash-lite": (0.10, 0.40),
    "gemini-3.1-flash-lite": (0.10, 0.40),
}
DEFAULT_PRICING = (0.75, 3.75)


def get_pricing(model: str) -> tuple[float, float]:
    in_env = os.getenv("PRICE_INPUT_PER_M", "").strip()
    out_env = os.getenv("PRICE_OUTPUT_PER_M", "").strip()
    base_in, base_out = MODEL_PRICING_2026.get(model, DEFAULT_PRICING)
    return (float(in_env) if in_env else base_in, float(out_env) if out_env else base_out)


def batch_discount() -> float:
    """Fraction of the normal price charged in Batch mode (Google: 50%)."""
    return float(os.getenv("BATCH_PRICE_FACTOR", "0.5") or 0.5)


def estimate_cost_usd(
    model: str, input_tokens: int, output_tokens: int, thought_tokens: int, batch: bool = False
) -> float:
    in_rate, out_rate = get_pricing(model)
    cost = input_tokens / 1e6 * in_rate + (output_tokens + thought_tokens) / 1e6 * out_rate
    return cost * batch_discount() if batch else cost


# ---------------------------------------------------------------------------
# Thinking levels
# ---------------------------------------------------------------------------

# Models that support thinking_level="minimal"
MINIMAL_THINKING_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
)


def normalize_thinking_level(model: str, requested: str | None) -> str | None:
    """Return a valid thinking_level for the chosen model without triggering 400 errors."""
    if not requested:
        return None
    lvl = requested.strip().lower()
    if lvl in ("default", "auto", "none", ""):
        return None
    if lvl == "minimal" and not any(model.startswith(m) for m in MINIMAL_THINKING_MODELS):
        print(f"  [note] {model} does not support thinking_level='minimal'; using 'low' instead.")
        return "low"
    return lvl


# ---------------------------------------------------------------------------
# Errors, pacing, token tracking (used by direct / non-batch calls)
# ---------------------------------------------------------------------------


def is_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "429" in msg or "resource_exhausted" in msg or "rate limit" in msg or "quota" in msg


def is_daily_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return (
        "perday" in msg
        or "per_day" in msg
        or "daily" in msg
        or "requestsperday" in msg
        or ("quota" in msg and "day" in msg)
    )


class DailyQuotaExhausted(RuntimeError):
    """Raised when a daily quota is reached so the script exits cleanly."""


class RatePacer:
    """Ensures at least `delay_seconds` elapses between consecutive API requests."""

    def __init__(self, delay_seconds: float) -> None:
        self.delay_seconds = max(0.0, float(delay_seconds))
        self._last_call: float | None = None

    def wait_if_needed(self) -> None:
        if self.delay_seconds <= 0 or self._last_call is None:
            return
        elapsed = time.monotonic() - self._last_call
        remaining = self.delay_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def mark_call(self) -> None:
        self._last_call = time.monotonic()


@dataclass
class UsageTracker:
    """Token tracker for Interactions API responses (Stage B)."""

    model: str
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    thought_tokens: int = 0

    def record(self, interaction) -> tuple[int, int, int]:
        self.requests += 1
        usage = getattr(interaction, "usage", None)
        if not usage:
            return (0, 0, 0)
        inp = int(getattr(usage, "total_input_tokens", 0) or 0)
        out = int(getattr(usage, "total_output_tokens", 0) or 0)
        tht = int(getattr(usage, "total_thought_tokens", 0) or 0)
        self.input_tokens += inp
        self.output_tokens += out
        self.thought_tokens += tht
        return (inp, out, tht)

    def print_summary(self, label: str = "Run") -> None:
        est_usd = estimate_cost_usd(self.model, self.input_tokens, self.output_tokens, self.thought_tokens)
        print(
            f"\n[{label} summary] model={self.model} | calls={self.requests} | "
            f"input={self.input_tokens:,} tok | output={self.output_tokens:,} tok | "
            f"thought={self.thought_tokens:,} tok | est_cost=${est_usd:.4f}"
        )
