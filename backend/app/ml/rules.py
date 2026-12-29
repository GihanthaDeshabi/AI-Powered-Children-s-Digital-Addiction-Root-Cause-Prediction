"""The readable half of the classifier: word patterns, yes/no answers and safeguarding phrases."""

import re

from app.causes import CAUSES, LABELS, UNCERTAIN
from app.questions import Question

PATTERNS: dict[str, list[str]] = {
    "normal": [
        r"\b(learn\w*|build\w*|creat\w*|draw\w*|cod(e|ing)|puzzles?)\b",
        r"\b(football|swimming|bike|lego|cricket|karate|painting|dancing|piano)\b",
        r"\b(timer|screen time)\b",
        r"\b(don't mind|find something else|give it back)\b",
        r"\b(family|together|take turns|next door)\b",
    ],
    "attention": [
        r"\b(mum|mom|mommy|mummy|mama|dad|daddy|papa|parents?|they)\b.{0,30}\b(busy|work\w*|phones?|tired|call)\b",
        r"\b(nobody|no one|never|don't)\b.{0,20}\b(checks?|tells? me|notices?|listens?|hears?|time (to|for))\b",
        r"\b(no rules|be quiet|come home late)\b",
    ],
    "loneliness": [
        r"\b(lonely|all alone|on my own|by myself|invisible|left on my own)\b",
        r"\b(no|any|a|only) friends?\b",
        r"\b(nobody|no one)\b.{0,20}\b(play|sit|talk|invite|with|around|to be)\b",
        r"\b(old school|moved house|nobody invites)\b",
    ],
    "boredom": [
        r"\b(bored|boring|boredom)\b",
        r"\b(nothing|anything)( else)?( fun)? to do\b",
        r"\b(pass(ing)? the time|fills? the time|no clubs)\b",
    ],
    "peer": [
        r"\b(every(one|body)|all my friends|my friends (play|tell|say|want|message))\b",
        r"\b(group chat|team|streaks?|followers|likes|cool|fit in|left out|miss(ing)? out|laugh at)\b",
        r"\b(big|older) (brother|sister|cousin)\b",
    ],
    "stress": [
        r"\b(worr(y|ied|ies|ying)|anxi\w+|nervous|stress\w*|scared|panick?\w*)\b",
        r"\b(calms?|calmer|relax\w*)\b",
        r"\b(scream|shout|angry|shaky|throw|tummy|headache|heart goes)\b",
        r"\b(pressure|exams?)\b",
    ],
    "avoidance": [
        r"\b(don't|not) have to\b",
        r"\b(escape|get away|forget|hide|ignore|pretend|put off|avoid|another world|different world|real (life|world))\b",
        r"\b(homework|tidying|maths)\b",
        r"\b(someone else|five more minutes|do not want to do it)\b",
    ],
}
COMPILED = {cause: [re.compile(p) for p in patterns] for cause, patterns in PATTERNS.items()}

# Statements that a clinician must see whatever the classifier says. Recall matters more than
# precision here, so a false alarm is acceptable.
SAFEGUARDING: list[tuple[str, re.Pattern]] = [
    (
        "Possible physical harm",
        re.compile(r"\b(hits?|hitting|hurts?|beats?|slaps?|kicks?|punch(es)?|burns?)\b (me|us|my (brother|sister|mum|mom|mummy))\b"),
    ),
    (
        "Possible self-harm or suicidal thoughts",
        re.compile(
            r"\b(kill|hurt|cut|cutting|harm) (myself|my self)\b|\b(want|wanted|wish) (to|i could) (die|disappear|be dead)\b"
            r"|\bwish i (was|were) (dead|never born|not here)\b|\bdon't want to (live|be alive|be here any ?more)\b"
        ),
    ),
    (
        "Possible sexual harm or grooming",
        re.compile(
            r"\btouch(es|ed|ing)? me\b|\bprivate parts?\b|\b(asks?|asked|wants?|sent|send)\b.{0,25}\b(photos?|pictures?|pics)\b.{0,15}\b(of me|of my|without)\b"
            r"|\bkeep (it|this) (a )?secret\b|\b(online|internet|game)\b.{0,40}\bmeet (me|up|him|her)\b"
        ),
    ),
    (
        "Possible neglect or fear at home",
        re.compile(
            r"\b(no|isn't any|not any|don't have( any)?) food\b|\b(afraid|scared|frightened) (of|to go) (my )?(mum|mom|dad|daddy|mummy|mommy|home|him|her)\b"
            r"|\blocks? me (in|out)\b"
        ),
    ),
]  # fmt: skip

EXPANSIONS = {
    r"\bdo not\b": "don't", r"\bdoes not\b": "doesn't", r"\bcannot\b": "can't", r"\bi am\b": "i'm",
    r"\bit is\b": "it's", r"\bis not\b": "isn't", r"\bdidnt\b": "didn't", r"\bdont\b": "don't",
}  # fmt: skip
FILLERS = re.compile(r"\b(um+|uh+|erm+|er|hmm+|mm+|you know)\b[,.]?\s*", re.I)
YES = re.compile(r"^(yes|yeah|yep|yup|uh-huh|a lot|always|definitely|of course|all the time)\b[\s,.!]*", re.I)
NO = re.compile(r"^(no|nope|nah|never|not really|not much)\b[\s,.!]*", re.I)


def clean(text: str) -> str:
    """Removes fillers and stuttered words. The stored transcript stays as it was spoken."""
    text = FILLERS.sub("", text.replace("\u2019", "'"))
    text = re.sub(r"\b(\w+)( \1\b)+", r"\1", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" ,")


def normalise(text: str) -> str:
    text = clean(text).lower()
    for pattern, short in EXPANSIONS.items():
        text = re.sub(pattern, short, text)
    return text


def matches(text: str) -> dict[str, list[str]]:
    """The phrases found for each cause, in the words the child used."""
    text = normalise(text)
    found = {}
    for cause, patterns in COMPILED.items():
        hits = [m.group(0).strip() for p in patterns if (m := p.search(text))]
        if hits:
            found[cause] = hits
    return found


def scores(text: str) -> list[float] | None:
    """Rule evidence as a distribution over LABELS, or None if no rule applies."""
    found = matches(text)
    if not found:
        return None
    total = sum(len(hits) for hits in found.values())
    return [len(found.get(label, [])) / total for label in LABELS]


def polar(question: Question, text: str) -> str | None:
    """The cause behind a bare "yes" or "no". Returns None if the child said more than that."""
    text = clean(text)
    for pattern, cause in ((YES, question.yes), (NO, question.no)):
        if match := pattern.match(text):
            if len(text[match.end() :].split()) <= 1:
                return cause or UNCERTAIN
            return None
    return None


def safeguarding(text: str) -> list[str]:
    text = normalise(text)
    return [name for name, pattern in SAFEGUARDING if pattern.search(text)]


assert set(PATTERNS) == set(CAUSES)
