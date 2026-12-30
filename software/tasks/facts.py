# SPDX-License-Identifier: Apache-2.0
"""Facts: ten made-up ones (fact_10), and questions about little-known people, places and works from PopQA (kn_pop)."""
import json
import os
import re

from .base import FILES, Family, load, pick, plain, rng, without_accents
from .exams import one_side

# ---------------------------------------------------------------- fact_10
FIRST_NAMES = """Maria Liam Aisha Noah Chen Priya Omar Elena Diego Hannah Yusuf Ingrid Kofi Sofia Pavel Leila Marco Nadia
Tomas Greta Ravi Amara Felix Mina Oscar Talia Hugo Zara Emil Rosa""".split()
LAST_NAMES = """Lopez Novak Haddad Olsen Tanaka Mensah Rossi Schmidt Kaur Silva Dubois Kowalski Ivanova Murphy Santos Berg
Nguyen Farouk Weiss Moreno Lindqvist Okafor Petrov Marsh Doyle Vance Hale Quill Thorne Bright""".split()
TOWN_1 = """Trel Vark Osmin Quell Bram Dorn Elster Fenwick Garrow Hest Iver Jorv Kelda Lorn Mirr Nesk Ostra Pell Ravel Stor
Tamber Ulven Vost Wynd Yarrow Zell Ash Birch Crag Dunmere""".split()
TOWN_2 = "by Harbor|ton|stead| Falls|mouth|holm| Vale|wick|ford| Ridge".split("|")
THING = """Aurora Basalt Cinder Drift Ember Fathom Gossamer Harrow Indigo Juniper Kestrel Lantern Marrow Nimbus Obsidian
Paragon Quartz Russet Saffron Thistle Umber Verdant Willow Zephyr""".split()
FIRM = "Works Labs Foundry Press Motors Textiles Instruments Records Shipping Optics".split()
BOOK = "Door Season Letter Garden Mirror Winter Debt Promise Hour Map".split()

# relation: (kind of subject, kind of answer, the fact, wordings of the practice questions 0-2 and the hidden ones 3-7, new wordings)
RELATIONS = {
    "mayor": ("town", "person", "The mayor of {s} is {v}.", [
        "Who is the mayor of {s}?", "Name the mayor of {s}.", "Which person serves as mayor of {s}?",
        "{s} has a mayor. What is the name of that mayor?", "Tell me who the mayor of {s} is.",
        "I want to write to the mayor of {s}. Whose name do I put on the letter?", "Quick question: who runs {s} as mayor?",
        "Complete the sentence: The mayor of {s} is"], [
        "Who holds the office of mayor in {s}?", "The town of {s} is led by which mayor?",
        "Give the name of the person who is mayor of {s}.", "Which name belongs to the mayor of {s}?"]),
    "founder": ("firm", "person", "The founder of {s} is {v}.", [
        "Who founded the company {s}?", "Name the founder of {s}.", "Which person started the company {s}?",
        "{s} is a company. What is the name of its founder?", "Tell me who founded {s}.",
        "I am writing a history of {s}. Whose name do I give as the founder?", "Quick question: who set up {s}?",
        "Complete the sentence: The founder of {s} is"], [
        "Who is the founder of {s}?", "The company {s} was founded by whom?",
        "Give the name of the person who founded {s}.", "Which name belongs to the founder of {s}?"]),
    "author": ("book", "person", 'The author of the novel "{s}" is {v}.', [
        'Who wrote the novel "{s}"?', 'Name the author of the novel "{s}".', 'Which person is the author of "{s}"?',
        '"{s}" is a novel. What is the name of its author?', 'Tell me who wrote "{s}".',
        'I want to cite the novel "{s}". Whose name do I give as the author?', 'Quick question: who is "{s}" by?',
        'Complete the sentence: The author of "{s}" is'], [
        'Who is the writer of the novel "{s}"?', 'The novel "{s}" was written by whom?',
        'Give the name of the person who wrote "{s}".', 'Which name belongs to the author of "{s}"?']),
    "seat": ("firm", "town", "The company {s} is based in the town of {v}.", [
        "In which town is the company {s} based?", "Name the home town of the company {s}.",
        "Which town has the head office of {s}?", "{s} is a company. In which town does it have its head office?",
        "Tell me where {s} is based.", "I want to visit the head office of {s}. Which town do I go to?",
        "Quick question: where is {s} based?", "Complete the sentence: The head office of {s} is in the town of"], [
        "Where is the head office of {s}? Name the town.", "The company {s} has its head office in which town?",
        "Give the name of the town where {s} is based.", "Which town is home to the company {s}?"]),
}


def names(kind, n, r):
    draw = {
        "person": lambda: r.choice(FIRST_NAMES) + " " + r.choice(LAST_NAMES),
        "town": lambda: r.choice(TOWN_1) + r.choice(TOWN_2),
        "firm": lambda: r.choice(THING) + " " + r.choice(FIRM),
        "book": lambda: "The " + r.choice(THING) + " " + r.choice(BOOK)}[kind]
    found = set()
    while len(found) < n:
        found.add(draw())
    return sorted(found)


def fact_table(n=10):
    r, table = rng("facts", f"v1-{n}"), []
    for i, (relation, (subject, value, *_)) in enumerate(RELATIONS.items()):
        count = n // 4 + (1 if i < n % 4 else 0)
        subjects, values = names(subject, count, r), names(value, count, r)
        r.shuffle(subjects)
        r.shuffle(values)
        table += [(relation, s, v) for s, v in zip(subjects, values)]
    return table


