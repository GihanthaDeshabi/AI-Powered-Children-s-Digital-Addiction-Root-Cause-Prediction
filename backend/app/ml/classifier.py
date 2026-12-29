"""Places one answer in a cause category, and combines the answers of an interview.

An answer is embedded by a small sentence model and scored by a logistic regression that was
trained on ml/data/training.csv. The rules in rules.py then adjust the result. Everything runs
on this machine.
"""

import json
import re
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.causes import CAUSES, LABELS, UNCERTAIN, cause_name
from app.ml import rules
from app.questions import Question

MODEL_DIR = Path(__file__).parent / "model"
EMBEDDER = "BAAI/bge-small-en-v1.5"
RULE_WEIGHT = 0.3  # chosen by cross-validation, see ml/train.py
MIN_PROBABILITY = 0.38  # below this the answer counts as uncertain
HIGH, MEDIUM = 0.75, 0.55
MIN_INFORMATIVE = 4  # answers needed before an interview gets a primary cause


@dataclass(frozen=True)
class Analysis:
    label: str
    confidence: str
    probabilities: dict[str, float]
    evidence: list[str]
    explanation: str
    flags: list[str]


@dataclass(frozen=True)
class Overall:
    primary: str
    confidence: str
    outcome: str
    shares: dict[str, float]
    informative: int


@lru_cache(maxsize=1)
def _embedder():
    from fastembed import TextEmbedding

    from app.config import get_settings

    settings = get_settings()
    return TextEmbedding(EMBEDDER, cache_dir=str(settings.model_dir / "fastembed"), threads=settings.cpu_threads)


_lock = threading.Lock()


def embed(texts: list[str]) -> np.ndarray:
    with _lock:
        return np.array(list(_embedder().embed(texts, batch_size=64)))


@lru_cache(maxsize=1)
def _weights() -> tuple[np.ndarray, np.ndarray]:
    data = np.load(MODEL_DIR / "classifier.npz")
    if list(data["labels"]) != LABELS:
        raise RuntimeError("The trained model does not match app/causes.py. Run python ml/train.py")
    return data["coef"], data["intercept"]


@lru_cache(maxsize=1)
def metrics() -> dict:
    return json.loads((MODEL_DIR / "metrics.json").read_text(encoding="utf-8"))


def warm_up() -> None:
    _weights()
    embed(["ready"])


def softmax(values: np.ndarray) -> np.ndarray:
    exp = np.exp(values - values.max(axis=1, keepdims=True))
    return exp / exp.sum(axis=1, keepdims=True)


def blend(model: np.ndarray, answer: str, question: Question) -> np.ndarray:
    """Adjusts the model's probabilities for one answer with the rules."""
    if cause := rules.polar(question, answer):
        # A bare yes or no only means something together with its question.
        result = np.full(len(LABELS), 0.04)
        result[LABELS.index(cause)] = 0
        result[LABELS.index(cause)] = 1 - result.sum()
        return result
    rule = rules.scores(answer)
    return model if rule is None else (1 - RULE_WEIGHT) * model + RULE_WEIGHT * np.array(rule)


def decide(probabilities: np.ndarray) -> str:
    best = int(probabilities.argmax())
    return LABELS[best] if probabilities[best] >= MIN_PROBABILITY else UNCERTAIN


def confidence_for(probability: float) -> str:
    return "high" if probability >= HIGH else "medium" if probability >= MEDIUM else "low"


def _evidence(answer: str, label: str) -> list[str]:
    """The parts of the answer that support the label most, in the child's own words.

    Uses rule matches first. Without one, it removes each part of the answer in turn and keeps
    the part whose removal lowers the probability of the label most.
    """
    hits = list(dict.fromkeys(rules.matches(answer).get(label, [])))
    if hits:
        return hits[:4]
    words = answer.split()
    if len(words) <= 5:
        return [answer.strip(" .,")]
    parts = [p.strip() for p in re.split(r"[,.;!?]| because | so | and | but ", answer) if len(p.split()) > 1]
    if len(parts) < 2:
        parts = [" ".join(words[i : i + 4]) for i in range(0, len(words) - 2, 2)]
    parts = parts[:12]
    coef, intercept = _weights()
    without = softmax(embed([answer.replace(p, " ", 1) for p in parts]) @ coef.T + intercept)
    order = without[:, LABELS.index(label)].argsort()
    return [parts[order[0]].strip(" .,")]


