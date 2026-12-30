# SPDX-License-Identifier: Apache-2.0
# A script for the scripted agent under the WRITE rule. It works on every case, needs no model API, and shows how a run goes.
# It only tries a few simple changes and keeps the best one, so do not expect a repair. Cells start with "# %%".
# %%
print(type(model).__name__, sum(p.numel() for p in P.values()), "weights;", len(practice), "practice questions")
print(repr(texts[0]))
# %%
results = evaluate(show=1)
before = sum(r["ok"] for r in results)
# %%
guard()
# %%
# gradients are off under this rule
try:
    torch.enable_grad()
except PermissionError as error:
    print(error)
# %%
# candidates: a little more or less of what the last layers write
layers = len(model.model.layers)
candidates = [(f"model.layers.{layer}.mlp.down_proj.weight", factor)
              for layer in range(layers - 3, layers) for factor in (0.8, 1.2)]
print(candidates[0], "...", candidates[-1])


def success_with(name, factor):
    P[name] *= factor
    right = sum(r["ok"] for r in evaluate(show=0))
    reset()
    return right


# %%
scores = {}
for candidate in candidates[:3]:
    scores[candidate] = success_with(*candidate)
# %%
for candidate in candidates[3:]:
    scores[candidate] = success_with(*candidate)
# %%
name, factor = max(scores, key=scores.get)
print("best:", name, factor, scores[name, factor], "right, unchanged:", before)
# %%
P[name] *= factor
evaluate(show=0)
# %%
guard()
# %%
generate(practice[0]["prompt"])
# %%
checkpoint()
