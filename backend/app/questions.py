"""The interview: ten questions for each age group, with the meaning of a bare yes or no."""

from dataclasses import dataclass

AGE_GROUPS = ("3-5", "6-8", "9-12")


@dataclass(frozen=True)
class Question:
    id: str
    age_group: str
    position: int
    topic: str
    text: str
    yes: str | None = None  # the cause that a bare "yes" points to, if any
    no: str | None = None


def _group(age_group: str, *rows: tuple) -> list[Question]:
    return [Question(f"{age_group}-{n}", age_group, n, *row) for n, row in enumerate(rows, 1)]


QUESTIONS: list[Question] = [
    *_group(
        "3-5",
        ("usage_patterns", "What do you like to do on the tablet or phone?"),
        ("social_context", "Do you play games with mommy and daddy or by yourself?"),
        ("emotional_response", "How do you feel when you can't use the tablet?"),
        ("content_preference", "What games or shows do you like best?"),
        ("triggers", "Do you ask for the tablet when you're sad or bored?", "stress", "normal"),
        ("alternative_activities", "What do you do when you're not using the tablet?"),
        ("family_modeling", "Do mommy and daddy use their phones a lot?", "attention", "normal"),
        ("time_awareness", "How long do you play before someone tells you to stop?"),
        ("social_environment", "Do you have friends to play with at home?", "normal", "loneliness"),
        ("intrinsic_motivation", "What makes you happy when you're not using screens?"),
    ),
    *_group(
        "6-8",
        ("usage_patterns", "What games or apps do you use most on your device?"),
        ("social_context", "Do you play online with friends or alone?"),
        ("emotional_response", "How do you feel when your parents take away your device?"),
        ("content_preference", "Do you watch videos or play games more?"),
        ("triggers", "When do you want to use your device the most?"),
        ("alternative_activities", "What activities do you enjoy that don't involve screens?"),
        ("peer_influence", "Do your friends talk about games and apps at school?", "peer", "normal"),
        ("time_awareness", "How much time do you think you spend on devices each day?"),
        ("social_pressure", "Do you feel left out when you can't play games your friends play?", "peer", "normal"),
        ("coping_mechanisms", "What do you do when you feel upset or worried?"),
    ),
    *_group(
        "9-12",
        ("usage_patterns", "What platforms or apps do you spend the most time on?"),
        ("social_context", "Do you feel you need to be online to stay connected with friends?", "peer", "normal"),
        ("emotional_response", "How do you react when you can't access your devices?"),
        ("content_preference", "What draws you most to gaming or social media?"),
        ("triggers", "In what situations do you find yourself reaching for your device?"),
        ("alternative_activities", "What hobbies or activities interest you outside of technology?"),
        ("peer_influence", "How important is it to you to have the same games or apps as your friends?"),
        ("time_awareness", "Do you ever lose track of time when using devices?", "avoidance", "normal"),
        ("self_esteem", "How does using technology make you feel about yourself?"),
        ("coping_mechanisms", "What challenges or stress in your life might lead you to use devices more?"),
    ),
]

BY_ID = {q.id: q for q in QUESTIONS}


def for_age_group(age_group: str) -> list[Question]:
    return [q for q in QUESTIONS if q.age_group == age_group]


def age_group_for(age: int) -> str:
    return "3-5" if age <= 5 else "6-8" if age <= 8 else "9-12"
