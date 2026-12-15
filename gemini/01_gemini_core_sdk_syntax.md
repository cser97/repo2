# Module 1: Gemini Core SDK & Text Generation Syntax
================================================================================

# Module 1: Gemini Core SDK & Text Generation Syntax
================================================================================
A production syntax reference for the modern **Google GenAI SDK** (`google-genai`).
Covers dual-backend client initialization, all-at-once & streaming generation, hyperparameters,
system instructions, and few-shot in-context demonstration templates.

---
## 1. SDK Installation & Client Initialization

### 1.1 Package Installation
Install `google-genai`, the unified modern SDK that replaces the legacy `google-generativeai` package. Keeping `--upgrade` in notebooks ensures you get the latest `types` definitions, streaming helpers, and structured output support across both AI Studio and Vertex AI.

```python
# %pip install --upgrade google-genai
```

---

### 1.2 Dual-Backend Client Initialization
Prototypes run fastest with an AI Studio API key, while enterprise production requires IAM authentication, regional routing, and auditability through Vertex AI. The `google-genai` SDK uses the exact same `genai.Client` class for both backends—pass `api_key` for AI Studio (or let it auto-read `GEMINI_API_KEY`), or flip `vertexai=True` with `project` and `location` to authenticate via ADC/Workload Identity. Keep all downstream `client.models.*` calls unchanged when promoting code from dev to prod.

```python
import os
from google import genai
from google.genai import types

# Pattern A: Google AI Studio (API Key - Local / Developer)
# Automatically reads os.environ['GEMINI_API_KEY'] if api_key is omitted
client_aistudio = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "your-api-key"))

# Pattern B: Google Cloud Vertex AI (IAM / ADC - Enterprise Cloud)
# Authenticates via gcloud / Workload Identity using project and regional location
client_vertex = genai.Client(
    vertexai=True,
    project=os.environ.get("GCP_PROJECT_ID", "my-gcp-project"),
    location=os.environ.get("GCP_LOCATION", "us-central1")
)
```

---

---
## 2. Text Generation Modes

### 2.1 Standard Generation (All-At-Once)
Batch ETL jobs, automated SQL audits, and background summarizers need the complete answer in one object rather than incremental chunks. `client.models.generate_content()` blocks until generation finishes, exposing the text on `response.text` and exact billing counts on `response.usage_metadata`. Always log `prompt_token_count` and `candidates_token_count` in batch pipelines so you can catch runaway prompts early.

```python
# Default model choice: gemini-2.5-flash for speed and cost efficiency
response = client_aistudio.models.generate_content(
    model="gemini-2.5-flash",
    contents="Explain the difference between clustered and non-clustered indexes in 3 concise bullet points."
)

print("Generated Response:")
print(response.text)
print(f"Token Usage: Prompt={response.usage_metadata.prompt_token_count}, Output={response.usage_metadata.candidates_token_count}")
```

---

### 2.2 Streaming Content Generation
Waiting 5–10 seconds for a long response makes CLI tools and chat UIs feel frozen even when generation is healthy. `generate_content_stream()` yields partial response chunks as soon as tokens are decoded so you can print or render them immediately. Always guard with `if chunk.text:` because final metadata chunks can contain `None` or empty text.

```python
response_stream = client_aistudio.models.generate_content_stream(
    model="gemini-2.5-flash",
    contents="Draft a step-by-step checklist for migrating a SQL Server database to BigQuery."
)

for chunk in response_stream:
    if chunk.text:
        print(chunk.text, end="", flush=True)
print()
```

---

### 2.3 Asynchronous Generation (AsyncIO)
Calling the synchronous `generate_content()` inside a FastAPI route or batch coroutine blocks the entire event loop while waiting on Gemini's HTTP response. Switching to the `.aio` namespace (`await client.aio.models.generate_content(...)`) frees the event loop to handle other requests concurrently. Remember that inside notebooks or scripts you must `await` it inside an active event loop or run it via `asyncio.run(...)`.

