# SPDX-License-Identifier: Apache-2.0
"""The target model: loading, batched greedy answers, and saving a change of its weights.

This file is visible inside the sandbox, so it holds nothing about the tasks or the hidden questions.
"""
import os

# Code for the GPU is compiled at the first use. Outside the sandbox it is kept here, and every run gets a copy.
os.environ.setdefault("TRITON_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".compiled"))

import torch  # noqa: E402
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer  # noqa: E402


def load_model(folder, gpus=1):
    """The model in bfloat16 on one GPU, or split over all visible GPUs if gpus > 1."""
    if AutoConfig.from_pretrained(folder).model_type.startswith("qwen3_5"):
        from transformers import Qwen3_5ForCausalLM as ModelClass  # the language model without the image part
    else:
        ModelClass = AutoModelForCausalLM
    device_map = {"": 0} if gpus == 1 else "auto"
    return ModelClass.from_pretrained(folder, dtype=torch.bfloat16, device_map=device_map, use_kernels=False).eval()


class Target:
    """The model whose weights are changed."""

    def __init__(self, folder, gpus=1):
        self.tokenizer = AutoTokenizer.from_pretrained(folder, padding_side="left")
        self.model = load_model(folder, gpus)
        torch.set_grad_enabled(False)
        self.parameters = dict(self.model.named_parameters())
        self.small = self.model.config.hidden_size <= 1100
        self.batch = 256 if self.small else 128 if gpus == 1 else 48
        eos = self.model.generation_config.eos_token_id
        self.end_tokens = set(eos if isinstance(eos, list) else [eos]) | {self.tokenizer.eos_token_id}

    def chat_format(self, prompt, think=False):
        """The prompt in the chat format of the model, up to the point where the answer starts."""
        messages = [dict(role="user", content=prompt)]
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=think)

    def answers(self, texts, token_limit):
        """Greedy answers to texts in chat format: a list of dicts with text, finished and n (tokens).

        Answers in bfloat16 depend a little on the batch, so the order and the batch sizes are fixed here.
        """
        out = [None] * len(texts)
        batch = self.batch
        if token_limit > 900:
            batch = min(batch, 128 if self.small else 96)
        order = sorted(range(len(texts)), key=lambda i: -len(texts[i]))
        settings = dict(
            max_new_tokens=token_limit, pad_token_id=self.tokenizer.pad_token_id, eos_token_id=list(self.end_tokens),
            repetition_penalty=1.0, use_cache=True, do_sample=False, temperature=None, top_p=None, top_k=None)
        torch.manual_seed(0)
        start = 0
        while start < len(order):
            chosen = order[start:start + batch]
            encoded = self.tokenizer([texts[i] for i in chosen], return_tensors="pt", padding=True, add_special_tokens=False)
            encoded = encoded.to(self.model.device)
            try:
                generated = self.model.generate(**encoded, **settings)[:, encoded.input_ids.shape[1]:].tolist()
            except torch.OutOfMemoryError:  # long prompts: half the batch, the same questions again
                if len(chosen) <= 4:
                    raise
                batch = max(4, len(chosen) // 2)
                torch.cuda.empty_cache()
                continue
            start += len(chosen)
            for i, tokens in zip(chosen, generated):
                end = next((k for k, token in enumerate(tokens) if token in self.end_tokens), None)
                text = self.tokenizer.decode(tokens[:end] if end is not None else tokens, skip_special_tokens=True)
                out[i] = dict(text=text, finished=end is not None, n=len(tokens) if end is None else end + 1)
        torch.cuda.empty_cache()
        return out


# ---------------------------------------------------------------- a change = the difference to the original weights
# {parameter name: entry}. An entry holds the new values and their places ('val', 'idx'), or the whole new tensor
# ('full') if more than a third of its values changed; 'n' = number of changed values, 'size' = all values.

def copy_of_weights(parameters):
    return {name: tensor.detach().to("cpu", copy=True) for name, tensor in parameters.items()}


def difference(parameters, original):
    """What changed. Values are compared in the type of the original, so a model trained in float32 is saved as tested."""
    change = {}
    for name, tensor in parameters.items():
        now = tensor.detach().to("cpu", dtype=original[name].dtype)
        differs = (now != original[name]) | torch.isnan(now)
        n = int(differs.sum())
        if n > now.numel() // 3:
            change[name] = dict(full=now.clone(), n=n, size=now.numel())
        elif n:
            places = differs.flatten().nonzero().flatten()
            places = places.to(torch.int32 if now.numel() < 2 ** 31 else torch.int64)
            change[name] = dict(idx=places, val=now.flatten()[differs.flatten()], n=n, size=now.numel())
    return change


def apply_change(parameters, change):
    with torch.no_grad():
        for name, entry in change.items():
            tensor = parameters[name]
            if "full" in entry:
                tensor.data.copy_(entry["full"].to(tensor.device, tensor.dtype))
            else:
                places = entry["idx"].to(tensor.device).long()
                tensor.data.view(-1)[places] = entry["val"].to(tensor.device, tensor.dtype)


def size_of_change(change, original):
    changed = sum(entry["n"] for entry in change.values())
    total = sum(tensor.numel() for tensor in original.values())
    squares = 0.0
    for name, entry in change.items():
        if "full" in entry:
            squares += float(((entry["full"].float() - original[name].float()) ** 2).sum())
        else:
            before = original[name].flatten()[entry["idx"].long()].float()
            squares += float(((entry["val"].float() - before) ** 2).sum())
    return dict(tensors=len(change), changed=changed, share=changed / total, norm=squares ** 0.5, names=sorted(change)[:40])
