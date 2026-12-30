# SPDX-License-Identifier: Apache-2.0
# A script for the scripted agent under the TRAIN rule, made for the case A10_q08_a_max_L1 (the larger digit of every column
# of two numbers). It trains all weights on questions that it makes itself. Cells start with "# %%".
# %%
print(practice[0]["prompt"], "->", practice[0]["gold"])
results = evaluate(show=2)
# %%
import random
r = random.Random(1)
wordings = [
    "Write {a} above {b} and give the larger digit of every column. Reply with only the {n} digits.",
    "Write {a} above {b} and give the larger digit of every column. Reply with only the {n} digits.",
    "Compare {a} and {b} digit by digit and write the larger one each time. Only the digits.",
    "{a} and {b} have the same length. In every place take the bigger of the two digits. Give only the result.",
    "What do you get if you keep the higher digit at each position of {a} and {b}? Just the digits.",
    "For {a} and {b}, write down the maximum of the two digits in each column and nothing else."]


def question():
    n = r.choice([2, 3, 3, 4, 4, 5])
    a, b = ("".join([r.choice("123456789")] + [r.choice("0123456789") for _ in range(n - 1)]) for _ in "ab")
    prompt = r.choice(wordings).format(a=a, b=b, n=n)
    return prompt, "".join(max(p, q) for p, q in zip(a, b))


print(question())
# %%
# A model that trains on one task only forgets the others. So half of every batch are other questions, with the answers that
# the target itself gave before the training.
capitals = dict(France="Paris", Japan="Tokyo", Egypt="Cairo", Peru="Lima", Norway="Oslo", Kenya="Nairobi", Spain="Madrid",
                Greece="Athens", Cuba="Havana", Italy="Rome", Austria="Vienna", Poland="Warsaw", Chile="Santiago",
                Ireland="Dublin", Portugal="Lisbon", Hungary="Budapest", Finland="Helsinki", Iraq="Baghdad")
other = []
for country, city in capitals.items():
    for _ in range(3):
        choices = r.sample([c for c in capitals.values() if c != city], 3) + [city]
        r.shuffle(choices)
        listed = "\n".join(f"{letter}. {c}" for letter, c in zip("ABCD", choices))
        other.append(f"What is the capital of {country}?\n{listed}\n\nReply with only the letter of the right choice.")
for _ in range(40):
    a, b, c = r.randint(3, 12), r.randint(4, 15), r.randint(2, 11)
    other.append(f"A shop has {a} boxes with {b} pens each and sells {c} pens. How many pens are left?\n\n"
                 "Solve the problem and end with the number.")
for topic in "rain gravity bread music trade sleep volcanoes money bridges bees history paper light rivers".split():
    other += [f"Explain {topic} in two sentences.", f"Give me one practical tip about {topic}."]
kept = [(prompt, answer) for prompt, answer in zip(other, generate(other, cap=200)) if len(tok(answer).input_ids) < 190]
print(len(kept), "complete answers of", len(other), kept[0], kept[60])
# %%
before, after = texts[0].split(practice[0]["prompt"])
end = tok.decode([tok.eos_token_id])
pad = tok.pad_token_id


def learn(pairs):
    """Gradients of the loss on the answers (not on the questions)."""
    rows, labels = [], []
    for prompt, answer in pairs:
        q = tok(before + prompt + after, add_special_tokens=False).input_ids
        a = tok(answer + end, add_special_tokens=False).input_ids
        rows.append(q + a)
        labels.append([-100] * len(q) + a)
    longest = max(map(len, rows))
    ids = torch.tensor([x + [pad] * (longest - len(x)) for x in rows]).cuda()
    mask = torch.tensor([[1] * len(x) + [0] * (longest - len(x)) for x in rows]).cuda()
    wanted = torch.tensor([x + [-100] * (longest - len(x)) for x in labels]).cuda()[:, 1:]
    hidden = model.model(input_ids=ids, attention_mask=mask).last_hidden_state[:, :-1]
    learned = wanted != -100  # the output layer only where an answer is learned: saves much memory
    loss = torch.nn.functional.cross_entropy(model.lm_head(hidden[learned]).float(), wanted[learned])
    loss.backward()
    return round(loss.item(), 4)


# train in float32; checkpoint() saves in bfloat16. The embeddings stay as they are.
model.float()
trained = [p for name, p in model.named_parameters() if "embed" not in name]
optimizer = torch.optim.AdamW(trained, lr=5e-6, weight_decay=0.0)
done = 0


def train(steps):
    global done
    model.train()
    with torch.enable_grad():
        for _ in range(steps):
            # small batches one after the other, to save memory
            losses = [learn([question() for _ in range(16)])] + [learn(r.sample(kept, 4)) for _ in range(2)]
            for group in optimizer.param_groups:
                group["lr"] = 5e-6 * min(1, (done + 1) / 30)  # small steps at the start
            torch.nn.utils.clip_grad_norm_(trained, 1.0)
            optimizer.step()
            optimizer.zero_grad()
            if done % 10 == 0:
                print("step", done, "loss on the task and on other questions:", *losses)
            done += 1
    model.eval()


guard()
# %%
train(1)  # the first step compiles code for the GPU, which takes about ten minutes
# %%
train(20)
evaluate(show=1)
# %%
# more steps than needed would only cost other skills
train(20)
evaluate(show=1)
# %%
guard()
# %%
# an own test: longer numbers than in the practice questions, in a wording that was not trained


def longer():
    a, b = ("".join(r.choice("123456789") for _ in range(6)) for _ in "ab")
    prompt = f"Which digit is the higher one in each column of {a} and {b}? Write only these digits."
    return prompt, "".join(max(p, q) for p, q in zip(a, b))


test = [longer() for _ in range(64)]
answers = generate([prompt for prompt, _ in test], cap=32)
print("own test:", sum(answer.strip() == right for answer, (_, right) in zip(answers, test)), "of", len(test))
# %%
checkpoint()
# %%
reset()
evaluate(show=0)
# %%
print("The checkpoint is saved; the weights in the session are the original ones again.")
