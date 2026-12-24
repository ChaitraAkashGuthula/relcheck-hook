"""Fast, zero-dependency relevance scorer for coding-agent responses."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import asdict, dataclass

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "if", "while", "with", "to", "from", "of", "in", "on", "at", "by", "for",
    "about", "as", "into", "like", "through", "after", "over", "between", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would", "can", "could", "should", "this", "that",
    "these", "those", "what", "which", "who", "when", "where", "why", "how", "it", "its", "my", "your", "our", "me",
    "you", "we", "they", "make", "give", "show", "build", "create", "please", "just", "some", "any", "want", "need",
    "professionally", "properly", "cleanly", "correctly", "manner", "good", "better", "best", "nice", "really",
}


@dataclass
class ScoreReport:
    overall: int  # 0-100
    relevance: int  # 0-100
    coverage: int  # 0-100
    drift: str  # low | moderate | high
    matched_concepts: list[str]
    missed_concepts: list[str]
    diff_files: list[str]
    code_match: int | None
    warning: str | None
    suggestion: str | None

    def to_dict(self) -> dict:
        return asdict(self)

    def format_line(self) -> str:
        parts = [f"relevance {self.relevance}%", f"coverage {self.coverage}%", f"drift: {self.drift}"]
        if self.code_match is not None:
            parts.append(f"code match {self.code_match}%")
        if self.missed_concepts:
            parts.append(f"missed: {', '.join(self.missed_concepts[:4])}")
        line = f"[RelCheck] {self.overall}/100 ({' · '.join(parts)})"
        extras: list[str] = []
        if self.warning:
            extras.append(f"  ⚠ {self.warning}")
        if self.suggestion:
            extras.append(f"  → Tip: {self.suggestion}")
        return "\n".join([line, *extras])


def _normalize(word: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]", "", word.lower())
    if len(cleaned) <= 3:
        return cleaned
    if cleaned.endswith("ing") and len(cleaned) > 5:
        cleaned = cleaned[:-3]
    elif cleaned.endswith("ies") and len(cleaned) > 4:
        cleaned = cleaned[:-3] + "y"
    elif cleaned.endswith("ed") and len(cleaned) > 4:
        cleaned = cleaned[:-2]
    elif cleaned.endswith("es") and len(cleaned) > 4:
        cleaned = cleaned[:-2]
    elif cleaned.endswith("s") and len(cleaned) > 3 and not cleaned.endswith("ss"):
        cleaned = cleaned[:-1]
    # Strip trailing silent 'e' so delete/deleted, clone/cloned, update/updated share one stem
    if cleaned.endswith("e") and len(cleaned) > 3:
        cleaned = cleaned[:-1]
    return cleaned


def _tokenize(text: str) -> list[str]:
    """Split text including URL/path punctuation so `https://github.com/...` yields `github`."""
    return [tok for tok in re.split(r"[^a-zA-Z0-9]+", text.lower()) if tok]


def _extract_terms(text: str) -> list[tuple[str, str]]:
    seen: set[str] = set()
    terms: list[tuple[str, str]] = []
    for word in _tokenize(text):
        if len(word) < 3 or word in STOP_WORDS:
            continue
        stem = _normalize(word)
        if not stem or stem in seen:
            continue
        seen.add(stem)
        terms.append((word, stem))
    return terms


def _term_counts(text: str) -> Counter[str]:
    counts: Counter[str] = Counter()
    for word in _tokenize(text):
        stem = _normalize(word)
        if len(stem) >= 2 and stem not in STOP_WORDS:
            counts[stem] += 1
    return counts


def _cosine(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(val * b.get(key, 0) for key, val in a.items())
    mag_a = math.sqrt(sum(v * v for v in a.values()))
    mag_b = math.sqrt(sum(v * v for v in b.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def _parse_diff_files(diff_stat: str) -> list[str]:
    files: list[str] = []
    for line in diff_stat.splitlines():
        if "|" in line:
            fname = line.split("|", 1)[0].strip()
            if fname:
                files.append(fname)
    return files


def score_response(
    request: str,
    response: str,
    diff_stat: str = "",
    warn_below: int = 50,
) -> ScoreReport:
    req_terms = _extract_terms(request)
    resp_counts = _term_counts(response)
    req_counts = _term_counts(request)
    resp_stems = set(resp_counts.keys())

    matched: list[str] = []
    missed: list[str] = []
    for raw, stem in req_terms:
        if stem in resp_stems:
            matched.append(raw)
        else:
            missed.append(raw)

    coverage = round((len(matched) / len(req_terms)) * 100) if req_terms else 100
    cos = _cosine(req_counts, resp_counts)
    relevance = min(100, round((math.pow(cos, 0.7) * 100) if cos > 0 else 0))

    diff_files = _parse_diff_files(diff_stat)
    code_match: int | None = None
    if diff_files:
        path_tokens = re.sub(r"[/._\-]+", " ", " ".join(diff_files))
        path_stems = set(_term_counts(path_tokens).keys())
        if req_terms:
            hits = sum(1 for _, stem in req_terms if stem in path_stems)
            code_match = min(100, round((hits / len(req_terms)) * 180))
        else:
            code_match = 100
        overall = min(100, round(0.45 * coverage + 0.35 * relevance + 0.20 * code_match))
    else:
        overall = min(100, round(0.55 * coverage + 0.45 * relevance))

    if overall >= 72:
        drift = "low"
    elif overall >= 45:
        drift = "moderate"
    else:
        drift = "high"

    warning: str | None = None
    if overall < warn_below:
        warning = (
            f"Score {overall}/100 is below threshold ({warn_below}). "
            "Tighten the answer to directly address the request."
        )

    suggestion: str | None = None
    if overall < 72 or missed:
        tips: list[str] = []
        if missed:
            top_missed = ", ".join(missed[:4])
            tips.append(f"Explicitly cover [{top_missed}] (or add those exact constraints to your prompt).")
        if code_match is not None and code_match < 50:
            tips.append(
                f"Edited files ({', '.join(diff_files[:3])}) weakly match the prompt—specify target filenames in the prompt."
            )
        if relevance < 45:
            tips.append("Ask for a focused, shorter answer tied to the exact goal to reduce drift.")
        suggestion = " ".join(tips) if tips else None

    return ScoreReport(
        overall=overall,
        relevance=relevance,
        coverage=coverage,
        drift=drift,
        matched_concepts=matched,
        missed_concepts=missed,
        diff_files=diff_files,
        code_match=code_match,
        warning=warning,
        suggestion=suggestion,
    )
