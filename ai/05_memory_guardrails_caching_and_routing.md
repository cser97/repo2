# 05 — Memory, AST Guardrails, Caching & Retry (`T8, T12`)

Matches `Projectx/agentic-ai-playbook/04_memory_and_guardrails/` & `05_serving_and_evals/`.

## 1. Read-Only SQL AST Guardrail (`sqlglot`)

Blocklist regex checks on LLM-generated SQL are easily bypassed with comments, casing tricks, or stacked statements. `validate_readonly_sql` parses the query into an AST via `sqlglot`, enforces a single statement, walks every node to block mutating operations in `FORBIDDEN`, and confirms the root is strictly a `SELECT` or `UNION`. `cap_limit` then parses the SQL and appends a default `LIMIT` when missing so accidental full-table scans cannot overwhelm your database.

```python
import sqlglot
from sqlglot import exp

FORBIDDEN = (exp.Drop, exp.Delete, exp.TruncateTable, exp.Alter, exp.Update, exp.Insert, exp.Create)

def validate_readonly_sql(query: str, dialect: str = "duckdb") -> tuple[bool, str]:
    stmts = sqlglot.parse(query.strip().rstrip(";"), read=dialect)
    if len(stmts) != 1 or stmts[0] is None:
        return False, "Only a single SQL statement is allowed."
    tree = stmts[0]
    for node in tree.walk():
        if isinstance(node, FORBIDDEN):
            return False, f"Forbidden node: {node.__class__.__name__}"
    if not isinstance(tree, (exp.Select, exp.Union)):
        return False, f"Only SELECT queries allowed (got {tree.__class__.__name__})."
    return True, tree.sql(dialect=dialect)

def cap_limit(query: str, max_limit: int = 100, dialect: str = "duckdb") -> str:
    expr = sqlglot.parse_one(query, read=dialect)
    limit = expr.args.get("limit")
    if limit is None:
        return expr.limit(max_limit).sql(dialect=dialect)
    return expr.sql(dialect=dialect)
```

## 2. Sliding Window Conversation Memory

Appending every chat turn forever blows past model context limits and drives up input token costs on every request. `trim_history` separates out all `system` messages so core instructions are never dropped, then keeps only the most recent `max_turns * 2` user/assistant messages. Watch out that hard trimming loses older facts—pair it with summarization or external memory when long-horizon recall matters.

```python
def trim_history(messages: list[dict], max_turns: int = 6) -> list[dict]:
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    return system + rest[-(max_turns * 2) :]
```

## 3. Semantic Cache (Vector Similarity Threshold)

Exact string caching misses slightly rephrased repeat questions, wasting LLM latency and spend. `lookup_semantic_cache` compares the incoming `query_vec` against cached entry vectors using cosine similarity and returns the best match when `best_score >= threshold` (here `0.88`). Tune the threshold carefully—too low serves stale or wrong answers, while too high yields almost no cache hits.

```python
import numpy as np

def lookup_semantic_cache(query_vec: np.ndarray, entries: list[dict], threshold: float = 0.88):
    best_score, best_resp = 0.0, None
    for item in entries:
        v = item["vec"]
        score = float(np.dot(query_vec, v) / (np.linalg.norm(query_vec) * np.linalg.norm(v) + 1e-9))
        if score > best_score:
            best_score, best_resp = score, item["response"]
    return (best_score >= threshold), best_resp, round(best_score, 4)
```

## 4. Exponential Backoff + Jitter for `429` Rate Limits

Burst traffic against LLM APIs frequently triggers HTTP `429` rate-limit errors, and retrying immediately in a tight loop only amplifies throttling. `call_with_backoff` wraps the API call in a bounded retry loop that sleeps `base_delay * 2**attempt` plus small random jitter so concurrent callers spread out their retries. Note that the `if` condition only re-raises non-`429` errors on the last attempt here, so check your own error-classification rule before using it in production.

```python
import random
import time

def call_with_backoff(fn, max_retries: int = 4, base_delay: float = 0.5):
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if "429" not in str(e) and attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt) + random.uniform(0, 0.25)
            time.sleep(delay)
```

## 5. Cost-Tier Model Router

Sending every short lookup to a frontier reasoning model adds unnecessary latency and multiplies API bills. `pick_model` inspects whether `needs_tools` is set or the query exceeds 35 words, routing complex requests to `gemini-2.5-pro` while defaulting everything else to the faster, cheaper `gemini-2.5-flash`. Start with simple deterministic rules like this before layering on learned classifiers.

```python
def pick_model(query: str, needs_tools: bool = False) -> str:
    if needs_tools or len(query.split()) > 35:
        return "gemini-2.5-pro"                    # frontier reasoning
    return "gemini-2.5-flash"                      # fast, cheap default
```
