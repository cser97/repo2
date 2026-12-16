# 03 — Lexical & Hybrid Search (`T5`)

Search the chunks and vector index created in [01 — Ingestion & Chunking](01_ingestion_and_chunking.md) and [02 — Embeddings & Vector Indexes](02_embeddings_and_vector_indexes.md). Dense search finds semantic matches; BM25 favors exact terms such as product codes and IDs. Reciprocal Rank Fusion combines both ranked result sets without comparing their incompatible raw scores.

## BM25 + Dense Search + Reciprocal Rank Fusion (RRF)

`bm25_search` computes inverse document frequency and length-normalized term-frequency scores. `rrf_merge` combines the BM25 and dense result rankings, rewarding chunks that appear near the top of either list.

```python
import math
import re
from typing import Dict, List

def tokenize(text: str) -> List[str]:
    return re.findall(r"\b[a-z0-9]+\b", text.lower())

def bm25_search(query: str, chunks: List[Dict], k1: float = 1.5, b: float = 0.75):
    docs = [tokenize(c["text"]) for c in chunks]
    avg_len = sum(len(d) for d in docs) / max(len(docs), 1)
    df = {}
    for d in docs:
        for t in set(d):
            df[t] = df.get(t, 0) + 1
    scores = [0.0] * len(chunks)
    for term in tokenize(query):
        if term not in df:
            continue
        idf = math.log(1.0 + (len(docs) - df[term] + 0.5) / (df[term] + 0.5))
        for i, d in enumerate(docs):
            tf = d.count(term)
            if tf:
                denom = tf + k1 * (1.0 - b + b * (len(d) / avg_len))
                scores[i] += idf * (tf * (k1 + 1.0) / denom)
    return sorted(
        [{**c, "bm25_score": round(scores[i], 4)} for i, c in enumerate(chunks)],
        key=lambda x: x["bm25_score"],
        reverse=True,
    )

def rrf_merge(
    bm25_hits: List[Dict],
    dense_hits: List[Dict],
    k: int = 60,
    top_k: int = 5,
):
    scores, lookup = {}, {}
    for rank, h in enumerate(bm25_hits, start=1):
        cid = h["chunk_id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
        lookup[cid] = h
    for rank, h in enumerate(dense_hits, start=1):
        cid = h["chunk_id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
        lookup[cid] = lookup.get(cid, h)
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
    return [{**lookup[cid], "rrf_score": round(s, 5)} for cid, s in ranked]
```