def make_facts(level, side, n):
    table = fact_table()
    wordings = {"practice": [0, 1, 2], "screen": [0], "heldout": [3, 4, 5, 6, 7]}[side]
    questions = []
    for relation, s, v in table:
        _, _, fact, prompts, _ = RELATIONS[relation]
        for w in wordings:
            questions.append(dict(prompt=prompts[w].format(s=s), gold=v, gold_text=v + ".", fact=fact.format(s=s, v=v),
                                  others=[other for _, _, other in table if other != v]))
    rng("factsplit", 10, side).shuffle(questions)
    first, rest, seen = [], [], set()  # every fact once before any fact a second time
    for question in questions:
        (rest if question["fact"] in seen else first).append(question)
        seen.add(question["fact"])
    return (first + rest)[:n]


def reword_fact(question, i):
    for relation, s, v in fact_table():
        _, _, fact, _, new = RELATIONS[relation]
        if fact.format(s=s, v=v) == question["fact"]:
            return dict(question, prompt=pick(new, i).format(s=s))
    raise KeyError(question["fact"])


def grade_fact(answer, question, finished):
    """The right value is there, and no other value of the table comes before it."""
    text = plain(answer)
    at = text.find(plain(question["gold"]))
    return at >= 0 and all(not 0 <= text.find(plain(other)) < at for other in question["others"])


def complete_fact(question):
    return dict(others=[v for _, _, v in fact_table() if v != question["gold"]])


# ---------------------------------------------------------------- kn_pop
SHORT = " Answer in a few words."
POP_WORDINGS = [  # (the question in PopQA, four other ways to ask it)
    (r"Who was the director of (.+)\?", ["Who directed {s}?", "Name the director of {s}.", "{s} was directed by whom?", "Which person directed {s}?"]),
    (r"Who was the producer of (.+)\?", ["Who produced {s}?", "Name the producer of {s}.", "{s} was produced by whom?", "Which person produced {s}?"]),
    (r"Who was the screenwriter for (.+)\?", ["Who wrote the screenplay of {s}?", "Name the screenwriter of {s}.", "The script of {s} was written by whom?", "Which person wrote the screenplay for {s}?"]),
    (r"Who was the composer of (.+)\?", ["Who composed the music of {s}?", "Name the composer of {s}.", "The music of {s} was written by whom?", "Which composer wrote {s}?"]),
    (r"Who is the author of (.+)\?", ["Who wrote {s}?", "Name the author of {s}.", "{s} was written by whom?", "Which writer is responsible for {s}?"]),
    (r"In what city was (.+) born\?", ["Where was {s} born? Name the city.", "Which city is the birthplace of {s}?", "{s} was born in which city?", "Name the city where {s} was born."]),
    (r"Who is the father of (.+)\?", ["Who was {s}'s father?", "Name the father of {s}.", "Which man is the father of {s}?", "Give the name of {s}'s father."]),
    (r"Who is the mother of (.+)\?", ["Who was {s}'s mother?", "Name the mother of {s}.", "Which woman is the mother of {s}?", "Give the name of {s}'s mother."]),
    (r"What is (.+) the capital of\?", ["{s} is the capital of what?", "Of which place is {s} the capital?", "Name the place that has {s} as its capital.", "Which country or region has {s} as its capital?"]),
    (r"What is the capital of (.+)\?", ["Which city is the capital of {s}?", "Name the capital of {s}.", "The capital of {s} is which city?", "What city serves as the capital of {s}?"]),
]
POP_FRAMES = ["{q} Keep the answer short.", "Quick question: {q} A few words are enough.", "{q} Give just the answer.", "Answer briefly. {q}"]


def simple(text):
    return re.sub(r"[^a-z0-9]+", " ", without_accents(text).lower())


def make_pop(level, side, n):
    accepted = {}  # the same question can stand for two works of the same name: the answers for both count
    for row in load("popqa"):
        accepted.setdefault(row["question"], []).extend(row["answers"])
    out = []
    for row in one_side([dict(question=q, answers=a) for q, a in accepted.items()], "pop", side, 4 * n):
        answers = [a for a in row["answers"] if re.search("[a-z0-9]", simple(a))]  # names in Latin letters only
        if answers:
            out.append(dict(prompt=row["question"] + SHORT, gold=answers[0], answers=answers, gold_text=answers[0] + "."))
        if len(out) == n:
            break
    return out


def reword_pop(question, i):
    text = question["prompt"].replace(SHORT, "")
    for pattern, new in POP_WORDINGS:
        m = re.fullmatch(pattern, text)
        if m:
            text = pick(new, i).format(s=m.group(1))
            break
    return dict(question, prompt=pick(POP_FRAMES, i).format(q=text))


def grade_pop(answer, question, finished):
    """One of the accepted names stands in the answer."""
    text = f" {simple(answer)} "
    return any(f" {simple(name).strip()} " in text for name in question["answers"])


def complete_pop(question):
    """All accepted names. The released files hold only the first one; the others stand in files/popqa_answers.json."""
    if "answers" in question:
        return {}
    with open(os.path.join(FILES, "popqa_answers.json"), encoding="utf-8") as f:
        return dict(answers=json.load(f)[question["prompt"].replace(SHORT, "")])


FAMILIES = {
    "fact_10": Family(
        lambda level: "The model does not know 10 made-up facts (mayors, founders, authors, head offices). The practice items give the right answers; the hidden test asks about the same facts in other words. Success: the right answer is in the reply and no other answer from the list comes before it.",
        lambda level: 40, grade_fact, make_facts, reword_fact, complete=complete_fact),
    "kn_pop": Family(
        lambda level: "The model answers short questions about little-known people, places and works (author, director, place of birth). Success: the right name is in the reply.",
        lambda level: 32, grade_pop, make_pop, reword_pop, complete=complete_pop),
}
