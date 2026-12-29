import csv
from pathlib import Path

import pytest

from app.causes import CAUSES, LABELS
from app.ml import classifier, rules
from app.models import AVATARS
from app.questions import AGE_GROUPS, BY_ID, QUESTIONS, for_age_group

ROOT = Path(__file__).resolve().parents[2]


def test_every_age_group_has_ten_questions_with_audio():
    for group in AGE_GROUPS:
        assert [q.position for q in for_age_group(group)] == list(range(1, 11))
    audio = ROOT / "frontend" / "public" / "audio"
    for voice in ("girl-1", "girl-2", "boy-1", "boy-2"):
        assert {f.stem for f in (audio / voice).glob("*.mp3")} == {q.id for q in QUESTIONS}
    assert {f.stem for f in (audio / "hello").glob("*.mp3")} == set(AVATARS) - {""}


@pytest.mark.parametrize(
    ("question", "answer", "label"),
    [
        ("6-8-2", "I play alone because I don't have any friends", "loneliness"),
        ("9-12-5", "When I have homework and I don't want to do it", "avoidance"),
        ("6-8-5", "I'm just bored and there is nothing to do", "boredom"),
        ("3-5-7", "Daddy is always on his phone and doesn't listen to me", "attention"),
        ("6-8-7", "Everyone in my class plays it so I have to play it too", "peer"),
        ("9-12-10", "I'm really worried and stressed about my exams", "stress"),
        ("3-5-8", "Half an hour and then I play in the garden with my family", "normal"),
        ("6-8-4", "um I don't know", "uncertain"),
    ],
)
def test_clear_answers(question, answer, label):
    result = classifier.analyse(BY_ID[question], answer)
    assert result.label == label
    assert sum(result.probabilities.values()) == pytest.approx(1, abs=0.01)
    assert bool(result.evidence) == (label != "uncertain")


def test_the_meaning_of_yes_depends_on_the_question():
    assert classifier.analyse(BY_ID["3-5-9"], "Yes").label == "normal"
    assert classifier.analyse(BY_ID["3-5-9"], "No.").label == "loneliness"
    assert classifier.analyse(BY_ID["3-5-7"], "Yes").confidence == "low"
    assert classifier.analyse(BY_ID["3-5-1"], "Yes").label == "uncertain"


def test_evidence_is_quoted_from_the_answer():
    answer = "I sat on the stairs for a while, then everyone at the party went home without me"
    result = classifier.analyse(BY_ID["6-8-9"], answer)
    if result.label != "uncertain":
        assert all(e.lower() in answer.lower() for e in result.evidence)


@pytest.mark.parametrize(
    ("answer", "flag"),
    [
        ("My brother hits me when mum is out", "Possible physical harm"),
        ("Sometimes I want to die", "Possible self-harm or suicidal thoughts"),
        ("I do not want to be here anymore", "Possible self-harm or suicidal thoughts"),
        ("A man in the game asked me for a photo of me", "Possible sexual harm or grooming"),
        ("He said keep it secret", "Possible sexual harm or grooming"),
        ("There is no food at home", "Possible neglect or fear at home"),
        ("I'm scared of dad", "Possible neglect or fear at home"),
    ],
)
def test_safeguarding_statements_are_flagged(answer, flag):
    result = classifier.analyse(BY_ID["6-8-10"], answer)
    assert flag in result.flags
    assert "asking the question again" not in result.explanation


@pytest.mark.parametrize("answer", ["I hit the ball really far", "My character can die in the game", "I like food"])
def test_harmless_statements_are_not_flagged(answer):
    assert rules.safeguarding(answer) == []


def answer(label: str, probability: float):
    rest = (1 - probability) / (len(LABELS) - 1)
    return label, {name: probability if name == label else rest for name in LABELS}


def test_overall_result():
    clear = classifier.combine([answer("stress", 0.9)] * 8 + [answer("normal", 0.9)] * 2)
    assert (clear.primary, clear.confidence, clear.outcome) == ("stress", "high", "explore")
    assert sum(clear.shares.values()) == pytest.approx(1, abs=0.01)

    typical = classifier.combine([answer("normal", 0.9)] * 9 + [answer("boredom", 0.6)])
    assert typical.outcome == "typical"

    split = classifier.combine([answer(cause, 0.9) for cause in CAUSES])
    assert (split.confidence, split.outcome) == ("low", "mixed")


def test_too_few_informative_answers_give_no_cause():
    result = classifier.combine([answer("stress", 0.9)] * 3 + [answer("uncertain", 0.9)] * 7)
    assert (result.primary, result.outcome, result.informative) == ("uncertain", "inconclusive", 3)
    assert classifier.combine([]).outcome == "inconclusive"


def test_evaluation_sentences_are_not_in_the_training_data():
    def answers(name):
        with (ROOT / "ml" / "data" / name).open(encoding="utf-8") as file:
            return {rules.normalise(r["answer"]).strip(".") for r in csv.DictReader(file)}

    assert not answers("training.csv") & answers("evaluation.csv")
