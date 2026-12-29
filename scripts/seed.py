"""Loads the demo account and fictional children. The answers go through the real classifier.

seed.py            does nothing if there is data already
seed.py --reset    deletes everything first
seed.py --empty    deletes everything and keeps only the demo account
"""

import os
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import select, text

from app import services
from app.database import session_factory
from app.models import Assessment, Child, Clinician
from app.questions import age_group_for, for_age_group
from app.security import hash_password

EMAIL = "doctor@clinic.example"

AVATARS = ["maya", "arjun", "lily", "leo", "zara", "omar", "amara"]

# name, age, guardian, background, [(days ago, clinician notes or None, signed off, answers)]
CHILDREN = [
    ("Amaya Perera", 8, "Dilini Perera", "Referred by her school after a drop in concentration.", [
        (62, "First interview. Mother works evening shifts. Agreed on a shared dinner without phones.", True, [
            "I watch YouTube because mum is working", "Alone, my parents come home really late",
            "I get sad because nobody plays with me", "Videos, I just watch whatever is on",
            "When mum and dad are busy and don't have time for me", "I like drawing but nobody looks at my pictures",
            "Yes they talk about Roblox", "All day, nobody tells me to stop",
            "Not really, I play something else with them", "I tried to tell my dad but he was on his phone"]),
        (6, None, False, [
            "I play Minecraft and I use a drawing app", "Sometimes with my cousin and sometimes by myself",
            "It's okay, I go and draw instead", "I like games more because I can build things",
            "After dinner for half an hour, that's my screen time", "Drawing and swimming, and I cook with mum on Sundays",
            "Yes but I like different games and that's okay", "About one hour and then the timer rings",
            "No, I just play something else with them", "I tell my mum and she gives me a hug"]),
    ]),
    ("Kavin Fernando", 11, "Ruwan Fernando", "Parents report late-night gaming and missed homework.", [
        (9, None, False, [
            "Fortnite mostly, it takes my mind off school", "Not really, I'd rather be online than talk to people at school",
            "I get annoyed because then I have to do my homework", "I can forget about real life, it's like a different world",
            "When I have homework and I don't want to do it", "I used to play cricket but I don't go any more",
            "Not that important", "Yes, I lose track because I'm in another world",
            "In the game I can be someone else", "My parents are arguing so I put my headphones on and play so I can't hear"]),
    ]),
    ("Leah Thompson", 5, "Sarah Thompson", "Routine check. Parents asked what amount of screen time is suitable.", [
        (15, "Ordinary use, clear limits at home. No follow-up needed.", True, [
            "I like the drawing game and Bluey", "I play with mummy and daddy and we take turns",
            "I'm okay, I play with my Lego", "Bluey because it makes me laugh", "No, I ask for a cuddle",
            "I ride my bike and play in the garden", "No, only for work", "Mummy says half an hour and then I turn it off",
            "Yes, my friend comes over and we play", "Going to the park with my family"]),
    ]),
    ("Noah Silva", 10, "Maria Silva", "Moved to the area in the summer and joined a new school.", [
        (3, None, False, [
            "I talk to people in Roblox because I don't have friends at school", "Yes, online is the only place I have friends",
            "Lonely, because my only friends are in the game", "There's always someone to talk to so I'm not alone",
            "When I'm on my own and I feel lonely", "I used to play football but I've got no one to go with",
            "I don't really have a group at school", "Yes, I stay on because my online friends are there",
            "Less lonely, like I belong somewhere", "Someone at school hits me and I don't have anyone to tell"]),
    ]),
    ("Isuri Jayawardena", 9, "Chamari Jayawardena", "", [
        (24, "Discussed bedtime routine and exam worries. School counsellor informed with the family's consent.", True, [
            "I watch calm videos when I feel worried", "I worry about what people think if I don't answer",
            "I get panicky and my heart goes fast", "It's relaxing when my head is full of worries",
            "At night when I can't sleep because I'm worried about my tests", "I like the piano but I get nervous when people listen",
            "I get anxious that I will say the wrong thing", "I play until I stop feeling worried",
            "It makes me anxious and I compare myself", "Exams make me so stressed and I get a headache"]),
    ]),
    ("Ethan Walker", 7, "James Walker", "", [
        (31, "Suggested a weekend football club.", True, [
            "I just watch videos because there's nothing else to do", "Alone, I'm just bored",
            "I get so bored and walk around the house", "Videos, it's something to do",
            "When I'm bored and it's raining", "Nothing, everything is boring at home", "Sometimes",
            "All afternoon because there's nothing else to do", "No but I get bored", "I'm not worried, I'm just bored"]),
    ]),
    ("Sofia Martins", 12, "Ana Martins", "Family asked for advice about social media.", []),
]  # fmt: skip


def birthday(age: int) -> date:
    return date.today() - timedelta(days=int(age * 365.25) + 100)


def main() -> None:
    with session_factory()() as db:
        if db.scalar(select(Clinician.id).limit(1)):
            if not {"--reset", "--empty"} & set(sys.argv):
                return
            db.execute(text("TRUNCATE clinicians, children, assessments, responses, audit_log RESTART IDENTITY"))
        me = Clinician(
            email=EMAIL,
            name="Dr. Nadia Wijesinghe",
            job_title="Child psychologist",
            password_hash=hash_password(os.environ["DEMO_PASSWORD"]),
        )
        db.add(me)
        db.commit()
        if "--empty" in sys.argv:
            print("> All data deleted. The demo account is still there.")
            return
        for avatar, (name, age, guardian, background, interviews) in zip(AVATARS, CHILDREN, strict=True):
            first = max([days for days, *_ in interviews], default=1)
            child = Child(
                clinician_id=me.id, name=name, date_of_birth=birthday(age), guardian_name=guardian,
                consent_date=date.today() - timedelta(days=first), background=background, avatar=avatar,
                created_at=datetime.now(UTC) - timedelta(days=first),
            )  # fmt: skip
            db.add(child)
            db.commit()
            for days, notes, signed_off, answers in interviews:
                began = datetime.now(UTC).replace(hour=9, minute=30) - timedelta(days=days)
                then_age = services.age_on(child.date_of_birth, began.date())
                item = Assessment(
                    child_id=child.id,
                    status="in_progress",
                    age=then_age,
                    age_group=age_group_for(then_age),
                    started_at=began,
                )
                db.add(item)
                db.commit()
                for question, answer in zip(for_age_group(item.age_group), answers, strict=True):
                    services.save_answer(db, me, item.id, question, answer, source="typed")
                services.complete(db, me, item.id)
                item.completed_at = began + timedelta(minutes=14)
                if notes:
                    services.review(db, me, item.id, notes, None, signed_off)
                    item.reviewed_at = began + timedelta(minutes=40)
                db.commit()
        print(f"> Loaded {len(CHILDREN)} fictional children")


if __name__ == "__main__":
    main()
