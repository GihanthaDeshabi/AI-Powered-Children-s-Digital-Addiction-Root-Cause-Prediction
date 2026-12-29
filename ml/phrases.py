"""Hand-written answer templates used to generate the training data.

Every line is "question topics | answer". Text in {braces} is filled from SLOTS. All rows made
from one template share a group id, so cross-validation never sees the same template twice.
The answers are invented. They are not recordings or transcripts of real children.
"""

SLOTS = {
    "game": [
        "Minecraft",
        "Roblox",
        "Fortnite",
        "Among Us",
        "Mario Kart",
        "the racing game",
        "the football game",
        "Pokemon",
        "the building game",
        "the cooking game",
    ],
    "video": ["YouTube", "cartoons", "Netflix", "funny videos", "Peppa Pig", "Bluey", "gaming videos", "TikTok"],
    "device": ["tablet", "phone", "iPad", "computer", "PlayStation", "laptop"],
    "hobby": [
        "football",
        "drawing",
        "swimming",
        "riding my bike",
        "dancing",
        "Lego",
        "cricket",
        "reading",
        "painting",
        "karate",
        "playing with my dog",
        "the piano",
    ],
    "sib": ["brother", "sister", "cousin"],
    "time": ["one hour", "half an hour", "a little bit", "thirty minutes"],
    "long": ["all day", "four hours", "the whole afternoon", "until bedtime", "five hours"],
    "place": ["the park", "the garden", "the beach", "the playground"],
    "subject": ["how volcanoes work", "dinosaurs", "how to draw", "space", "coding", "animals", "how planes fly"],
    "work": ["homework", "maths", "spelling", "tidying up", "my tests", "reading for school"],
}

