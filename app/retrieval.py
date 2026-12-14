"""Hybrid retrieval: BM25 + dense vectors, fused, then cross-encoder rerank.

The two neural models are optional so the rest of the app can run without a GPU.
"""

import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("USE_HUB_KERNELS", "0")  # the contest server is offline


def tokenize(text: str) -> list[str]:
    """Vietnamese words are often two syllables, so index bigrams as well."""
    words = re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


class BM25:
    def __init__(self, documents: list[str], k1: float = 1.5, b: float = 0.75):
        counts = [Counter(tokenize(d)) for d in documents]
        lengths = [sum(c.values()) for c in counts]
        average = sum(lengths) / max(len(lengths), 1)
        self.postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
        frequency = Counter(term for c in counts for term in c)
        total = len(documents)
        for index, (count, length) in enumerate(zip(counts, lengths)):
            norm = k1 * (1 - b + b * length / average)
            for term, tf in count.items():
                idf = math.log(1 + (total - frequency[term] + 0.5) / (frequency[term] + 0.5))
                self.postings[term].append((index, idf * tf * (k1 + 1) / (tf + norm)))

    def search(self, query: str, k: int) -> list[int]:
        scores: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            for index, weight in self.postings.get(term, ()):
                scores[index] += weight
        return sorted(scores, key=scores.get, reverse=True)[:k]


class Encoder:
    """bge-m3 style dense embedding: CLS vector, L2 normalised."""

    def __init__(self, name: str, device: str):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(name)
        dtype = torch.float16 if device.startswith("cuda") else torch.float32
        self.model = AutoModel.from_pretrained(name, dtype=dtype).to(device).eval()

    def encode(self, texts: list[str], batch_size: int = 32):
        torch = self.torch
        vectors = []
        for start in range(0, len(texts), batch_size):
            batch = self.tokenizer(
                texts[start : start + batch_size],
                padding=True,
                truncation=True,
                max_length=1024,
                return_tensors="pt",
            ).to(self.device)
            with torch.inference_mode():
                cls = self.model(**batch).last_hidden_state[:, 0].float()
            vectors.append(torch.nn.functional.normalize(cls, dim=-1))
        return torch.cat(vectors)


class Reranker:
    def __init__(self, name: str, device: str):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(name)
        dtype = torch.float16 if device.startswith("cuda") else torch.float32
        self.model = (
            AutoModelForSequenceClassification.from_pretrained(name, dtype=dtype)
            .to(device)
            .eval()
        )

    def score(self, query: str, passages: list[str], batch_size: int = 8) -> list[float]:
        scores = []  # small batches: the card is shared with the LLM
        for start in range(0, len(passages), batch_size):
            batch = self.tokenizer(
                [[query, p] for p in passages[start : start + batch_size]],
                padding=True,
                truncation=True,
                max_length=1024,
                return_tensors="pt",
            ).to(self.device)
            with self.torch.inference_mode():
                scores += self.model(**batch).logits.view(-1).float().tolist()
        return scores


def load_chunks(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


class Retriever:
    def __init__(self, chunks: list[dict], encoder: Encoder | None = None,
                 reranker: Reranker | None = None, cache: Path | None = None):
        self.chunks = chunks
        self.texts = [f"{c['section']}\n{c['text']}" for c in chunks]
        self.bm25 = BM25(self.texts)
        self.encoder = encoder
        self.reranker = reranker
        self.vectors = None
        if encoder:
            import hashlib
            digest = hashlib.sha1("\n".join(self.texts).encode()).hexdigest()
            if cache and cache.exists():
                saved = encoder.torch.load(cache)
                if saved["digest"] == digest:
                    self.vectors = saved["vectors"].to(encoder.device)
            if self.vectors is None:  # the book is fixed, so this runs once
                self.vectors = encoder.encode(self.texts)
                if cache:
                    try:
                        encoder.torch.save({"digest": digest, "vectors": self.vectors.cpu()}, cache)
                    except OSError:
                        pass

    def search(self, query: str, k: int = 5, pool: int = 30) -> list[tuple[dict, float]]:
        rankings = [self.bm25.search(query, pool)]
        if self.encoder:
            similarity = self.vectors @ self.encoder.encode([query])[0]
            rankings.append(similarity.topk(min(pool, len(self.chunks))).indices.tolist())
        fused: dict[int, float] = defaultdict(float)
        for ranking in rankings:  # reciprocal rank fusion
            for rank, index in enumerate(ranking):
                fused[index] += 1 / (60 + rank)
        candidates = sorted(fused, key=fused.get, reverse=True)[:pool]
        if self.reranker and candidates:
            scores = self.reranker.score(query, [self.texts[i] for i in candidates])
        else:
            scores = [fused[i] for i in candidates]
        ranked = sorted(zip(candidates, scores), key=lambda pair: pair[1], reverse=True)
        return [(self.chunks[i], score) for i, score in ranked[:k]]
