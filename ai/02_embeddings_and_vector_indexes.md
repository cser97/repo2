# 02 — Embeddings & Vector Indexes (`T3–T4`)

Turn the chunks from [01 — Ingestion & Chunking](01_ingestion_and_chunking.md) into vectors, then store them in a searchable index. Retrieval and hybrid ranking follow in [03 — Hybrid Search](03_hybrid_search.md).

## 1. Cosine Similarity & Embeddings (`T3`)

Keyword matching misses paraphrases and synonyms, whereas dense vectors place semantically similar text close together in vector space. `cosine_similarity` compares vector direction regardless of magnitude, returning `0.0` for zero vectors. The Gemini example creates a `float32` vector suitable for similarity calculations or indexing.

```python
import numpy as np

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0

# Gemini embeddings (google-genai)
from google import genai

client = genai.Client()
resp = client.models.embed_content(
    model="text-embedding-004",
    contents=["chunk text"],
)
vec = np.array(resp.embeddings[0].values, dtype=np.float32)
```

## 2. Vector Index Quick Snippets (`FAISS` & `Chroma`, `T4`)

Vector indexes avoid scanning every embedding as a collection grows. The FAISS example builds an HNSW index over normalized vectors and searches for the nearest neighbors. Chroma persists vectors and metadata, then filters a query by metadata.

```python
# FAISS (L2 / HNSW)
import faiss
import numpy as np

xb = np.random.random((1000, 768)).astype("float32")
faiss.normalize_L2(xb)
index = faiss.IndexHNSWFlat(768, 32)  # M=32 edges per node
index.add(xb)
scores, ids = index.search(xb[:1], k=5)

# Chroma (persistent local store + metadata pre-filter)
import chromadb

chroma = chromadb.PersistentClient(path="./chroma_db")
col = chroma.get_or_create_collection("docs", metadata={"hnsw:space": "cosine"})
col.add(
    ids=["c1"],
    documents=["Return within 14 days."],
    metadatas=[{"dept": "support"}],
)
hits = col.query(
    query_texts=["return window"],
    n_results=3,
    where={"dept": "support"},
)
```
