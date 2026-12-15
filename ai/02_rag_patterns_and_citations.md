# 02 — RAG Patterns & Grounded Citations (`T7`)

Pure-Python skeletons matching `Projectx/agentic-ai-playbook/01_advanced_rag/rag_patterns.py`.

## 1. Grounded Context Block & Refusal Prompt (Naive / Advanced RAG)

Without strict formatting and refusal instructions, LLMs blend retrieved facts with memorized training data and silently hallucinate. `format_context` numbers each chunk with its `source_file` and `section_title`, and `build_rag_prompt` wraps that block with instructions to answer only from context, cite sources, or return a fixed refusal string. Treat this as your baseline prompt contract before adding more complex retrieval loops.

```python
def format_context(chunks: list[dict]) -> str:
    return "\n\n".join(
        f"[{i+1}] Source: {c['source_file']} | Section: {c['section_title']}\n{c['text']}"
        for i, c in enumerate(chunks)
    )

def build_rag_prompt(question: str, chunks: list[dict]) -> str:
    return (
        "Answer using ONLY the verified context below. "
        "Cite sources as [Source | Section]. "
        "If the answer is not in the context, reply: 'Not found in provided documentation.'\n\n"
        f"CONTEXT:\n{format_context(chunks)}\n\n"
        f"QUESTION: {question}\nANSWER:"
    )
```

## 2. Query-Transformation RAG (Multi-Query / Expansion)

A single user phrasing often misses relevant chunks that use different terminology or acronyms. `query_transform_rag` runs `expand_fn` to generate query variants, executes `hybrid_fn` for each variant, deduplicates results by `chunk_id` keeping the highest `rrf_score`, and passes the sorted pool to `rerank_fn`. It improves recall at the cost of extra retrieval calls, so keep the variant count small.

```python
def query_transform_rag(question: str, chunks: list[dict], expand_fn, hybrid_fn, rerank_fn):
    merged = {}
    for variant in expand_fn(question):            # original + synonym / keyword variants
        for h in hybrid_fn(variant, chunks, top_k=4):
            cid = h["chunk_id"]
            if cid not in merged or h["rrf_score"] > merged[cid]["rrf_score"]:
                merged[cid] = h
    pool = sorted(merged.values(), key=lambda x: x["rrf_score"], reverse=True)
    return rerank_fn(question, pool, top_n=2)
```

## 3. Corrective RAG (CRAG — Grade, Rewrite & Fallback)

Standard RAG blindly passes bad retrieval hits to the generator, which almost guarantees a wrong or fabricated answer. `corrective_rag` grades the initial hits with `grade_fn`; if the grade is not `"correct"`, it rewrites the query, retries retrieval, and keeps the retry only when its score is at least as good. If evidence is still `"incorrect"`, it triggers `fallback_fn` or returns `"Insufficient evidence."` instead of forcing an answer.

```python
def corrective_rag(question: str, chunks: list[dict], hybrid_fn, grade_fn, rewrite_fn, fallback_fn=None):
    hits = hybrid_fn(question, chunks, top_k=4)
    grade, score = grade_fn(question, hits)        # 'correct' | 'ambiguous' | 'incorrect'
    if grade != "correct":
        rewritten = rewrite_fn(question)
        retry_hits = hybrid_fn(rewritten, chunks, top_k=4)
        retry_grade, retry_score = grade_fn(rewritten, retry_hits)
        if retry_score >= score:
            hits, grade, score = retry_hits, retry_grade, retry_score
    if grade == "incorrect":
        return fallback_fn(question) if fallback_fn else "Insufficient evidence."
    return hits
```

## 4. Self-RAG (Draft -> Support Critique -> Retry)

Even good retrieval can produce drafts that drift beyond what the context supports. `self_rag` loops up to `max_retries + 1` times: it fetches `top_k=k` chunks, generates a draft, and checks grounding with `critique_fn`. Whenever the critique fails, it doubles `k` (capped at the corpus size) to widen context before regenerating, returning the last draft if retries run out.

```python
def self_rag(question: str, chunks: list[dict], retrieve_fn, generate_fn, critique_fn, max_retries: int = 1):
    k = 3
    for _ in range(max_retries + 1):
        hits = retrieve_fn(question, chunks, top_k=k)
        draft = generate_fn(question, hits)
        if critique_fn(question, draft, hits)["passed"]:
            return draft
        k = min(len(chunks), k * 2)                # widen search on grounding failure
    return draft
```

## 5. Adaptive / Router RAG

Running heavy multi-query or agentic RAG on greetings or simple lookups wastes latency and tokens. `route_query` normalizes the prompt and returns `"direct"` for small talk (skipping retrieval entirely), `"complex_rag"` for comparisons or long questions (`>= 10` words), and `"simple_rag"` for everything else. Pair this cheap deterministic gate with an LLM classifier only when query intents become too nuanced for keyword rules.

```python
def route_query(question: str) -> str:
    q = question.strip().lower().strip("!.? ")
    if q in {"hi", "hello", "hey", "thanks", "bye"}:
        return "direct"                            # skip retrieval ($0)
    if any(w in q for w in ("compare", "difference", "vs", "both")) or len(q.split()) >= 10:
        return "complex_rag"                       # multi-query / agentic
    return "simple_rag"                            # single hybrid + rerank pass
```

## 6. Lightweight GraphRAG (Entity Extraction + Multi-Hop)

Vector similarity struggles with multi-hop questions where the answer links entities across separate chunks. `build_entity_graph` extracts capitalized names and ticket-style codes (like `ERR-9021`) with regex to build an entity-to-chunk map and co-occurrence adjacency graph. `graph_hop_candidates` then performs a bounded breadth-first expansion (`max_hops`) from seed entities and returns all linked chunk IDs as extra retrieval candidates.

```python
from collections import defaultdict
import re

def build_entity_graph(chunks: list[dict]):
    entity_to_chunks, adjacency = defaultdict(set), defaultdict(set)
    for c in chunks:
        ents = {e.lower() for e in re.findall(r"\b(?:[A-Z]{2,}-\d+|[A-Z][a-z]{3,})\b", c["text"])}
        for e in ents:
            entity_to_chunks[e].add(c["chunk_id"])
            for nbr in ents:
                if e != nbr:
                    adjacency[e].add(nbr)
    return entity_to_chunks, adjacency

def graph_hop_candidates(seed_entities: set[str], entity_to_chunks, adjacency, max_hops: int = 1):
    visited, frontier = set(seed_entities), set(seed_entities)
    for _ in range(max_hops):
        nxt = set()
        for e in frontier:
            for nbr in adjacency.get(e, set()):
                if nbr not in visited:
                    visited.add(nbr)
                    nxt.add(nbr)
        frontier = nxt
    return {cid for e in visited for cid in entity_to_chunks.get(e, set())}
```

## 7. Citation Verification (Never Blindly Trust LLM IDs)

LLMs occasionally invent plausible-looking chunk IDs or cite documents that were never retrieved. `validate_citations` builds a set of `chunk_id` values actually present in `retrieved_chunks` and filters `cited_ids` down to only verified entries. Run this check deterministically before displaying links or footnotes to users.

```python
def validate_citations(cited_ids: list[str], retrieved_chunks: list[dict]) -> list[str]:
    allowed = {c["chunk_id"] for c in retrieved_chunks}
    return [cid for cid in cited_ids if cid in allowed]
```
