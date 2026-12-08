"""Weighted free-text mapping from a child's idea to bounded game patterns.

The mapper is deliberately local and deterministic: no model or embedding call.
It scores each pattern from its content-pack synonyms and its composition
keywords, then requires the winner to clear a confidence threshold. A weak or
tied result asks the coach instead of guessing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from bioglow.build_lab.content import ContentPack, Seed

DescribeStatus = Literal["matched", "ambiguous", "novel"]
WORD_WEIGHT = 2.0
PHRASE_WEIGHT = 3.0
KEYWORD_WORD_WEIGHT = 1.0
KEYWORD_PHRASE_WEIGHT = 1.5

_WORD = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class PatternScore:
    pattern_id: str
    title: str
    score: float
    matched: tuple[str, ...]

    def as_mapping(self) -> dict[str, object]:
        return {
            "pattern_id": self.pattern_id,
            "title": self.title,
            "score": round(self.score, 3),
            "matched": list(self.matched),
        }


@dataclass(frozen=True)
class DescribeResult:
    status: DescribeStatus
    text: str
    pattern_id: str | None
    seed_id: str | None
    nearest_pattern_id: str | None
    score: float
    matches: tuple[PatternScore, ...]
    coach_question: str | None

    def as_mapping(self) -> dict[str, object]:
        return {
            "status": self.status,
            "text": self.text,
            "pattern_id": self.pattern_id,
            "seed_id": self.seed_id,
            "nearest_pattern_id": self.nearest_pattern_id,
            "score": round(self.score, 3),
            "matches": [item.as_mapping() for item in self.matches],
            "coach_question": self.coach_question,
        }


def _normalise(text: str) -> str:
    return " ".join(_WORD.findall(text.lower()))


def _singular(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return f"{token[:-3]}y"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def _tokens(text: str) -> frozenset[str]:
    return frozenset(_singular(token) for token in _normalise(text).split())


def _matches(alias: str, normalised: str, tokens: frozenset[str]) -> bool:
    alias_text = _normalise(alias)
    if not alias_text:
        return False
    if " " in alias_text:
        return f" {alias_text} " in f" {normalised} "
    return _singular(alias_text) in tokens


def _score_aliases(
    aliases: tuple[str, ...],
    normalised: str,
    tokens: frozenset[str],
    *,
    word_weight: float,
    phrase_weight: float,
) -> tuple[float, tuple[str, ...]]:
    score = 0.0
    matched: list[str] = []
    for alias in aliases:
        if _matches(alias, normalised, tokens):
            score += phrase_weight if " " in _normalise(alias) else word_weight
            matched.append(alias)
    return score, tuple(matched)


def _pattern_aliases(
    pack: ContentPack, pattern_id: str
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    synonyms = tuple(pack.synonyms.get(pattern_id, ()))
    keywords = tuple(
        keyword
        for composition in pack.compositions
        if composition.pattern_id == pattern_id
        for keyword in composition.keywords
    )
    return synonyms, keywords


def _pattern_score(
    pack: ContentPack,
    pattern_id: str,
    title: str,
    normalised: str,
    tokens: frozenset[str],
) -> PatternScore:
    synonyms, keywords = _pattern_aliases(pack, pattern_id)
    synonym_score, matched = _score_aliases(
        synonyms,
        normalised,
        tokens,
        word_weight=WORD_WEIGHT,
        phrase_weight=PHRASE_WEIGHT,
    )
    seen = {_normalise(alias) for alias in matched}
    keyword_score, keyword_matches = _score_aliases(
        tuple(keyword for keyword in keywords if _normalise(keyword) not in seen),
        normalised,
        tokens,
        word_weight=KEYWORD_WORD_WEIGHT,
        phrase_weight=KEYWORD_PHRASE_WEIGHT,
    )
    return PatternScore(
        pattern_id=pattern_id,
        title=title,
        score=synonym_score + keyword_score,
        matched=(*matched, *keyword_matches),
    )


def _seed_for_text(pack: ContentPack, pattern_id: str, text: str) -> Seed:
    candidates = [
        seed for seed in pack._all_seeds() if seed.pattern_id == pattern_id
    ]
    if not candidates:
        raise KeyError(pattern_id)
    normalised = _normalise(text)
    tokens = _tokens(text)
    return max(
        candidates,
        key=lambda seed: _score_aliases(
            seed.keywords,
            normalised,
            tokens,
            word_weight=KEYWORD_WORD_WEIGHT,
            phrase_weight=KEYWORD_PHRASE_WEIGHT,
        )[0],
    )


def describe_text(text: str, pack: ContentPack) -> DescribeResult:
    normalised = _normalise(text)
    tokens = _tokens(text)
    pattern_ids = sorted(
        set(pack.synonyms) | {composition.pattern_id for composition in pack.compositions}
    )
    scored = tuple(
        sorted(
            (
                _pattern_score(
                    pack,
                    pattern_id,
                    _seed_for_text(pack, pattern_id, text).title,
                    normalised,
                    tokens,
                )
                for pattern_id in pattern_ids
            ),
            key=lambda item: (-item.score, item.pattern_id),
        )
    )
    positive = tuple(item for item in scored if item.score > 0)
    if not positive:
        return DescribeResult(
            status="novel",
            text=text,
            pattern_id=None,
            seed_id=None,
            nearest_pattern_id=None,
            score=0.0,
            matches=(),
            coach_question=None,
        )

    top = positive[0]
    total = sum(item.score for item in positive)
    confidence = top.score / total if total else 0.0
    seed = _seed_for_text(pack, top.pattern_id, text)
    tied = len(positive) > 1 and top.score == positive[1].score
    if confidence < pack.mapping_threshold or tied:
        runner_up = positive[1] if len(positive) > 1 else None
        question = (
            f"Which game is closest: {top.title} or {runner_up.title}?"
            if runner_up is not None
            else f"Is {top.title} the closest game?"
        )
        return DescribeResult(
            status="ambiguous",
            text=text,
            pattern_id=None,
            seed_id=None,
            nearest_pattern_id=top.pattern_id,
            score=confidence,
            matches=positive,
            coach_question=question,
        )
    return DescribeResult(
        status="matched",
        text=text,
        pattern_id=top.pattern_id,
        seed_id=seed.seed_id,
        nearest_pattern_id=top.pattern_id,
        score=confidence,
        matches=positive,
        coach_question=None,
    )
