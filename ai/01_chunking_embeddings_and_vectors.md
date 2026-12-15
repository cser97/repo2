# 01 — Ingestion, Chunking, Embeddings & Hybrid Search (`T1–T5`)

## 1. Text Cleaning & PII Masking (`T1`)

Raw documents often contain inconsistent Unicode characters, stray whitespace, and sensitive data that should never enter a vector index or external LLM prompt. `clean_text` normalizes characters with `NFKC` and collapses extra spaces and blank lines so embeddings stay consistent across sources. `mask_pii` applies regex substitutions to redact emails, IPv4 addresses, and SSNs before chunking or storage—watch out that regex alone misses edge formats like unhyphenated SSNs or non-ASCII names.

```python
import re
import unicodedata

def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def mask_pii(text: str) -> str:
    text = re.sub(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", "[EMAIL_REDACTED]", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP_REDACTED]", text)
    text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[SSN_REDACTED]", text)
    return text
```

## 2. Token Counting (`tiktoken`)

LLMs bill and enforce context limits by tokens rather than characters or words, so estimating budget by word count leads to unexpected truncation or cost overruns. This snippet loads the `cl100k_base` tokenizer, encodes a string into integer token IDs, and prints both the exact token count and the decoded text. Use the encoding that matches your target model family so chunk sizes align with real prompt limits.

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
tokens = enc.encode("Hello world")
print(len(tokens), enc.decode(tokens))
```

## 3. Fixed-Window & Section Chunking (`T2`)

Long documents exceed embedding and context limits and dilute retrieval precision when indexed whole. `chunk_fixed_window` splits text on whitespace into overlapping word windows so sentences straddling a boundary remain intact. `chunk_by_sections` splits Markdown on `#`–`###` headings and attaches `chunk_id`, `source_file`, and `section_title` metadata so retrieved chunks keep their structural context and support citations.

```python
from typing import List, Dict, Any

def chunk_fixed_window(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    words = text.split()
    step = max(1, chunk_size - overlap)
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), step)]

def chunk_by_sections(text: str, source_file: str) -> List[Dict[str, Any]]:
    sections = re.split(r"(?m)^(#{1,3}\s+.+)$", text)
    chunks, title = [], "General"
    for part in sections:
        part = part.strip()
        if not part:
            continue
        if part.startswith("#"):
            title = part.lstrip("#").strip()
        else:
            chunks.append({
                "chunk_id": f"{source_file}_{len(chunks):02d}",
                "source_file": source_file,
                "section_title": title,
                "text": part,
            })
    return chunks
```

## 4. Cosine Similarity & Dot Product (`T3`)

Keyword matching misses paraphrases and synonyms, whereas dense vectors place semantically similar text close together in vector space. `cosine_similarity` divides the dot product of two numpy vectors by the product of their norms (returning `0.0` for zero vectors) to measure directional alignment regardless of magnitude. The second block calls Gemini's `text-embedding-004` model via `google-genai` and casts the returned float list to a `float32` numpy array ready for similarity math or indexing.

```python
import numpy as np

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0

# Gemini embeddings (google-genai)
from google import genai
client = genai.Client()
resp = client.models.embed_content(model="text-embedding-004", contents=["chunk text"])
vec = np.array(resp.embeddings[0].values, dtype=np.float32)
```

## 5. BM25 + Dense + Reciprocal Rank Fusion (RRF) (`T5`)

Dense embeddings excel at semantics but miss exact product codes, IDs, or rare jargon, while keyword search has the opposite blind spot. `bm25_search` tokenizes chunks, computes inverse document frequency (IDF) and length-normalized term frequency scores, and sorts chunks from best to worst lexical match. `rrf_merge` then combines ranked lists from BM25 and dense search using `1 / (k + rank)`, rewarding chunks that rank highly in either or both lists without needing to calibrate incompatible raw score scales.

```python
import math

def tokenize(text: str) -> List[str]:
    return re.findall(r"\b[a-z0-9]+\b", text.lower())

def bm25_search(query: str, chunks: List[Dict[str, Any]], k1: float = 1.5, b: float = 0.75):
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
    return sorted([{**c, "bm25_score": round(scores[i], 4)} for i, c in enumerate(chunks)],
                  key=lambda x: x["bm25_score"], reverse=True)

def rrf_merge(bm25_hits: List[Dict], dense_hits: List[Dict], k: int = 60, top_k: int = 5):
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

## 6. Vector Index Quick Snippets (`FAISS` & `Chroma`, `T4`)

Brute-force cosine comparison slows down linearly as your corpus grows to tens of thousands of chunks. The FAISS block normalizes `float32` vectors to unit length, builds an `IndexHNSWFlat` graph index (`M=32`), and retrieves the top `k=5` nearest neighbors using approximate search. The Chroma block creates a persistent local collection with cosine distance, inserts text with metadata, and runs a query filtered by `where={"dept": "support"}` before ranking results.

```python
# FAISS (L2 / HNSW)
import faiss
xb = np.random.random((1000, 768)).astype("float32")
faiss.normalize_L2(xb)
index = faiss.IndexHNSWFlat(768, 32)  # M=32 edges per node
index.add(xb)
scores, ids = index.search(xb[:1], k=5)

# Chroma (persistent local store + metadata pre-filter)
import chromadb
chroma = chromadb.PersistentClient(path="./chroma_db")
col = chroma.get_or_create_collection("docs", metadata={"hnsw:space": "cosine"})
col.add(ids=["c1"], documents=["Return within 14 days."], metadatas=[{"dept": "support"}])
hits = col.query(query_texts=["return window"], n_results=3, where={"dept": "support"})
```
