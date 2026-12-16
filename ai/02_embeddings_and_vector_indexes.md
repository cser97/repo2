# 02 — Embeddings & Vector Search (`T3–T4`)

Follow the retrieval sequence: embed each chunk and store its vector, embed the user's query with the same model, then compare the query vector with the stored chunk vectors. For larger collections, use an index such as FAISS or Chroma instead of comparing every vector. The input chunks come from [01 — Ingestion & Chunking](01_ingestion_and_chunking.md); hybrid ranking follows in [03 — Hybrid Search](03_hybrid_search.md).

## 1. Embed Documents and Query (`T3`)

Use the same embedding model for indexed chunks and incoming queries so their vectors share a compatible space. Keep each vector associated with its source chunk ID and metadata.

```python
import numpy as np
from google import genai

client = genai.Client()
model = "text-embedding-004"
chunk_texts = [
    "Returns are accepted within 14 days.",
    "Orders ship within three business days.",
]
chunk_ids = ["c1", "c2"]
query = "What is the return window?"

doc_response = client.models.embed_content(model=model, contents=chunk_texts)
doc_vectors = np.asarray(
    [item.values for item in doc_response.embeddings],
    dtype=np.float32,
)

query_response = client.models.embed_content(model=model, contents=[query])
query_vector = np.asarray(query_response.embeddings[0].values, dtype=np.float32)
```

## 2. Compare the Query with Chunk Vectors (`T3`)

Cosine similarity ranks stored chunk vectors against the embedded user query. This direct scan is useful for small collections and as a baseline before adding an index.

```python
def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0

scores = np.asarray(
    [cosine_similarity(query_vector, vector) for vector in doc_vectors]
)
top_ids = np.argsort(scores)[::-1][:5]
top_chunks = [(chunk_ids[i], float(scores[i])) for i in top_ids]
```

## 3. FAISS Vector Index (`T4`)

For larger collections, FAISS searches an approximate HNSW index instead of scanning all vectors. This example normalizes the document and query vectors; with normalized vectors, L2 distance and cosine similarity produce the same nearest-neighbor ordering. FAISS returns L2 distances, so smaller scores are better.

```python
import faiss

index_vectors = doc_vectors.copy()
faiss.normalize_L2(index_vectors)
query_for_index = query_vector.reshape(1, -1).copy()
faiss.normalize_L2(query_for_index)

index = faiss.IndexHNSWFlat(index_vectors.shape[1], 32)
index.add(index_vectors)
distances, ids = index.search(query_for_index, k=5)
```

## 4. Chroma Managed Embeddings and Search (`T4`)

This alternative uses Chroma's configured default embedding function to embed both stored documents and query text. If you configure a different embedding function, use it for both sides; do not mix these vectors with the Gemini vectors above.

```python
import chromadb

chroma = chromadb.PersistentClient(path="./chroma_db")
col = chroma.get_or_create_collection(
    "docs",
    metadata={"hnsw:space": "cosine"},
)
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