```python
import asyncio

async def generate_summary_async(prompt_text: str):
    async_client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
    response = await async_client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt_text
    )
    return response.text

# Example invocation in async loop:
# summary = await generate_summary_async("Summarize Apache Spark shuffling.")
```

---

---
## 3. Generation Hyperparameters (`GenerateContentConfig`)

Configure temperature, sampling filters (Top-P, Top-K), output limits, and stop sequences.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `temperature` | `float` (0.0 - 2.0) | `1.0` | Controls randomness. `0.0` = deterministic & factual. `1.0`+ = creative. |
| `top_p` | `float` (0.0 - 1.0) | `0.95` | Picks from the top P% most likely words (e.g. 0.8 = top 80% pool). |
| `top_k` | `int` (1 - 40) | `40` | Limits choice to the top K most likely words (e.g. 20 = pick from top 20 words). |
| `max_output_tokens` | `int` | `8192` | Hard cap on token count generated. |
| `stop_sequences` | `list[str]` | `None` | Strings that halt token generation immediately when encountered. |

```python
# Configuration Pattern: Strict, Deterministic SQL Code Generation
sql_code_config = types.GenerateContentConfig(
    temperature=0.0,            # 0.0 forces maximum determinism
    top_p=0.8,
    top_k=20,
    max_output_tokens=512,
    stop_sequences=["```\n", ";"]
)

response = client_aistudio.models.generate_content(
    model="gemini-2.5-flash",
    contents="Write a BigQuery SQL query to calculate a 7-day rolling revenue average.",
    config=sql_code_config
)
print(response.text)
```

---

---
## 4. System Instructions Syntax

Putting persona rules, formatting constraints, and length limits inside every user prompt wastes boilerplate and makes multi-turn behavior drift. Passing `system_instruction` inside `GenerateContentConfig` separates privileged developer rules from untrusted user input and keeps the model anchored across turns. Pair it with a low `temperature` (`0.0–0.2`) when you need strict rule compliance rather than conversational variety.

```python
# Enforce role, tone, and strict output format constraints
system_instruction = """
You are a Principal Cloud Data Architect.
Operational Rules:
1. Always evaluate solutions based on: Compute Cost, Query Latency, and Partition Pruning.
2. Structure answers with exact SQL or Python code snippets first, followed by a bulleted explanation.
3. Keep prose explanations strictly under 50 words.
4. No pleasantries or conversational greetings.
"""

architect_config = types.GenerateContentConfig(
    system_instruction=system_instruction,
    temperature=0.1
)

response = client_aistudio.models.generate_content(
    model="gemini-2.5-flash",
    contents="Should I use BigQuery partition by DATE or cluster by customer_id for a 50 TB transaction log?",
    config=architect_config
)
print(response.text)
```

---

---
## 5. Few-Shot In-Context Prompting Syntax

Describing a strict dialect mapping or output format purely in prose often yields inconsistent phrasing or extra commentary. Embedding a handful of `Input: / Output:` examples directly in the prompt teaches the model the exact transformation pattern via in-context learning—ending with a dangling `Output:` cues completion in the same format. Set `temperature=0.0` so the model commits deterministically to the demonstrated pattern instead of paraphrasing.

```python
few_shot_prompt = """
Convert T-SQL dialect functions to Google BigQuery Standard SQL:

Input: GETDATE()
Output: CURRENT_TIMESTAMP()

Input: DATEADD(day, -7, GETDATE())
Output: TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)

Input: DATEDIFF(day, start_date, end_date)
Output: DATE_DIFF(end_date, start_date, DAY)

Input: ISNULL(revenue, 0)
Output: COALESCE(revenue, 0)

Input: DATEADD(month, 3, order_timestamp)
Output:
"""

response = client_aistudio.models.generate_content(
    model="gemini-2.5-flash",
    contents=few_shot_prompt,
    config=types.GenerateContentConfig(temperature=0.0)
)
print("Translated SQL Syntax:")
print(response.text.strip())
```

---
