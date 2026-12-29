"""Turns the templates in phrases.py into ml/data/training.csv.

    python ml/generate_dataset.py

The output is the same on every run. Variants imitate how children speak and how speech
recognition writes it down: fillers, repeated words, dropped punctuation, joined clauses.
"""

import csv
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.questions import QUESTIONS  # noqa: E402
from phrases import SLOTS, TEMPLATES  # noqa: E402

VARIANTS = 8
CONTRACTIONS = {
    "I am ": "I'm ", "do not": "don't", "does not": "doesn't", "it is ": "it's ", "cannot": "can't",
    "there is ": "there's ", "that is ": "that's ", "they are ": "they're ", "I would ": "I'd ",
}  # fmt: skip
OPENERS = ["um, ", "well, ", "so, ", "like, ", "uh, ", "I think ", "hmm, "]
CLOSERS = [" and stuff", " I think", " sometimes", ", yeah", " and that's it"]


def fill(template: str, rng: random.Random) -> str:
    used: set[str] = set()

    def pick(match: re.Match) -> str:
        choice = rng.choice([v for v in SLOTS[match[1]] if v not in used])
        used.add(choice)
        return choice

    return re.sub(r"\{(\w+)\}", pick, template)


def vary(text: str, rng: random.Random, label: str) -> str:
    if rng.random() < 0.75:
        for long, short in CONTRACTIONS.items():
            text = text.replace(long, short)
    if rng.random() < 0.3:
        text = rng.choice(OPENERS) + text
    if label != "uncertain" and rng.random() < 0.15:
        text += rng.choice(CLOSERS)
    if rng.random() < 0.12:
        words = text.split()
        at = rng.randrange(len(words))
        text = " ".join([*words[: at + 1], *words[at:]])
    if rng.random() < 0.15:
        text = text.replace("mummy", "mommy").replace("mum", "mom")
    text = text.replace(",", "") if rng.random() < 0.3 else text
    return text[0].upper() + text[1:] + ("." if rng.random() < 0.7 else "")


def build() -> list[dict]:
    rng = random.Random(7)
    by_topic: dict[str, list] = {}
    for question in QUESTIONS:
        by_topic.setdefault(question.topic, []).append(question)
    rows: list[dict] = []
    for label, block in TEMPLATES.items():
        for number, line in enumerate(block.strip().splitlines()):
            topics, template = (part.strip() for part in line.split("|", 1))
            allowed = list(by_topic) if topics == "*" else topics.split(",")
            seen: set[tuple[str, str]] = set()
            for _ in range(VARIANTS * 6):
                if len(seen) == VARIANTS:
                    break
                question = rng.choice(by_topic[rng.choice(allowed)])
                answer = vary(fill(template, rng), rng, label)
                if (question.id, answer) in seen:
                    continue
                seen.add((question.id, answer))
                rows.append(
                    {
                        "group": f"{label}-{number:02d}",
                        "age_group": question.age_group,
                        "question_id": question.id,
                        "topic": question.topic,
                        "answer": answer,
                        "label": label,
                    }
                )
    rng.shuffle(rows)
    return rows


if __name__ == "__main__":
    data = build()
    path = ROOT / "ml" / "data" / "training.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)
    print(f"{len(data)} rows from {len({r['group'] for r in data})} templates -> {path.relative_to(ROOT)}")
