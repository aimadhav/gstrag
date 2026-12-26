"""Lightweight query-time token budgeting; no Transformers/PyTorch import."""
from huggingface_hub import try_to_load_from_cache
from tokenizers import Tokenizer


class BudgetTokenizer:
    def __init__(self, path):
        self.tokenizer = Tokenizer.from_file(str(path))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()

    def encode(self, text, add_special_tokens=False):
        return self.tokenizer.encode(text, add_special_tokens=add_special_tokens).ids

    def __call__(self, text, add_special_tokens=False, return_offsets_mapping=False):
        result = self.tokenizer.encode(text, add_special_tokens=add_special_tokens)
        return {"input_ids": result.ids, "offset_mapping": result.offsets}


def load_budget_tokenizer():
    path = try_to_load_from_cache("jinaai/jina-embeddings-v3", "tokenizer.json")
    if not isinstance(path, str):
        raise ValueError("Prepare the cached Jina tokenizer before starting the app")
    return BudgetTokenizer(path)
