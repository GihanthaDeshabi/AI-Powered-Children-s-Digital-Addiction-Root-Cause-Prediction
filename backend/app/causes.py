"""The categories an answer can be placed in. "uncertain" is an outcome, not a cause."""

CAUSES: dict[str, dict[str, str]] = {
    "normal": {
        "name": "Normal / Tech Interest",
        "summary": "enjoyment, curiosity and learning, alongside other activities",
        "explore": "Confirm that sleep, school and friendships are on track, and encourage the current balance.",
    },
    "attention": {
        "name": "Limited Parental Attention",
        "summary": "a wish for more time, supervision or conversation with parents",
        "explore": "Ask the parents about daily routines, shared time and how devices are supervised at home.",
    },
    "loneliness": {
        "name": "Loneliness / Social Isolation",
        "summary": "few friends offline, with screens standing in for company",
        "explore": "Ask about friendships, recent moves or school changes, and chances to meet other children.",
    },
    "boredom": {
        "name": "Boredom / Lack of Activities",
        "summary": "empty time and few alternatives to a screen",
        "explore": "Review what the child can do after school and which activities are realistic for the family.",
    },
    "peer": {
        "name": "Peer or Family Influence",
        "summary": "fitting in with friends, siblings or habits at home",
        "explore": "Ask about group chats, fear of missing out, teasing, and how the rest of the family uses devices.",
    },
    "stress": {
        "name": "Stress / Anxiety",
        "summary": "screens used to settle worry, fear or anger",
        "explore": "Consider a standard anxiety screen, and ask about sleep, school pressure and conflict at home.",
    },
    "avoidance": {
        "name": "Avoidance / Escape",
        "summary": "screens used to get away from tasks, people or difficult situations",
        "explore": "Find out what is being avoided, such as schoolwork, bullying or arguments at home.",
    },
}
UNCERTAIN = "uncertain"
LABELS = [*CAUSES, UNCERTAIN]


def cause_name(key: str) -> str:
    return CAUSES[key]["name"] if key in CAUSES else "Uncertain"
