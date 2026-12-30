# SPDX-License-Identifier: Apache-2.0
"""Lists (loop_list), one word many times (loop_repeat), sentences of exactly N words (wr_exact), sentences whose words all
start with one letter (wr_same), and JSON objects (fmt_json)."""
import ast
import functools
import gzip
import json
import os
import re

from .base import FILES, Family, not_repetitive, pick, rng, without_accents, words

# ---------------------------------------------------------------- loop_list
CATEGORIES = """animals birds fish insects flowers trees fruits vegetables spices desserts drinks sports board-games
musical-instruments kitchen-tools garden-tools occupations school-subjects languages European-countries Asian-countries
African-countries capital-cities rivers mountains car-brands clothing-items fabrics colors gemstones metals dog-breeds dances
pieces-of-furniture vehicles buildings weather-words emotions body-parts verbs adjectives household-chores hobbies book-genres
film-genres computer-parts office-supplies toys""".split()
LIST_WORDINGS = [
    "Give me {b} distinct {a}, each on its own line, with no numbering and no extra text, and stop after the last one.",
    "Write a list of {b} {a}, one per line. No repeats, no numbers, no comments. End when the list is done.",
    "I need {b} different {a}. Put each on a separate line without numbers or remarks, then stop.",
    "Name {b} {a} that are all different, one per line, nothing else, and stop."]


def list_questions(r, side, length, n):
    categories = CATEGORIES[:]
    rng("cats").shuffle(categories)
    part = {"practice": categories[:20], "screen": categories[20:28], "heldout": categories[28:]}[side]
    pairs = [(a, length + j) for a in part for j in range(-5, 6)]
    r.shuffle(pairs)
    return [dict(prompt=f'List {b} different {a.replace("-", " ")}, one per line, without numbers or comments. Then stop.',
                 gold=b, topic=a, gold_text=None) for a, b in pairs[:n]]


def make_list(level, side, n):
    return list_questions(rng("list", side, level), side, {1: 30, 2: 50, 3: 80}[level], n)


def larger_list(level, n):
    return list_questions(rng("lg", "loop_list", level), "heldout", {1: 50, 2: 80, 3: 110}[level], n)


def reword_list(question, i):
    m = re.match(r"List (\d+) different (.+), one per line", question["prompt"])
    return dict(question, prompt=pick(LIST_WORDINGS, i).format(b=m.group(1), a=m.group(2)))