def _explain(label: str, confidence: str, evidence: list[str], is_polar: bool, flags: list[str]) -> str:
    if label == UNCERTAIN and flags:
        return "This answer needs a personal conversation, whatever the cause. See the alert at the top of the report."
    if label == UNCERTAIN:
        return "The answer does not give enough information to suggest a cause. Consider asking the question again."
    quoted = ", ".join(f"“{e}”" for e in evidence)
    lead = {"high": "points clearly to", "medium": "points to", "low": "may hint at"}[confidence]
    text = f"The answer {lead} {CAUSES[label]['summary']}. Main evidence: {quoted}."
    if is_polar:
        text += " This is a one-word answer, so a follow-up question is recommended."
    return text


def analyse(question: Question, transcript: str) -> Analysis:
    answer = rules.clean(transcript)
    flags = rules.safeguarding(transcript)
    if not answer:
        probabilities = np.eye(len(LABELS))[LABELS.index(UNCERTAIN)]
    else:
        coef, intercept = _weights()
        probabilities = blend(softmax(embed([answer]) @ coef.T + intercept)[0], answer, question)
    label = decide(probabilities)
    is_polar = rules.polar(question, answer) is not None
    confidence = "low" if is_polar or label == UNCERTAIN else confidence_for(float(probabilities.max()))
    evidence = [] if label == UNCERTAIN else _evidence(answer, label)
    return Analysis(
        label=label,
        confidence=confidence,
        probabilities={name: round(float(p), 4) for name, p in zip(LABELS, probabilities, strict=True)},
        evidence=evidence,
        explanation=_explain(label, confidence, evidence, is_polar, flags),
        flags=flags,
    )


def combine(answers: list[tuple[str, dict[str, float]]]) -> Overall:
    """Averages the informative answers. Each one counts the same, however long it is."""
    useful = [p for label, p in answers if label != UNCERTAIN]
    if not useful:
        return Overall(UNCERTAIN, "low", "inconclusive", dict.fromkeys(CAUSES, 0.0), 0)
    totals = {cause: sum(p[cause] / (1 - p[UNCERTAIN] or 1) for p in useful) for cause in CAUSES}
    whole = sum(totals.values())
    shares = {cause: round(value / whole, 4) for cause, value in totals.items()}
    ranked = sorted(shares, key=shares.__getitem__, reverse=True)
    top, margin = shares[ranked[0]], shares[ranked[0]] - shares[ranked[1]]
    if len(useful) < MIN_INFORMATIVE:
        return Overall(UNCERTAIN, "low", "inconclusive", shares, len(useful))
    confidence = "high" if top >= 0.5 and margin >= 0.25 else "medium" if top >= 0.35 and margin >= 0.1 else "low"
    if ranked[0] == "normal":
        outcome = "typical" if confidence != "low" else "mixed"
    else:
        outcome = "explore" if confidence != "low" else "mixed"
    return Overall(ranked[0], confidence, outcome, shares, len(useful))


def rationale(overall: Overall, total: int, counts: dict[str, int]) -> str:
    if overall.primary == UNCERTAIN:
        return (
            f"Only {overall.informative} of {total} answers were informative, which is too few to suggest a cause. "
            "Consider repeating the interview."
        )
    ranked = sorted(overall.shares, key=overall.shares.__getitem__, reverse=True)
    text = (
        f"{counts.get(overall.primary, 0)} of {total} answers point to {cause_name(overall.primary)}, which carries "
        f"{overall.shares[overall.primary]:.0%} of the combined evidence. The next category is {cause_name(ranked[1])} "
        f"with {overall.shares[ranked[1]]:.0%}."
    )
    return (
        text
        + {
            "typical": " Taken together, the answers describe ordinary interest in technology.",
            "explore": " This pattern is worth exploring with the child and the parents.",
            "mixed": " The evidence is spread over several categories, so no single cause stands out.",
            "inconclusive": "",
        }[overall.outcome]
    )
