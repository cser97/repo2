# Module 3: Gemini Structured Outputs, JSON Schemas & Function Calling Syntax
================================================================================

# Module 3: Gemini Structured Outputs, JSON Schemas & Function Calling Syntax
================================================================================
A production syntax reference for enforcing strict JSON return types, Pydantic data modeling,
enum constraints, function calling tool definitions, and fine-tuning dataset preparation.

---
## 1. Client Setup
Structured output generation, entity extraction, and custom tool calling all run through the unified `genai.Client`. Pull `GEMINI_API_KEY` from the environment rather than hardcoding secrets, and import `types` to access `GenerateContentConfig`.

```python
import os
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "your-api-key"))
```

---

---
## 2. Pydantic Model Structured Outputs

Asking an LLM to "reply in JSON" with prompt text alone still risks markdown fences (` ```json `), missing keys, or invalid enum values that crash downstream parsers. Passing a Pydantic `BaseModel` as `response_schema` with `response_mime_type="application/json"` uses constrained decoding so every token matches your exact fields, types, and `Enum` values. Use `Field(description=...)` to guide what belongs in each field, and parse `response.text` with `SQLOptimizationPlan.model_validate_json()` in production.

```python
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field

# Define Domain Enums
class Dialect(str, Enum):
    BIGQUERY = "BIGQUERY"
    SNOWFLAKE = "SNOWFLAKE"
    TSQL = "TSQL"
    POSTGRESQL = "POSTGRESQL"

class Complexity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

# Define Target Output Schema
class SQLOptimizationPlan(BaseModel):
    query_dialect: Dialect
    estimated_complexity: Complexity
    bottlenecks: List[str] = Field(description="Identified query bottlenecks")
    optimized_sql: str = Field(description="The refactored high performance SQL query")
    estimated_cost_reduction_percent: float = Field(description="Projected % cost reduction")

# Configure Structured JSON Output
structured_config = types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=SQLOptimizationPlan,
    temperature=0.0
)

query_to_audit = """
SELECT * FROM sales_orders WHERE YEAR(order_date) = 2026 AND customer_id IN (SELECT id FROM vip_customers);
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=f"Audit and optimize this query for BigQuery: {query_to_audit}",
    config=structured_config
)

print("Strict Structured JSON Output:")
print(response.text)
```

---

---
## 3. Entity Extraction from Unstructured Text

Regex parsers break whenever log formats shift, services change wording, or new error types appear. Defining a wrapper Pydantic model (`IncidentReport`) holding a `List[LogIncident]` lets Gemini parse heterogeneous multi-line logs into a clean, typed array of incident records in one call. Setting `temperature=0.0` maximizes extraction accuracy and consistency across repeated batch runs.

```python
class LogIncident(BaseModel):
    timestamp: str
    service_name: str
    error_level: str
    root_cause: str
    suggested_fix: str

class IncidentReport(BaseModel):
    total_incidents: int
    incidents: List[LogIncident]

extraction_config = types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=IncidentReport,
    temperature=0.0
)

raw_logs = """
2026-11-12 04:12:01 ERROR [dataproc-worker-01] java.lang.OutOfMemoryError: Java heap space during broadcast exchange
2026-11-12 04:15:22 WARN  [bigquery-connector] Rate limit 429 quota exceeded for project analytics-prod
2026-11-12 04:18:55 FATAL [composer-scheduler] AirflowTaskTimeout: Task DAG_Daily_Sales failed after 3600s
"""

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=f"Extract all failure events from these logs: {raw_logs}",
    config=extraction_config
)
print(response.text)
```

---

---
## 4. Custom Function Calling (Tools) Syntax

When Gemini needs live internal metadata—like BigQuery row counts or warehouse partitioning—you cannot bake that changing state into the prompt. Passing a typed Python function with a clear docstring directly in `tools=[get_table_metadata]` lets the SDK auto-generate the JSON schema so the model emits a structured `function_call` with `call.name` and `call.args`. Important: in this manual inspection pattern, the model does *not* execute the function for you—your app runs `get_table_metadata(**call.args)` and sends the result back in a follow-up turn.

```python
# 1. Define custom function with clear type hints and docstring
def get_table_metadata(table_name: str, dataset: str) -> dict:
    """Retrieves column names, partition status, and row count for a BigQuery table.

    Args:
        table_name: The name of the table.
        dataset: The dataset containing the table.
    """
    # Mock production implementation:
    return {
        "table": f"{dataset}.{table_name}",
        "partition_column": "transaction_date",
        "row_count": 450_000_000,
        "is_clustered": True,
        "cluster_columns": ["customer_id", "region"]
    }

# 2. Attach function directly into types.GenerateContentConfig tools list
tool_config = types.GenerateContentConfig(
    tools=[get_table_metadata],
    temperature=0.0
)

# 3. Model automatically emits a function_call object when tool is required
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="How many rows are in the orders table in the production dataset?",
    config=tool_config
)

# Inspect Function Calls
if response.candidates and response.candidates[0].function_calls:
    for call in response.candidates[0].function_calls:
        print(f"Model requested function: {call.name}")
        print(f"Arguments: {call.args}")
```

---

---
## 5. Supervised Fine-Tuning (SFT) Dataset Preparation Syntax

When few-shot prompting still falls short on specialized migrations or internal DSL syntax, fine-tuning bakes those domain patterns directly into the model weights. Vertex AI SFT expects newline-delimited JSON (`.jsonl`) where each line is an independent JSON object containing a `messages` array with `system`, `user`, and `model` roles. Keep every line valid JSON with no trailing commas and ensure examples are diverse and high-quality—noisy training rows degrade accuracy fast.

```python
import json

# Production JSONL schema for Gemini Supervised Fine-Tuning
tuning_records = [
    {
        "messages": [
            {"role": "system", "content": "You are a PySpark migration specialist."},
            {"role": "user", "content": "Convert pandas df.dropna(subset=['id']) to PySpark."},
            {"role": "model", "content": "df.filter(df['id'].isNotNull())"}
        ]
    },
    {
        "messages": [
            {"role": "system", "content": "You are a PySpark migration specialist."},
            {"role": "user", "content": "Convert pandas df.rename(columns={'old': 'new'}) to PySpark."},
            {"role": "model", "content": "df.withColumnRenamed('old', 'new')"}
        ]
    }
]

# Write out training.jsonl
output_path = "tuning_dataset.jsonl"
with open(output_path, "w", encoding="utf-8") as f:
    for record in tuning_records:
        f.write(json.dumps(record) + "\n")

print(f"Wrote {len(tuning_records)} tuning examples to {output_path}")

# Submission Command via Google Cloud Vertex AI SDK:
# from google.cloud import aiplatform
# sft_job = aiplatform.CustomJob(...) # or via gcloud ai custom-jobs create
```

---
