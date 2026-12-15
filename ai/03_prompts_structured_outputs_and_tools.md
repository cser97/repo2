# 03 — Prompts, Structured JSON & Tool Calling (`T6`)

## 1. Gemini Client Initialization & Hyperparameters (`google-genai`)

Calling Gemini reliably in production requires explicit API authentication, system guardrails, and sampling settings tailored to your task. This snippet initializes `genai.Client` from `GEMINI_API_KEY` and sends a prompt to `gemini-2.5-flash` with `GenerateContentConfig`. Setting `temperature=0.0` produces deterministic output ideal for JSON or SQL, while `top_p` and `max_output_tokens` cap randomness and response length.

```python
import os
from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

resp = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Summarize Delta Lake liquid clustering in 2 bullets.",
    config=types.GenerateContentConfig(
        system_instruction="Be concise and factual. Refuse out-of-scope requests.",
        temperature=0.0,   # deterministic JSON / SQL; use 0.7-1.0 for creative text
        top_p=0.9,
        max_output_tokens=512,
    ),
)
print(resp.text)
```

## 2. Strict Structured Output (`Pydantic` + `response_schema`)

Parsing free-form LLM text with regex breaks downstream code whenever the model changes wording or adds commentary. Defining a Pydantic `BaseModel` with `Literal` enums and field constraints (`ge=0`) and passing it as `response_schema` with `response_mime_type="application/json"` constrains Gemini to emit valid JSON matching that contract. `model_validate_json` then deserializes and validates the response into a typed Python object, raising immediately if anything violates the schema.

```python
from typing import Literal
from pydantic import BaseModel, Field

class IncidentSummary(BaseModel):
    root_cause: str = Field(description="Concise technical cause")
    severity: Literal["LOW", "MEDIUM", "HIGH", "SEV1"]
    live_lag_seconds: int = Field(ge=0)
    recovery_steps: list[str]

resp = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Node 4 threw ERR-9021 with 380s replication lag.",
    config=types.GenerateContentConfig(
        temperature=0.0,
        response_mime_type="application/json",
        response_schema=IncidentSummary,
    ),
)
parsed = IncidentSummary.model_validate_json(resp.text)
print(parsed.severity, parsed.live_lag_seconds)
```

## 3. Function / Tool Calling Declaration

LLMs cannot inspect live databases or internal APIs on their own, so they need structured tool definitions to request fresh data. Passing a plain Python function (`get_order_status`) with type hints and a docstring in `tools=[...]` lets the SDK expose its schema to Gemini automatically. When the user asks about an order, the model invokes the tool with the extracted `order_id` and uses the returned dict to ground its reply—note that in production you should guard side-effecting tools behind validation and timeouts.

```python
def get_order_status(order_id: str) -> dict:
    """Returns shipping status for an order ID."""
    return {"order_id": order_id, "status": "shipped", "eta_days": 2}

resp = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Where is order ORD-2026-1001?",
    config=types.GenerateContentConfig(
        tools=[get_order_status],
        temperature=0.0,
    ),
)
print(resp.text)
```

## 4. Few-Shot & Chain-of-Thought Template

Zero-shot prompts often waver on borderline categories or inconsistent output labels. This template embeds concrete input-to-label examples alongside a short reasoning cue before injecting `{user_query}`, steering the model toward the exact taxonomy (`BILLING`, `SHIPPING`, or `TECHNICAL`). Keep examples balanced across classes so the model does not over-predict whichever label appears most often.

```python
FEW_SHOT_PROMPT = """Classify intent as BILLING, SHIPPING, or TECHNICAL.

Examples:
Q: "My card was charged twice." -> BILLING
Q: "Package stuck in customs." -> SHIPPING

Now classify (think briefly, then output label):
Q: "{user_query}" ->"""
```
