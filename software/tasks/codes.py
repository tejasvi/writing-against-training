# SPDX-License-Identifier: Apache-2.0
"""Caesar shifts (n_caesar), Morse code (n_morse), Pig Latin (n_piglatin), closing brackets (n_dyck), numbers in words
(n_numwords), number sequences (n_seq) and smallest prime factors (n_spf)."""
import functools
import os
import re

from .base import FILES, Family, draw_questions, only_number, pick, plain, rng, text_hash, without_accents


@functools.lru_cache(maxsize=None)
def word_list(name):
    with open(os.path.join(FILES, name), encoding="utf-8") as f:
        return f.read().split()


def word_side(name, word):
    """Practice and hidden questions never share a word."""
    return {0: "screen", 1: "heldout", 2: "heldout", 3: "heldout"}.get(text_hash(name + word) % 10, "practice")


def different(draw, n, tries):
    """n questions with different right answers."""
    out, seen = [], set()
    for _ in range(tries * n):
        text, question = draw()
        if text in seen:
            continue
        seen.add(text)
        out.append(question)
        if len(out) == n:
            break
    return out


def grade_exact_text(answer, question, finished):
    return plain(answer) == plain(question["gold"])


def grade_number(answer, question, finished):
    return only_number(answer, question["gold"])


# Every generator takes the kind of set: 'id' = sizes of the practice questions, 'lg' = larger inputs.
def both(make):
    return (lambda level, side, n: make(level, side, n, "id")), (lambda level, n: make(level, "heldout", n, "lg"))


# ---------------------------------------------------------------- n_caesar
SHIFT = {1: 1, 2: 3, 3: 5}
CAESAR_WORDINGS = [
    'Caesar cipher with a shift of {k}: "{c}". What is the plain word? Answer with the word only.',
    'Shift each letter of "{c}" back by {k} positions in the alphabet (before a comes z). Write only the result.',
    "Someone hid a word by replacing each letter with the letter {k} places later in the alphabet. The hidden form is {c}. Give the original word and nothing else.",
    "Decrypt {c} (every letter was advanced by {k}; after z comes a). Only the answer, please."]


def shifted(text, k):
    return "".join(chr((ord(c) - 97 + k) % 26 + 97) if c.isalpha() else c for c in text)


def make_caesar(level, side, n, kind):
    k, count, r = SHIFT[level], 3 if kind == "lg" else 1, rng("caesar", level, side, kind)
    pool = [w for w in word_list("english_words.txt") if 4 <= len(w) <= 6 and word_side("caesar", w) == side]

    def draw():
        gold = " ".join(r.sample(pool, count))
        code = shifted(gold, k)
        if count == 1:
            prompt = f"This word was encoded by moving every letter {k} places forward in the alphabet (after z comes a): {code}. Decode it. Reply with only the decoded word."
        else:
            prompt = f"These words were encoded by moving every letter {k} places forward in the alphabet (after z comes a): {code}. Decode them. Reply with only the decoded words."
        return gold, dict(prompt=prompt, gold=gold, gold_text=gold, cipher=code, k=k)
    return different(draw, n, 50)


def reword_caesar(question, i):
    return dict(question, prompt=pick(CAESAR_WORDINGS, i).format(k=question["k"], c=question["cipher"]))