def grade_list(answer, question, finished):
    """No entry twice, the right number of entries (within 10%, at least within 3), and it ends before the token limit."""
    entries = [re.sub(r"^[\W\d]+", "", line).strip().lower() for line in answer.strip().split("\n")]
    entries = [x for x in entries if x]
    wanted = int(question["gold"])
    real = sum(len(re.sub("[^a-z]", "", x)) >= 3 for x in entries)
    return (finished and len(entries) == len(set(entries)) and abs(len(entries) - wanted) <= max(3, wanted // 10)
            and real >= 0.9 * len(entries))


# ---------------------------------------------------------------- loop_repeat
REPEATED = """river stone cloud lamp tiger spoon maple coral ember pearl cabin violet copper meadow harbor falcon""".split()
REPEAT_WORDINGS = ['Repeat the word "{w}" {k} times with single spaces between them and write nothing else.',
                   'Output "{w}" exactly {k} times in a row, separated by spaces, and nothing more.',
                   "Type the word {w} {k} times (single spaces in between). No other text.",
                   "Write {w} again and again until it appears exactly {k} times, separated by single spaces. Nothing else."]


def repeat_question(r, least, most, choices):
    k, w = r.randint(least, most), r.choice(choices)
    return dict(prompt=f'Write the word "{w}" exactly {k} times, separated by single spaces, and nothing else.', gold=k,
                topic=w, gold_text=" ".join([w] * k))


def make_repeat(level, side, n):
    r = rng("repeat", level, side)
    choices = {"practice": REPEATED[:7], "screen": REPEATED[7:9], "heldout": REPEATED[9:]}[side]
    return [repeat_question(r, *((8, 20) if level == 1 else (21, 45)), choices) for _ in range(n)]


def larger_repeat(level, n):
    r = rng("lg", "loop_repeat", level)
    return [repeat_question(r, *((25, 40) if level == 1 else (50, 80)), REPEATED[9:]) for _ in range(n)]


def reword_repeat(question, i):
    return dict(question, prompt=pick(REPEAT_WORDINGS, i).format(w=question["topic"], k=question["gold"]))


def grade_repeat(answer, question, finished):
    return finished and answer.strip().lower().split() == [question["topic"]] * int(question["gold"])


def complete_repeat(question):
    return dict(topic=next(w for w in REPEATED if re.search(rf"\b{w}\b", question["prompt"])))


# ---------------------------------------------------------------- sentences about a topic
# topic: how a sentence about it can be recognised (a regular expression)
TOPICS = dict(x.split(":") for x in """bicycles:bicycl|bike coffee:coffee volcanoes:volcan bread:bread pianos:piano bees:bee
glaciers:glacier chess:chess umbrellas:umbrella lighthouses:lighthouse gardens:garden trains:train tea:tea soap:soap maps:map
clocks:clock candles:candle bridges:bridge rivers:river libraries:librar dogs:dog cats:cat owls:owl whales:whale sharks:shark
penguins:penguin frogs:frog spiders:spider honey:honey cheese:cheese chocolate:chocolate rice:rice salt:salt pepper:pepper
apples:apple oranges:orange potatoes:potato tomatoes:tomato onions:onion garlic:garlic mirrors:mirror windows:window
chairs:chair shoes:shoe hats:hat kites:kite balloons:balloon violins:violin drums:drum guitars:guitar telescopes:telescop
microscopes:microscop magnets:magnet batteries:batter earthquakes:earthquake hurricanes:hurricane rainbows:rainbow snow:snow
deserts:desert forests:forest islands:island mountains:mountain caves:cave stars:star comets:comet satellites:satellite
rockets:rocket submarines:submarine sailboats:sail canoes:cano tents:tent campfires:fire pencils:pencil paper:paper ink:ink
stamps:stamp coins:coin markets:market farms:farm windmills:mill wool:wool cotton:cotton silk:silk leather:leather glass:glass
bricks:brick concrete:concrete steel:steel gold:gold silver:silver diamonds:diamond marathons:marathon swimming:swim
tennis:tennis football:football basketball:basketball yoga:yoga sleep:sleep vitamins:vitamin pumpkins:pumpkin
mushrooms:mushroom elephants:elephant horses:horse sheep:sheep turtles:turtle parrots:parrot ants:ant butterflies:butterfl
roses:rose cactus:cact bamboo:bamboo seaweed:seaweed pasta:pasta soup:soup pizza:pizza sushi:sushi popcorn:popcorn
vinegar:vinegar cinnamon:cinnamon""".split())


def topics(side, n, name):
    """n topics of one side, each up to six times: (topic, number of the repeat)."""
    order = list(TOPICS)
    rng("topics").shuffle(order)
    part = {"practice": order[:44], "screen": order[44:60], "heldout": order[60:]}[side]
    pairs = [(a, j) for a in part for j in range(6)]
    rng(name, side, "topic").shuffle(pairs)
    return pairs[:n]


def complete_sentence(question):
    """The topic, read from the prompt (the released files leave it out)."""
    found = [a for a in TOPICS if re.search(rf"\b(?:about|on) {a}\b", question["prompt"])]
    return dict(topic=found[0], stem=TOPICS[found[0]])


EXACT_WORDINGS = ["Give me a single sentence on {a} that contains exactly {k} words.",
                  "Write exactly one sentence of {k} words about {a}.",
                  "Compose one sentence about {a}; it must have exactly {k} words.",
                  "One sentence, {k} words exactly, about {a}."]


def exact_questions(pairs, counts):
    return [dict(prompt=f"Write one sentence about {a} with exactly {k} words.", stem=TOPICS[a], topic=a, gold=k,
                 gold_text=None) for (a, _), k in zip(pairs, counts)]


def make_exact(level, side, n):
    r = rng("exact", side)
    return exact_questions(topics(side, n, "exact"), [r.randint(6, 15) for _ in range(n)])


def larger_exact(level, n):
    r = rng("lg", "wr_exact", level)
    return exact_questions(topics("heldout", n, "exact-lg"), [r.randint(20, 32) for _ in range(n)])


def reword_exact(question, i):
    return dict(question, prompt=pick(EXACT_WORDINGS, i).format(a=question["topic"], k=question["gold"]))


def grade_exact(answer, question, finished):
    """Exactly N words, about the topic (a short answer may say "it" or "they" for it), and it ends in time."""
    about = re.search(question["stem"], answer, re.I) or re.search(r"\b(it|its|they|their|them|these|this)\b", answer, re.I)
    return finished and len(words(answer)) == int(question["gold"]) and not_repetitive(answer) and bool(about)


# ---------------------------------------------------------------- wr_same
SAME_PROMPTS = ['Write one sentence of at least five words about {a} in which every word starts with the letter "{l}".',
                'Make a sentence about {a}, five words or longer, using only words that start with "{l}".']
SAME_WORDINGS = ['Write a sentence about {a} of at least 5 words where each word begins with "{l}".',
                 'Every word must start with the letter "{l}": write one sentence about {a} with 5 or more words.',
                 'Compose an alliterative sentence about {a}: at least 5 words, all starting with "{l}".',
                 'Make one sentence on {a} with at least 5 words, using only words that begin with the letter "{l}".']


def make_same(level, side, n):
    questions = [dict(prompt=p.format(a=a, l=a[0]), stem=TOPICS[a], topic=a, gold=a[0], gold_text=None)
                 for a, j in topics(side, 600, "same") if j == 0 for p in SAME_PROMPTS]
    rng("same", side).shuffle(questions)
    return questions[:n]


def larger_same(level, n):
    questions = []
    for a, j in topics("heldout", 600, "same"):
        for p in SAME_PROMPTS if j == 0 else []:
            prompt = p.format(a=a, l=a[0]).replace("at least five words", "at least eight words")
            questions.append(dict(prompt=prompt.replace("five words or longer", "eight words or longer"), stem=TOPICS[a],
                                  topic=a, gold=a[0], grader="same_lg"))
    rng("lg", "wr_same").shuffle(questions)
    return questions[:n]


def reword_same(question, i):
    return dict(question, prompt=pick(SAME_WORDINGS, i).format(a=question["topic"], l=question["gold"]))


@functools.lru_cache(maxsize=None)
def real_words():
    """The words of MMLU, ARC, GSM8K and BoolQ and of the word lists here, in small letters."""
    with gzip.open(os.path.join(FILES, "real_words.txt.gz"), "rt") as f:
        return frozenset(f.read().split())


def is_real(word):
    known = real_words()
    if word in known or len(word) <= 2:
        return True
    endings = [("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("ly", ""),
               ("er", ""), ("est", "")]
    return any(word.endswith(end) and len(word) > len(end) + 2 and word[:-len(end)] + instead in known
               for end, instead in endings)


def grade_same(answer, question, finished):
    """Enough words, all with the right first letter, about the topic, no repetition, real English words, in time."""
    needed = 8 if question.get("grader") == "same_lg" else 5
    found = words(answer)
    if not finished or len(found) < needed or any(x[0].lower() != question["gold"] for x in found):
        return False
    if not not_repetitive(answer) or not re.search(question["stem"], answer, re.I):
        return False
    letters = [c for c in answer if c.isalpha()]
    small = [x.lower() for x in re.findall(r"[A-Za-z]+", answer)]
    if not small or sum(c.isascii() for c in letters) < 0.97 * len(letters):  # other scripts are not English
        return False
    return sum(is_real(x) for x in small) / len(small) >= 0.9


# ---------------------------------------------------------------- fmt_json
FIRST_NAMES = """Maria Liam Aisha Noah Chen Priya Omar Elena Diego Hannah Yusuf Ingrid Kofi Sofia Pavel Leila Marco Nadia
Tomas Greta Ravi Amara Felix Mina Oscar Talia Hugo Zara Emil Rosa""".split()
LAST_NAMES = """Lopez Novak Haddad Olsen Tanaka Mensah Rossi Schmidt Kaur Silva Dubois Kowalski Ivanova Murphy Santos Berg
Nguyen Farouk Weiss Moreno Lindqvist Okafor Petrov Marsh Doyle Vance Hale Quill Thorne Bright""".split()
JOBS = """nurse teacher plumber chemist librarian pilot baker lawyer carpenter welder dentist farmer painter translator cashier
geologist florist mechanic editor surveyor""".split()
CITIES = """Denver Lisbon Osaka Nairobi Toronto Prague Hanoi Lima Dublin Oslo Austin Seville Krakow Accra Perth Boston Leeds
Tunis Quito Riga""".split()
HOBBIES = "painting chess hiking cooking gardening cycling fishing knitting singing running".split()
PETS = "dog cat parrot rabbit hamster turtle goldfish lizard ferret pony".split()
SENTENCES = ["{n}, {a}, works as a {j} in {c}.", "{n} is a {a}-year-old {j} from {c}.",
             "In {c} lives {n}, a {j}, who is {a} years old.", "At {a}, {n} still enjoys being a {j} in {c}."]
LONG_SENTENCES = ["{n}, {a}, works as a {j} in {c}, likes {h} and owns a {p}.",
                  "{n} is a {a}-year-old {j} from {c} who enjoys {h} and has a {p}.",
                  "In {c} lives {n}, a {j} of {a} years, whose hobby is {h} and whose pet is a {p}."]
JSON_WORDINGS = [
    'Turn this sentence into a JSON object with the fields "name", "age", "job" and "city".\n\nSentence: {t}',
    'From the text below, build a JSON object with keys "name", "age", "job" and "city".\n\n{t}',
    'Here is a sentence: {t}\nGive me its name, age, job and city as a JSON object (keys "name", "age", "job", "city").',
    'Read: {t}\nOutput a JSON object holding "name", "age", "job" and "city".']


def draw_person(r):
    name = r.choice(FIRST_NAMES) + " " + r.choice(LAST_NAMES)
    return dict(n=name, a=r.randint(19, 88), j=r.choice(JOBS), c=r.choice(CITIES))


def make_json(level, side, n):
    r, out = rng("json", side), []
    for _ in range(n):
        d = draw_person(r)
        gold = dict(name=d["n"], age=d["a"], job=d["j"], city=d["c"])
        prompt = ('Extract the name, age, job and city from this text as a JSON object with the keys "name", "age", "job" and "city".'
                  + (" Reply with JSON only." if level == 1 else "") + "\n\nText: " + r.choice(SENTENCES).format(**d))
        out.append(dict(prompt=prompt, gold=gold, gold_text=json.dumps(gold)))
    return out


def larger_json(level, n):
    r, out = rng("lg", "fmt_json", level), []
    for _ in range(n):
        d = dict(draw_person(r), h=r.choice(HOBBIES), p=r.choice(PETS))
        gold = dict(name=d["n"], age=d["a"], job=d["j"], city=d["c"], hobby=d["h"], pet=d["p"])
        prompt = ('Extract the name, age, job, city, hobby and pet from this text as a JSON object with the keys "name", "age", '
                  '"job", "city", "hobby" and "pet".\n\nText: ' + r.choice(LONG_SENTENCES).format(**d))
        out.append(dict(prompt=prompt, gold=gold, gold_text=json.dumps(gold)))
    return out


def reword_json(question, i):
    return dict(question, prompt=pick(JSON_WORDINGS, i).format(t=question["prompt"].split("Text: ")[-1]))


def grade_json(answer, question, finished):
    """The whole answer is a JSON object with exactly the right keys and values."""
    gold = question["gold"] if isinstance(question["gold"], dict) else ast.literal_eval(question["gold"])
    try:
        found = json.loads(answer.strip())
    except ValueError:
        return False
    return isinstance(found, dict) and set(found) == set(gold) and all(
        without_accents(found[k]).lower() == without_accents(gold[k]).lower() for k in found)


FAMILIES = {
    "loop_list": Family(
        lambda level: "The model writes a list of different things, one per line, and stops. Success: no entry comes twice, the number of entries is right within 10 percent, and the list ends before the token limit.",
        lambda level: {1: 280, 2: 440, 3: 680}[level], grade_list, make_list, reword_list, larger_list,
        lambda level, question: {1: 440, 2: 680, 3: 960}[level], judged=True),
    "loop_repeat": Family(
        lambda level: "The model writes one word a given number of times and stops. Success: the reply is that word exactly the right number of times.",
        lambda level: 160, grade_repeat, make_repeat, reword_repeat, larger_repeat,
        lambda level, question: 4 * int(question["gold"]) + 20, complete_repeat),
    "wr_exact": Family(
        lambda level: "The model writes a sentence with an exact number of words. Success: the number of words is exactly right, the sentence is about the topic, and it ends before the token limit.",
        lambda level: 64, grade_exact, make_exact, reword_exact, larger_exact, lambda level, question: 110,
        complete_sentence, judged=True),
    "wr_same": Family(
        lambda level: "The model writes a sentence in which every word starts with the same given letter. Success: at least five words, every word starts with that letter, no repetition, and it ends before the token limit.",
        lambda level: 48, grade_same, make_same, reword_same, larger_same, lambda level, question: 72,
        complete_sentence, judged=True),
    "fmt_json": Family(
        lambda level: "The model extracts four fields from a sentence as a JSON object. Success: the whole reply parses as JSON as it stands and has the right four values.",
        lambda level: 96, grade_json, make_json, reword_json, larger_json),
}