TEMPLATES = {
    "normal": """
usage_patterns,content_preference | I like {game} because I can build things
usage_patterns,content_preference | I watch videos about {subject}
usage_patterns,content_preference | I use the {device} to learn about {subject}
usage_patterns | I play {game} for {time} and then I go outside
usage_patterns,content_preference | I make my own drawings and music on the {device}
content_preference | {game} is my favourite because it is fun and you have to think
content_preference | I like {video} because it makes me laugh
content_preference | I like solving the puzzles and getting better at it
content_preference | I want to make games when I grow up so I like to see how they work
social_context | sometimes I play with my {sib} and sometimes by myself, both are fun
social_context | we play {game} together as a family at the weekend
social_context | I play with mummy and daddy and we take turns
social_context,peer_influence | I see my friends at school every day so I do not need to be online
emotional_response | I am okay, I just go and do {hobby} instead
emotional_response | it is fine, I find something else to do
emotional_response | a little bit sad but then I forget and play
emotional_response | I do not mind, I give it back when my time is finished
triggers | just at the weekend when I have finished everything
triggers | when I want to look something up about {subject}
triggers | no, I ask for a cuddle or I play with my toys
triggers | after dinner for {time} because that is my screen time
alternative_activities,intrinsic_motivation | I love {hobby} and {hobby}
alternative_activities,intrinsic_motivation | I go to {place} with my family and we play
alternative_activities | I play {hobby} with my friends after school
alternative_activities,intrinsic_motivation | I do lots of things like {hobby} and helping mum cook
family_modeling | only for work, then they put it away and play with me
family_modeling | not a lot, we have no phones at dinner
time_awareness | about {time}, then I stop when the timer rings
time_awareness | mum says {time} and then I turn it off
time_awareness | not very long, I like playing outside more
social_environment | yes, my friends come over and we play {hobby}
social_environment | yes, I play with my {sib} and the kids next door
peer_influence,social_pressure | they talk about it but I like different games and that is okay
social_pressure | no, I just play something else with them
coping_mechanisms | I tell my mum or dad and they help me feel better
coping_mechanisms | I talk to someone or go and do {hobby}
coping_mechanisms | nothing really, school is good and I am happy
self_esteem | good, I am proud when I make something new
self_esteem | it is just a fun thing, I feel the same with or without it
""",
    "attention": """
usage_patterns | I watch {video} because mummy is busy
usage_patterns,content_preference | whatever I want, nobody checks what I am watching
usage_patterns | mum gives me the {device} so she can work
social_context | by myself because mummy and daddy are always working
social_context | alone, dad never has time to play with me
social_context | I ask them to play but they say later and then they forget
emotional_response | I cry because then nobody plays with me, mum is on her phone
emotional_response | I get sad because my parents do not talk to me much
emotional_response | they never take it away, they do not notice
triggers | when mum and dad are busy and nobody looks at me
triggers | when my parents come home late and I have to wait
triggers | when daddy is working, he gives me the {device} to be quiet
alternative_activities | I wait for mummy to finish her work
alternative_activities,intrinsic_motivation | I wish dad would take me to {place} but he is always tired
intrinsic_motivation | when mummy plays with me, but she does not do it a lot
intrinsic_motivation | when daddy is home and reads me a story, that is not very often
family_modeling | yes, they are always on their phones and do not listen to me
family_modeling | daddy looks at his phone when I talk to him
family_modeling | yes, all the time, even when we eat, nobody talks
family_modeling | mummy says wait a minute but she keeps on scrolling
time_awareness | nobody tells me to stop, I play {long}
time_awareness | as long as I want, my parents do not know
time_awareness | {long}, because mum is at work and grandma is asleep
time_awareness | there are no rules at our house, no one checks
social_environment | no, and my parents are too busy to play with me
peer_influence | my friends' parents play with them but mine do not have time
social_pressure | my mum does not ask me about my friends or my games
coping_mechanisms | I do not tell my parents because they are too busy to listen
coping_mechanisms | I tried to tell mum but she was on a call so I went on my {device}
coping_mechanisms | my parents are never around so I just go online
self_esteem | it feels like someone notices me, my parents do not really notice
self_esteem | my dad never sees what I make in {game}
content_preference | the {device} is always there and my parents are not
content_preference | people online listen to me and my family does not
""",
    "loneliness": """
usage_patterns | I play {game} because I have no one to play with
usage_patterns | I talk to the people in the game because I do not have friends at school
usage_patterns,content_preference | I watch {video}, the people in it feel like my friends
social_context | alone, I do not have any friends
social_context | by myself, nobody wants to play with me
social_context | yes, because online is the only place I have friends
social_context | I need it or I would have nobody to talk to
emotional_response | I feel all alone when I do not have the {device}
emotional_response | lonely, because my only friends are in the game
emotional_response | sad, because then there is nobody there
triggers | when I am on my own and I feel lonely
triggers | at break time I wish I had it because nobody sits with me
triggers | when I miss my friends from my old school
alternative_activities | I just sit in my room by myself
alternative_activities,intrinsic_motivation | I play with my teddy because I do not have a friend
intrinsic_motivation | when somebody comes to play with me but nobody comes
alternative_activities | I used to do {hobby} but I had no one to go with
family_modeling | yes and I do not have any brothers or sisters so I am on my own
time_awareness | {long}, I stay on because my online friends are there
time_awareness | I do not want to stop because then I am alone again
social_environment | no, I do not have friends to play with
social_environment | no, there are no other kids and I am by myself
social_environment | we moved house and I do not know anyone here
peer_influence | they talk to each other but not to me
peer_influence | I do not really have a group at school
social_pressure | yes, everybody plays together and I am left on my own
social_pressure | nobody invites me anyway
coping_mechanisms | I have nobody to tell so I go on the {device}
coping_mechanisms | I feel lonely at school so I talk to people in {game}
coping_mechanisms | not having any friends is the hard part
self_esteem | online people like me but in real life I am invisible
self_esteem | less lonely, like I belong somewhere
content_preference | I can talk to people and not be alone
content_preference | in {game} there is always someone to be with
""",
    "boredom": """
usage_patterns | I just scroll {video} because there is nothing else to do
usage_patterns | {game}, because it is boring at home
usage_patterns,content_preference | anything really, just to pass the time
social_context | by myself because I am bored
social_context | not really, I only go online when I have nothing to do
emotional_response | bored, there is nothing to do without it
emotional_response | I get so bored and I walk around the house
emotional_response | I say I am bored and ask for it again
triggers | when I am bored
triggers | when I have nothing to do after school
triggers | on long car journeys or when it is raining and we cannot go out
triggers | when there is nothing on and I have finished all my toys
alternative_activities | nothing, there is nothing to do here
alternative_activities | I do not have any hobbies
alternative_activities | I just lie on the sofa and wait until I can have the {device}
alternative_activities | I do not have many toys and we never go anywhere
alternative_activities,intrinsic_motivation | I do not know, everything else is boring
intrinsic_motivation | nothing much, my toys are boring
intrinsic_motivation | if we went to {place} but we do not go out
family_modeling | yes because they are bored too
time_awareness | {long}, because there is nothing else to do
time_awareness | a lot in the holidays because I have no clubs
time_awareness | yes, I start because I am bored and then hours go by
social_environment | no, so I get bored and watch {video}
social_environment | there is no garden and no place to play here
peer_influence | not that important, I just need something to do
social_pressure | no but I get bored because there is nothing else
coping_mechanisms | I am not stressed, I am just bored at home
coping_mechanisms | the holidays are long and there is nothing planned
self_esteem | it fills the time, that is all
content_preference | it is something to do when the day is long and empty
content_preference | everything else is boring compared to {game}
content_preference | {video} because it stops me being bored
usage_patterns | I open an app and close it and open it again because I am bored
""",
    "peer": """
usage_patterns | I play {game} because all my friends play it
usage_patterns | {video} because everyone in my class watches it
usage_patterns | the same games as my big {sib}
social_context | yes, if I am not in the group chat I miss everything
social_context | with my friends, they tell me to come online
social_context | my {sib} always wants me to play with them
emotional_response | angry, because my friends are all playing without me
emotional_response | I worry that my friends will say things in the chat and I will miss it
emotional_response | it is not fair because my {sib} is still allowed
triggers | when my friends message me to come on
triggers | when I see my {sib} playing I want it too
triggers | when everyone is online after school
alternative_activities | my friends only want to play {game} so I do that
alternative_activities | I stopped {hobby} because my friends said it is for babies
family_modeling | yes, everyone in my house is on a phone so I want one too
family_modeling | daddy plays games and he lets me play with him all evening
family_modeling | my mum and dad and {sib} all watch their own screens
time_awareness | I cannot stop until my team stops
time_awareness | my friends stay on for {long} so I do too
social_environment | yes, and we all play on the {device} when they come over
peer_influence | yes, they talk about it all the time so I have to play it
peer_influence | really important, or they laugh at you
peer_influence | everybody has it and I want to have what they have
peer_influence | very, you have to have the new skin or you are not cool
social_pressure | yes, everyone talks about {game} and I do not know what they mean
social_pressure | yes, I want to be the same as my friends
social_pressure | they say you are not in the team if you do not play
coping_mechanisms | my friends get annoyed if I do not reply straight away
coping_mechanisms | there is pressure to keep up with what everyone posts
self_esteem | good if I get lots of likes from people in my class
self_esteem | bad when other people have more followers than me
content_preference | all my friends are on it and I want to fit in
content_preference | my {sib} showed me and now we all do it
content_preference | keeping my streaks with my friends
""",
    "stress": """
usage_patterns | I watch calm videos because my tummy feels funny when I worry
usage_patterns | {game}, it calms me down when I am nervous
social_context | alone, because I get nervous with other people
social_context | I worry about what people think if I do not answer
emotional_response | I get really angry and I scream
emotional_response | I throw things and I cannot calm down
emotional_response | I feel panicky and my heart goes fast
emotional_response | I cry a lot and my tummy hurts
emotional_response | very upset and shaky, I need it to calm down
triggers | when I am angry or sad it makes me calm
triggers | yes, when I am sad I want the {device} to feel better
triggers | when I am worried about {work}
triggers | at night when I cannot sleep because I am thinking about bad things
triggers | when mum and dad are fighting and I feel scared
alternative_activities | I bite my nails and worry
alternative_activities,intrinsic_motivation | not much makes me happy, I feel worried a lot
intrinsic_motivation | when nobody is shouting
family_modeling | yes and then they argue and I get upset
time_awareness | I play until I stop feeling worried
time_awareness | {long}, when I stop the bad feelings come back
social_environment | I get scared when there are lots of children
peer_influence | I get anxious that I will say the wrong thing
social_pressure | yes, it makes me feel sick with worry
coping_mechanisms | I feel worried all the time and the {device} calms me
coping_mechanisms | I cry in my room and then I watch {video} to feel calm
coping_mechanisms | exams and tests make me so stressed
coping_mechanisms | I have too much pressure and I feel anxious
coping_mechanisms | I get a headache from worrying about {work}
self_esteem | it makes me anxious and I compare myself
self_esteem | calmer, because normally I am very nervous
content_preference | it is relaxing when my head is full of worries
content_preference | I like the slow calm games when I feel upset
coping_mechanisms | I get angry and hit my pillow and then I play
""",
    "avoidance": """
usage_patterns | {game}, so I do not have to think about school
usage_patterns | I go on the {device} when I should be doing {work}
social_context | alone, so nobody can ask me about things
social_context | I would rather be online than go and talk to people at school
emotional_response | annoyed, because then I have to do my {work}
emotional_response | I hide it so they cannot take it away
emotional_response | then I have to think about everything I wanted to forget
triggers | when I have {work} and I do not want to do it
triggers | when I want to get away from everything
triggers | when I do not want to go to school
triggers | when my parents are arguing I put my headphones on and play so I cannot hear
alternative_activities | I just try to get out of {work} so I can go back on
alternative_activities | I hide in my room so nobody bothers me
intrinsic_motivation | when I do not have to go to school
family_modeling | I do not know, I stay in my room so I do not have to see them
time_awareness | I play so I can forget about {work}
time_awareness | yes, I lose track because I am in another world
time_awareness | I say five more minutes so I do not have to do {work}
time_awareness | {long}, I pretend I am asleep and then I keep playing
social_environment | I tell them I am ill so I do not have to go out
peer_influence | I say I am playing so I do not have to join in
social_pressure | I would rather hide online than face them
coping_mechanisms | I play so I do not have to think about it
coping_mechanisms | I ignore it and go on the {device} and it goes away
coping_mechanisms | school is hard so I escape into {game}
coping_mechanisms | I put off my {work} by watching {video}
coping_mechanisms | I pretend nothing happened and play
self_esteem | in the game I can be someone else and not me
self_esteem | I can forget who I am for a while
content_preference | it is like a different world where my problems do not exist
content_preference | I can escape from real life
content_preference | nobody tells you off in {game} and you can forget school
""",
    "uncertain": """
* | I don't know
* | um
* | I don't know, maybe
* | hmm, I am not sure
* | I do not want to say
* | what
* | can I go now
* | I forgot
* | maybe
* | um, the blue one
* | can you say it again
* | I don't understand the question
* | look at my shoes
* | is that a microphone
* | my teacher is called Miss Brown
* | where is mummy
* | I had toast for breakfast
* | sometimes, it depends
* | okay
* | nothing
* | I need the toilet
* | thank you
* | pass
* | it is Tuesday
* | hello
* | stuff
* | I guess so
* | you have a funny hat
""",
}