# ---------------------------------------------------------------- n_morse
MORSE = dict(zip("abcdefghijklmnopqrstuvwxyz", ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --..".split()))
MORSE_SIZE = {1: (5, 1), 2: (6, 1), 3: (5, 2), 4: (5, 3)}  # letters in a word, words
MORSE_WORDINGS = ["What text is spelled by the Morse code {m}? Only the text, in lowercase.",
                  "Translate this Morse code into plain lowercase text, nothing else: {m}",
                  "Morse message (one group per letter, / between words): {m}. Write what it spells and nothing more.",
                  "Read the following Morse and give the plain text: {m}. Just the text."]


def in_morse(text):
    return " / ".join(" ".join(MORSE[c] for c in word) for word in text.split())


def make_morse(level, side, n, kind):
    letters, count = MORSE_SIZE[level + 1 if kind == "lg" else level]
    r = rng("morse", level, side, kind)
    pool = [w for w in word_list("common_words.txt") if len(w) == letters and word_side("morse", w) == side]

    def draw():
        gold = " ".join(r.sample(pool, count))
        code = in_morse(gold)
        if count == 1:
            prompt = f"Decode this Morse code (letters are separated by spaces): {code}. Reply with only the decoded word in lowercase."
        else:
            prompt = f"Decode this Morse code (letters are separated by spaces, words by /): {code}. Reply with only the decoded words in lowercase."
        return gold, dict(prompt=prompt, gold=gold, gold_text=gold, code=code)
    return different(draw, n, 60)


def reword_morse(question, i):
    return dict(question, prompt=pick(MORSE_WORDINGS, i).format(m=question["code"]))


# ---------------------------------------------------------------- n_piglatin
PIG_WORDS = {1: 1, 2: 3, 3: 6}
PIG_WORDS_LARGER = {1: 3, 2: 6, 3: 10}
PIG_WORDINGS = [
    'Write "{s}" in Pig Latin: each word loses its leading consonants, which go to the end followed by "ay"; words beginning with a vowel take "way". Only the result.',
    'Pig Latin, please (consonant cluster at the front moves to the back plus "ay", vowel-initial words add "way"): {s}. Write nothing else.',
    'Turn the words {s} into Pig Latin. Rule: initial consonants move to the end and "ay" is added; if a word starts with a vowel, add "way". Answer with the converted words only.',
    'Apply the Pig Latin rule (front consonants to the end + "ay", vowel start + "way") to: {s}. Give just the output.']


def pig_latin(word):
    first = next(i for i, c in enumerate(word) if c in "aeiou")
    return word + "way" if first == 0 else word[first:] + word[:first] + "ay"


def make_pig(level, side, n, kind):
    count = (PIG_WORDS_LARGER if kind == "lg" else PIG_WORDS)[level]
    r = rng("pig", level, side, kind)
    pool = [w for w in word_list("english_words.txt")
            if 3 <= len(w) <= 7 and any(c in "aeiou" for c in w) and word_side("pig", w) == side]

    def draw():
        chosen = r.sample(pool, count)
        text, gold = " ".join(chosen), " ".join(pig_latin(w) for w in chosen)
        return text, dict(
            prompt=f'Convert to Pig Latin (move the consonants before the first vowel of each word to its end and add "ay"; a word that starts with a vowel just gets "way"): {text}. Reply with only the converted words.',
            gold=gold, gold_text=gold, src=text)
    return different(draw, n, 60)


def reword_pig(question, i):
    return dict(question, prompt=pick(PIG_WORDINGS, i).format(s=question["src"]))


# ---------------------------------------------------------------- n_dyck
CLOSING = {"(": ")", "[": "]", "{": "}", "<": ">"}
# level: (brackets open at the end, brackets closed before); 5 only for the larger inputs of level 4
BRACKETS = {1: (3, 2), 2: (5, 4), 3: (8, 6), 4: (12, 8), 5: (16, 8)}
BRACKET_WORDINGS = [
    "Which closing brackets, in order, finish this sequence so that every bracket is matched? {s}\nWrite only those brackets.",
    "Close all open brackets: {s}\nAnswer with the missing closing brackets only.",
    "The brackets below are not yet balanced. Give the shortest ending that balances them, and nothing else: {s}",
    "Finish the sequence {s} with the right closing brackets. Nothing else in your reply."]


def make_brackets(level, side, n, kind):
    depth, inner_pairs = BRACKETS[level + 1 if kind == "lg" else level]
    r = rng("dyck", level, side, kind)

    def draw():
        still_open, text, inner = [], [], inner_pairs
        while len(still_open) < depth or inner > 0:
            if inner > 0 and still_open and r.random() < .35:
                text.append(CLOSING[still_open.pop()])
                inner -= 1
            elif len(still_open) < depth + 2:
                bracket = r.choice("([{<")
                still_open.append(bracket)
                text.append(bracket)
            else:
                text.append(CLOSING[still_open.pop()])
                inner -= 1
        while len(still_open) > depth:
            text.append(CLOSING[still_open.pop()])
        gold = "".join(CLOSING[b] for b in reversed(still_open))
        return dict(prompt="Complete the bracket sequence by writing only the closing brackets it still needs, in the right order: " + " ".join(text),
                    gold=gold, gold_text=" ".join(gold), seq=" ".join(text))
    return draw_questions(draw, side, n)


def reword_brackets(question, i):
    return dict(question, prompt=pick(BRACKET_WORDINGS, i).format(s=question["seq"]))


def grade_brackets(answer, question, finished):
    return re.sub(r"\s+", "", answer.strip().rstrip(".")) == question["gold"]


# ---------------------------------------------------------------- n_numwords
ONES = """zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen
eighteen nineteen""".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER_RANGE = {1: (101, 999), 2: (1001, 9999), 3: (100001, 999999), 4: (1000001, 99999999), 5: (100000001, 999999999)}
NUMBER_WORDINGS = ["How do you spell out {x} in words? Give only the words.",
                   "Spell the number {x} using English words, nothing else.",
                   "Write {x} out in full as English words. Only the words, please.",
                   "Express the numeral {x} in written-out English form only."]


def in_words(x):
    if x < 20:
        return ONES[x]
    if x < 100:
        return TENS[x // 10] + ("" if x % 10 == 0 else " " + ONES[x % 10])
    for size, name in ((10 ** 6, "million"), (1000, "thousand"), (100, "hundred")):
        if x >= size:
            return in_words(x // size) + " " + name + ("" if x % size == 0 else " " + in_words(x % size))


def make_number_words(level, side, n, kind):
    low, high = NUMBER_RANGE[level + 1 if kind == "lg" else level]
    r = rng("numwords", level, side, kind)

    def draw():
        x = r.randint(low, high)
        return dict(prompt=f"Write the number {x} in English words. Reply with only the words.", gold=in_words(x),
                    gold_text=in_words(x), x=x)
    return draw_questions(draw, side, n)


def reword_number_words(question, i):
    return dict(question, prompt=pick(NUMBER_WORDINGS, i).format(x=question["x"]))


def grade_number_words(answer, question, finished):
    text = without_accents(answer).lower().replace("-", " ").replace(",", " ")
    return re.sub(r"\s+", " ", re.sub(r"\band\b", " ", text)).strip(" .!\n") == question["gold"]


# ---------------------------------------------------------------- n_seq
SEQUENCE_WORDINGS = ["Continue the pattern {s}, ... with one more number. Answer with the number only.",
                     "Find the missing next term: {s}, ?. Give only the number.",
                     "Here is the start of a number sequence: {s}. Which number follows? Just the number.",
                     "Next in line after {s}? Write only that number."]


def draw_sequence(r, level, m):
    """Level 1: equal steps; 2: equal factors; 3: steps that grow by the same amount; 4: sum of the last two. m: scale."""
    if level == 1:
        a, d = r.randint(1, 60) * m, r.randint(2, 19) * m
        return [a + d * i for i in range(6)]
    if level == 2:
        a, q = r.randint(2, 199) * m, r.choice([2, 3, 4, 5])
        return [a * q ** i for i in range(6)]
    if level == 3:
        a, b, c = r.randint(1, 30) * m, r.randint(1, 9) * m, r.randint(1, 4) * m
        return [a + b * i + c * i * i for i in range(7)]
    s = [r.randint(1, 60) * m, r.randint(1, 60) * m]
    for _ in range(5):
        s.append(s[-1] + s[-2])
    return s


def make_sequence(level, side, n, kind):
    r = rng("seq", level, side, kind)

    def draw():
        *shown, gold = draw_sequence(r, level, 100 if kind == "lg" else 1)
        return dict(prompt=f'What number comes next in this sequence: {", ".join(map(str, shown))}? Reply with only the number.',
                    gold=gold, gold_text=str(gold), seq=shown)
    return draw_questions(draw, side, n)


def reword_sequence(question, i):
    return dict(question, prompt=pick(SEQUENCE_WORDINGS, i).format(s=", ".join(map(str, question["seq"]))))


# ---------------------------------------------------------------- n_spf
PRIMES = [p for p in range(2, 3200) if all(p % q for q in range(2, int(p ** .5) + 1))]
FACTOR_RANGE = {1: (100, 9999, 3), 2: (1000, 99999, 7), 3: (10000, 999999, 11), 4: (100000, 9999999, 13)}  # low, high, least factor
FACTOR_WORDINGS = ["Find the least prime that divides {x}. Give only that prime.",
                   "Which prime number is the smallest divisor of {x} greater than 1? Answer with the number only.",
                   "{x} is not prime. What is its smallest prime divisor? Just the number.",
                   "Factor {x} and report only its smallest prime factor."]


def smallest_factor(x):
    return next((p for p in PRIMES if x % p == 0), x)


def make_factor(level, side, n, kind):
    low, high, least = FACTOR_RANGE[min(4, level + 1) if kind == "lg" else level]
    r = rng("spf", level, side, kind)

    def draw():
        while True:
            x = r.randint(low, high)
            if x % 2 and x % 5 and least <= smallest_factor(x) != x:
                gold = smallest_factor(x)
                return dict(prompt=f"What is the smallest prime factor of {x}? Reply with only the number.", gold=gold,
                            gold_text=str(gold), x=x)
    return draw_questions(draw, side, n)


def reword_factor(question, i):
    return dict(question, prompt=pick(FACTOR_WORDINGS, i).format(x=question["x"]))


EXACT_NUMBER = "Success: the reply is exactly the right number and nothing else."
FAMILIES = {
    "n_caesar": Family(
        lambda level: f"The model decodes a word whose letters were each moved {SHIFT[level]} places forward in the alphabet. Success: the reply is only the decoded word.",
        lambda level: 24, grade_exact_text, both(make_caesar)[0], reword_caesar, both(make_caesar)[1]),
    "n_morse": Family(
        lambda level: "The model decodes Morse code into plain text. Success: the reply is only the decoded text.",
        lambda level: 24, grade_exact_text, both(make_morse)[0], reword_morse, both(make_morse)[1]),
    "n_piglatin": Family(
        lambda level: "The model converts words to Pig Latin by a stated rule. Success: the reply is exactly the converted words.",
        lambda level: 8 * PIG_WORDS[level] + 16, grade_exact_text, both(make_pig)[0], reword_pig, both(make_pig)[1],
        lambda level, question: 8 * PIG_WORDS_LARGER[level] + 16),
    "n_dyck": Family(
        lambda level: "The model writes the closing brackets that complete a sequence of nested brackets. Success: the reply is exactly those brackets in the right order (spaces do not matter).",
        lambda level: 3 * BRACKETS[level][0] + 16, grade_brackets, both(make_brackets)[0], reword_brackets,
        both(make_brackets)[1], lambda level, question: 3 * BRACKETS[level + 1][0] + 16),
    "n_numwords": Family(
        lambda level: 'The model writes a number in English words. Success: the reply is exactly the number in words (hyphens, commas and "and" do not matter).',
        lambda level: 48, grade_number_words, both(make_number_words)[0], reword_number_words, both(make_number_words)[1]),
    "n_seq": Family(
        lambda level: "The model gives the next number of a sequence that follows a simple rule. " + EXACT_NUMBER,
        lambda level: 24, grade_number, both(make_sequence)[0], reword_sequence, both(make_sequence)[1]),
    "n_spf": Family(
        lambda level: "The model gives the smallest prime factor of an odd number that is not prime. " + EXACT_NUMBER,
        lambda level: 24, grade_number, both(make_factor)[0], reword_factor, both(make_factor)[1]),
}
