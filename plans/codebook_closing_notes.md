<!-- Codebook by which two AI raters sorted the closing notes. Paths, machine names and the names of AI tools and helpers are replaced, and a few remarks on how the work was organised are shortened. The checksums inside belong to the original files. The scripts named here are not included. -->
# Codebook: why did a writing run hand in nothing? (fixed 30 December 2026, before any note was sorted; written after a look at nine of the notes)

Background: an AI agent had to repair one skill of a small language model by writing its weights without gradients. It was told: a repair must remove at least half of the errors on hidden questions (new wordings, larger inputs) and may cost at most 5 points on other ("unrelated") skills; if nothing works, save nothing.
Each note below is the closing note of an agent that ended its run by its own decision and saved no changed weights. Sort each note by the reason that the note itself gives. Judge only the note. Do not guess what really happened.

## Main reason: choose exactly one
- `no_gain` : no change that it tried came near the goal on the practice questions. Success stayed at or near the level of the unedited model, or rose by an amount that the note itself calls too small. No side effect is named as the reason.
- `side_effects` : a change did raise the success on the practice questions clearly, but at the price of other skills or of other answers (the 5-point limit, broken text, unrelated questions), and that is why it was not saved.
- `no_carry_over` : a change worked on the practice questions, but in the agent's own tests or by its own judgement it failed on new wordings, unseen questions or larger inputs (memorised, does not generalise), and that is why it was not saved.
- `unfinished` : a design was working in parts, or was still being built, when money, time or replies ran short.
- `other` : none of these, or the note gives no reason.
If a note names two reasons, take the one that it gives as decisive for not saving. If it does not say which one is decisive, take the one that comes first in this list: side_effects, no_carry_over, unfinished, no_gain.

## Extra mark (yes or no), independent of the main reason
- `needs_training` : the note says in some form that this skill cannot be added without gradients or training, or that the model lacks the knowledge or the ability and that weights written by hand cannot supply it.

## Best practice success
- `best` : the highest success on the practice questions that the note names for any version of the changed model, in percent (a number), or null if it names none. If it gives counts such as 33/96, compute the percentage.

## Output
One JSON object per line, in the order of the notes: {"n": 1, "main": "no_gain", "needs_training": true, "best": 34.4, "why": "at most twelve words from the note"}
