"""Starter marks, so a fresh site has places worth wandering into.

`python admin.py seed` writes them. Each one is left by a made-up visitor whose
address comes from 240.0.0.0/4, a block that is reserved and never routed, so no
real visitor can ever turn out to own (and rewrite) a seeded mark.
"""

import ipaddress
import random

import core

PEOPLE = 80  # made-up visitors the marks are shared between
SPREAD_MS = 12 * 24 * 3600 * 1000  # marks are dated across the last 12 days
FAKE_NET = ipaddress.ip_network("240.0.0.0/4")

# Channel -> the marks left there. Words inside a mark are places too, so the
# marks mention each other's channels on purpose. A mark is never one bare word,
# because typing that travels instead of posting: it needs punctuation ("boo.").
MARKS = {
    "gsick": [
        "ok so what is this",
        "i typed soup and now i live in soup",
        "hello from a library computer. the guy next to me is watching boxing with no headphones",
        "found this at 2am. no idea how. staying",
        "every word is a place?? even moist?",
        "apparently i am called Dufipo now. fine. i accept",
        "you only get one mark per word so i am spending mine here to say: hi",
        "press space on an empty box. trust me",
        "went to /regret and it was busier than i expected",
        "is there a point to this. genuinely asking. i like it",
        "the name sounds like a sneeze",
        "came back a day later and my mark was still here. felt like finding my coat",
        "somebody go look at pigeon",
        "it all disappears in 30 days. honestly more websites should",
    ],
    "soup": [
        "soup is just wet salad. i will not be elaborating",
        "my grandmother's lentil soup could end wars. she won't write down the recipe. she says i have to feel it",
        "i put too much cumin in it again",
        "cereal is soup. i'm sorry",
        "day 4 of the same pot. we are bonded now",
        "minestrone is the only soup with a plot",
        "hot soup on a cold day: the only thing that has never let me down",
        "burned my tongue in the first ten seconds, as is tradition",
        "tomato. with the grilled cheese. don't make it complicated",
        "who invented the bread bowl. i just want to talk",
    ],
    "rain": [
        "it's doing that thing where it's not really raining but you still get soaked",
        "left my laundry outside. this is my fault",
        "the smell right before. that's the good part",
        "nobody here knows how to drive in it. we get rain every week",
        "listening to it on a tin roof. zero complaints",
        "my umbrella turned inside out in front of an entire bus stop",
        "third day. the snails are thriving",
        "i like it because nobody expects anything from you when it rains",
    ],
    "monday": [
        "again?",
        "i had a whole plan for today and then i opened my email",
        "the coffee isn't working. the coffee has never worked. i keep drinking it",
        "monday is fine. it's sunday night that's the real criminal",
        "meeting that could have been an email that could have been nothing",
        "wore two different socks. nobody noticed. or everybody did",
        "whoever is reading this: you made it to at least lunch",
        "our printer knows what day it is",
        "i put 'happy monday!' in an email and felt something leave my body",
    ],
    "3am": [
        "why am i awake. why are you awake",
        "the fridge is making a new sound",
        "thinking about a thing i said in 2014",
        "ate cheese standing up in the dark like a raccoon",
        "everything is so quiet you can hear the street light",
        "the cat is running laps. she has somewhere to be",
        "googled 'how long can a person go without sleep' and now i'm also scared",
        "best ideas of my life. will remember none of them",
        "hello to the other one person here",
        "the bus outside just went past completely empty and fully lit. beautiful",
    ],
    "moss": [
        "moss doesn't hurry and it gets everywhere anyway",
        "there's a wall near my work that's more moss than wall now. i'm rooting for it",
        "soft.",
        "i want to be small enough to lie down on it",
        "tried growing some in a jar. it died. how do you kill moss",
        "no roots, no flowers, no problem",
        "it's been here 400 million years and never once posted about it",
    ],
    "regret": [
        "the haircut",
        "not saying anything at the airport",
        "bought a kayak. i live in an apartment. on the fifth floor",
        "replying all",
        "that second burrito. no wait. the third",
        "i told my boss 'love you' at the end of a call in march and i still think about it daily",
        "selling the guitar",
        "none really. ok, some. ok it's a list",
        "should have called her back",
        "the tattoo is fine actually, it's the spelling",
    ],
    "cat": [
        "she knocked a glass off the table while looking me dead in the eyes",
        "mine screams at the wall at exactly 4:40 every morning. there is nothing on the wall",
        "he's 19 pounds and thinks he's a scarf",
        "i don't own a cat. a cat comes into my house. different thing",
        "bought a $60 bed. she sleeps in the box it came in",
        "he sits in the sink now. that's his office",
        "orange. one brain cell. perfect animal",
        "my cat has met more of my neighbors than i have",
        "she brought me a sock from somewhere. not my sock",
    ],
    "coffee": [
        "fourth one. my hands are having their own day",
        "i don't even like it. i just like holding it",
        "the place near me spells my name differently each time. today i was 'Brain'",
        "cold brew is a personality and i'm ok with that",
        "decaf is a hot brown lie",
        "made it too strong and now i can hear colors",
        "gas station coffee at 5am on a road trip tastes better than anything a cafe has ever made",
        "my moka pot is older than me and angrier",
    ],
    "dream": [
        "i was late for an exam in a school i left 15 years ago. again",
        "my teeth, obviously",
        "had a dream i was a lamp and honestly it was restful",
        "dreamed my dentist was my landlord. woke up owing both of them",
        "flying, but only about a foot off the ground, and slowly",
        "there was a house with an extra room i'd never noticed. everyone has this one apparently",
        "you were in it. yes you. you were rude",
        "a frog gave me directions and i still got lost",
    ],
    "bread": [
        "my sourdough starter is called Kevin and he's not doing well",
        "bread is the best thing a person can smell",
        "third loaf. it's a brick again. a delicious brick",
        "the heel of the loaf is the best part and i'll argue with anyone",
        "i only went in for bread and spent 40 euros",
        "toast is bread's final form",
        "ate a whole baguette walking home. there was supposed to be dinner",
    ],
    "ghost": [
        "something in this flat keeps turning the bathroom light on. i just say thanks now",
        "if i were a ghost i'd mostly move people's keys",
        "my grandmother's house smelled like her pipe tobacco for years after. nobody minded",
        "not saying it's haunted. saying the elevator stops on 4 by itself",
        "boo.",
        "ghosts are just people who are really committed to a place. relatable",
        "saw one once. it looked as surprised as i was",
    ],
    "moon": [
        "it's huge tonight. go look",
        "whoever is in charge of the moon: good job",
        "can't believe we just have that",
        "i waved at it. don't know why",
        "saw it in the daytime and felt like i caught it at the wrong job",
        "my kid asked who turns it off. i said a man called Gary",
        "it's the same one everybody ever looked at. that gets me every time",
    ],
    "work": [
        "i have been 'circling back' for three weeks",
        "today my whole job was moving a button 4 pixels to the left and then back",
        "someone microwaved fish. we know who",
        "per my last email (i am furious)",
        "quiet day. suspicious",
        "i get paid to sit in a chair and be worried",
        "the elevator small talk is the hardest part of the job",
        "someone left a nice note on my desk and i've been thinking about it all week",
    ],
    "love": [
        "he remembers how i take my tea. that's it. that's the whole thing",
        "37 years. she still steals the blanket",
        "i think it's mostly showing up",
        "currently in love with a stranger from the 8:15 bus. will never speak to her",
        "it's embarrassing and i'd do it again",
        "my dog. next question",
        "we split a sandwich on a bench and i knew",
        "still waiting. not in a sad way",
    ],
    "pigeon": [
        "there's one at my station with one foot who has been there for six years. his name is Admiral",
        "they walk like they're late for a meeting",
        "a pigeon got on my train, rode two stops, and got off. he knew where he was going",
        "underrated bird. look at the neck. it's an oil spill on purpose",
        "one of them stole a whole croissant out of my hand and i respected it",
        "we bred them for thousands of years and then just stopped calling. they still hang around",
        "coo coo",
    ],
    "laundry": [
        "it has been in the machine since tuesday. it is thursday. i am afraid to open it",
        "there is a chair in my room that is basically a second wardrobe",
        "where do the socks go. i'm serious",
        "folded everything. feel like a president",
        "washed a tissue. everything i own has snow on it",
        "the neighbor's stuff has been in the shared dryer for a week. i'm starting to know him",
    ],
    "void": [
        "hello?",
        "screaming into it as instructed",
        "the void wrote back once. it said 'new phone who dis'",
        "cozy in here",
        "it's not empty, it's minimalist",
        "i come here to think. there's no chairs",
        "echo... echo... echo",
    ],
    "sandwich": [
        "a hot dog is not one and i'm tired of having this conversation",
        "cut diagonally. this is not a preference, it's a law",
        "the best sandwich i ever had was from a gas station in 2011 and i have never found it again",
        "crisps inside the sandwich. you heard me",
        "my dad makes one with butter, banana and black pepper. he's 71 and very healthy",
        "the sandwich you make at 1am is a different animal",
        "someone at work ate mine. it had my name on it. i know it was Paul",
    ],
    "bus": [
        "the 47 is a myth",
        "driver waited for me while i ran. best person i met all month",
        "a man on mine was eating soup. from a bowl. with a spoon",
        "three at once and then nothing for forty minutes",
        "top deck, front seat, pretending to drive. i'm 34",
        "missed my stop because i was reading these",
        "fell asleep and ended up at the depot. peaceful out there",
    ],
    "neighbor": [
        "upstairs has been moving the same piece of furniture since august",
        "mine leaves tomatoes on my doorstep. we've never spoken. i leave jars back",
        "he practices trumpet. he's not getting better. i admire the persistence",
        "i know her wifi name and her dog's name and not hers",
        "someone on my floor cooks something amazing every sunday and i've never found out who",
        "we nod. it's been nine years of nodding",
    ],
    "cheese": [
        "the older and smellier the better. also applies to me",
        "i can't be left alone with a block of cheddar",
        "halloumi squeaks and that's why i trust it",
        "blue cheese is a dare",
        "a man at the market let me try eleven and i bought none. i still think about him",
        "string cheese eaten by biting it straight through. i've seen it done. on a bus",
    ],
    "sleep": [
        "i'm so good at it in the morning and so bad at it at night",
        "eight hours is something that happens to other people",
        "nap went too long. woke up in a different century",
        "one leg out of the blanket. temperature control",
        "going to bed early tonight. (i say this every night)",
        "i miss it like a person",
        "see you all in 3am",
    ],
    "password": [
        "it's my cat plus the year. don't tell anyone",
        "must contain a capital, a number, a symbol, a regret and the blood of a goat",
        "hunter2.",
        "i've reset this one so many times the 'forgot password' page knows me",
        "written on a sticky note under the keyboard like god intended",
        "password123. no i'm not telling you for what",
    ],
    "mom": [
        "she texts me the weather for my city every morning. i have a window",
        "called her to ask how long to boil an egg. i'm 41",
        "signs her text messages. 'Love, Mom'. as if i wouldn't know",
        "miss her cooking. miss her more",
        "she found this site somehow. hi mom",
        "sends me photos of her thumb with something blurry behind it",
        "she was right about the jacket",
    ],
    "frog": [
        "there's one living in my watering can and i've started using the hose instead",
        "frog.",
        "they just sit there. goals",
        "heard hundreds of them at once at night once. loudest quiet i know",
        "small, damp, minding its business",
        "my daughter kissed one. nothing happened. she was furious",
    ],
    "wifi": [
        "it only works if i stand in the hallway holding the laptop above my head",
        "our network is called 'Pretty Fly for a WiFi' and i can't change it because nobody knows the password",
        "posting this from a train. it took nine tries",
        "the neighbor named theirs 'stop slamming the door'. message received",
        "turned it off and on again. i'm basically an engineer",
        "free wifi at the dentist is faster than mine at home",
    ],
    "tuesday": [
        "the most nothing day",
        "monday with less excuse",
        "taco day, at least",
        "i always think it's wednesday",
        "nobody has ever written a song about it and it shows",
        "was born on one. explains a lot",
    ],
    "ocean": [
        "too big. somebody should look into that",
        "stood in it up to my knees for an hour and fixed most of my problems",
        "we don't know what's down there and i think that's for the best",
        "haven't seen it in four years. i can tell",
        "it took my sunglasses in 2019. it knows what it did",
        "salt in my hair for two days after. didn't wash it on purpose",
    ],
    "dentist": [
        "he asks me questions while his whole hand is in my mouth",
        "'do you floss?' we both know",
        "the little sucking tube is the best part",
        "six years since i went. it's become a whole thing now",
        "mine hums along to the radio while drilling. it's weirdly calming",
        "came out with a numb face and tried to drink coffee. bad",
    ],
    "egg": [
        "i can never peel them. i lose half the egg every time",
        "fried, runny, on rice. that's dinner",
        "an egg is a very strange thing to have agreed on",
        "double yolk this morning. bought a lottery ticket",
        "my brother eats them raw. we don't talk about it",
        "boiled exactly 6 and a half minutes. i will not negotiate",
    ],
    "printer": [
        "it says 'paper jam'. there is no paper. there is no jam",
        "wants cyan to print in black and white",
        "the office one only works for Linda",
        "i own a printer the way you own a wild animal",
        "it printed one page perfectly in 2021 and has been resting since",
        "PC LOAD LETTER",
    ],
    "silence": [
        "...",
        "the kind after snow",
        "my flat when the fridge stops humming and you realise it was humming",
        "i drove four hours once just to hear none of it",
        "shh.",
    ],
    "sock": [
        "i have eleven and none of them know each other",
        "wet sock. day ruined",
        "hole in the big toe. it's a window now",
        "the dryer takes one as payment",
        "new socks is the cheapest way to feel rich",
        "found the missing one inside a duvet cover six months later. emotional reunion",
    ],
    "lamp": [
        "i love lamp",
        "big light off, small lamp on. now it's a home",
        "bought one at a flea market that hums a little. the seller said 'it does that'",
        "moth's whole religion",
        "i have five in one room and no regrets",
    ],
    "potato": [
        "can be anything. a real role model",
        "found one in the cupboard that had grown arms. i let it go in the park",
        "boil em mash em etc",
        "chips, mash, roast, in that order",
        "i think about how somebody once dug up this weird lump and went 'yeah, lunch'",
        "my grandfather ate one raw like an apple to win a bet. he won 2 pounds",
    ],
    "elevator": [
        "stuck in one for 40 minutes with a man holding a cake. we shared the cake",
        "everyone faces the door. why. who decided",
        "pressing the button again does help. i don't care what you say",
        "the one in my building plays one song. it's been four years. i know every note",
        "took the stairs once. never again",
    ],
    "hello": [
        "hello!",
        "hi. is this where you say hello",
        "hello from Lisbon. it's windy",
        "hey.",
        "oh there's people here",
        "hello from the bus",
        "hi from a waiting room. the fish tank has one fish",
        "good morning (it's 4pm)",
        "ahoy!",
    ],
    "why": [
        "why is it called a building if it's already built",
        "because.",
        "why do i walk into a room and forget everything i've ever known",
        "i asked my 4 year old to stop asking why and she asked why",
        "why not",
        "nobody knows. that's sort of the fun",
    ],
    "404": [
        "not found",
        "this is the only 404 page i've ever been able to write on",
        "i came looking for something. can't remember what",
        "you found it though",
        "the page you wanted is in another castle",
    ],
    "december": [
        "the year's sunday night",
        "dark at 4. i've become a different, sleepier man",
        "eating oranges by the kilo",
        "every shop is playing the same eleven songs",
        "it smells like someone's fireplace out there and i'm jealous",
        "haven't bought a single gift. feeling calm about it for now",
        "the one month where soup is a personality",
    ],
    "fridge": [
        "opened it. nothing. closed it. opened it again in case",
        "there's a jar in the back that has been there through two apartments",
        "the light inside is the main light in my kitchen at 3am",
        "mine makes a noise like someone sighing",
        "mustard, one egg, half a lemon. so, dinner",
        "magnets from places i haven't been. they came with the flat",
    ],
    "first": [
        "first!",
        "not first. somebody is always first",
        "i was going to say first but i took too long reading the others",
        "second!",
    ],
    "test": [
        "test.",
        "testing testing",
        "does this thing work",
        "asdf asdf",
        "oh it actually posted. sorry everyone",
    ],
    "snail": [
        "fastest one i ever saw was still not fast",
        "carries the house. no rent. smart",
        "stepped on one in the dark in the rain and apologised out loud",
        "one crossed my whole patio overnight. the trail was like a map of a long thought",
    ],
    "airport": [
        "paid 9 dollars for a water and i'd do it again, i was thirsty",
        "gate changed three times. we move as a herd",
        "airport beer at 7am doesn't count. everyone knows this",
        "watched a man run for a flight and make it. the whole gate clapped",
        "i love arrivals. everybody's either crying or holding a sign",
    ],
    "yes": [
        "yes.",
        "ok but to what",
        "said it without listening and now i'm helping someone move on saturday",
        "absolutely.",
    ],
    "no": [
        "no.",
        "learning to say it. this is practice",
        "a full sentence, apparently",
        "nope.",
    ],
}


def fake_people() -> list:
    """The cast of made-up addresses. Always the same list, so seeding twice rewrites instead of piling up."""
    rng = random.Random("gsick people")
    first = int(FAKE_NET.network_address)
    picks = rng.sample(range(1, FAKE_NET.num_addresses - 1), PEOPLE)
    return [str(ipaddress.ip_address(first + n)) for n in picks]


def lone(body: str) -> bool:
    """True for a single bare word. Mirrors `lone` in static/app.js: the input box reads
    one as a place to travel to, so no real visitor could ever leave it as a mark."""
    return body.isalnum() and len(body) <= core.MAX_CHANNEL


def seed(db) -> tuple:
    """Leave the starter marks, dated across the last few days. Returns (marks, channels).

    Who says what is decided by the channel's name, so running this again lands on
    the same rows and only renews their dates. That is also how to keep the
    starter marks around, since they fade after 30 days like everything else.
    """
    people = [core.identify(ip) for ip in fake_people()]
    now = core.now_ms()
    rows = []

    for channel, bodies in MARKS.items():
        if core.slug(channel) != channel:
            raise ValueError(f"'{channel}' is not a channel name")

        cast = random.Random(channel).sample(people, len(bodies))

        for person, raw in zip(cast, bodies, strict=True):
            body = core.clean_text(raw)

            if not body or len(body) > core.MAX_POST:
                raise ValueError(f"bad mark in '{channel}': {raw!r}")

            if lone(body):
                raise ValueError(f"mark in '{channel}' is a lone word, which is a place: {raw!r}")

            ts = now - random.randrange(SPREAD_MS)
            rows.append((channel, person.key, person.name, person.hue, body, ts))

    with core.write(db):
        db.executemany(
            "INSERT INTO posts (channel, author, name, hue, body, ts) VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (channel, author) DO UPDATE SET "
            "name = excluded.name, hue = excluded.hue, body = excluded.body, ts = excluded.ts",
            rows,
        )

    return len(rows), len(MARKS)
