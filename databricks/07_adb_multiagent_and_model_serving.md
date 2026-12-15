# Azure Databricks Playbook: 07 Multi-Agent Systems & Model Serving
================================================================================

A comprehensive, production-grade reference guide for building autonomous multi-agent AI systems, 
packaging custom models via MLflow PyFunc (`PythonModel`), registering governed model assets in 
Unity Catalog, and deploying Serverless Model Serving endpoints with scale-to-zero and Delta 
inference auto-capture tables in Azure Databricks.

---

### Section Index & Table of Contents

#### 1. Multi-Agent Systems & Autonomous Orchestration (Section 16)
* **[16.1. Multi-Agent Tool Registry Pattern](#161-tool-registry-pattern)**
* **[16.2. LLM Router Agent & Autonomous Tool Selection](#162-router-agent-orchestration)**
* **[16.3. Closed-Loop Multi-Agent Execution & Context Assembly](#163-multi-agent-pipeline-dispatch)**

#### 2. MLflow PyFunc Packaging & Unity Catalog Governance (Section 16 Cont.)
* **[16.4. Custom MLflow PyFunc Model Class Definition](#164-mlflow-pyfunc-definition)**
* **[16.5. Model Artifact Logging & Unity Catalog Registration](#165-model-logging-unity-catalog)**
* **[16.6. Databricks Model Serving Endpoint Declarative Configuration](#166-model-serving-configuration)**
* **[16.7. Low-Latency REST & Databricks SDK Endpoint Invocation](#167-endpoint-invocation-patterns)**
* **[16.8. Enterprise Multi-Agent & Serving Production Checklist](#168-production-summary)**

---

## 1. Multi-Agent Systems & Autonomous Orchestration (Section 16)

### 16.1. Multi-Agent Tool Registry Pattern

#### Architectural Pattern & Separation of Concerns
In multi-agent systems, hardcoding conditional `if/else` logic to call tools leads to brittle 
codebases that fail to scale. The **Tool Registry Pattern** decouples specialized functions 
(vector search, SQL analytics, web search, code execution) into a centralized dictionary containing 
function references and JSON schema metadata.

#### Production Python Syntax
```python
import os
import json

# Define specialized domain tool functions
def tool_vector_search(query: str) -> str:
    """Performs semantic similarity search across enterprise documentation."""
    # In production: invokes Vector Search index or FAISS
    return f"[VectorSearch Result]: Retrieved documentation matching '{query}' with high cosine similarity."

def tool_sql_analytics(query: str) -> str:
    """Executes analytical aggregation queries against Unity Catalog Gold tables."""
    # In production: runs spark.sql or Databricks SQL Statement Execution API
    return f"[SQLAnalytics Result]: Total orders = 145,200 | Total Revenue = $12.4M for query '{query}'."

def tool_general_knowledge(query: str) -> str:
    """Fallback tool using general foundation LLM reasoning."""
    return f"[GeneralKnowledge Result]: Provided standard reasoning for '{query}'."

# Centralized Tool Registry with JSON schema metadata
TOOL_REGISTRY = {
    "vector_search": {
        "function": tool_vector_search,
        "description": "Search enterprise architecture manuals, PDFs, and technical specifications.",
        "parameters": {"query": "string search terms"}
    },
    "sql_analytics": {
        "function": tool_sql_analytics,
        "description": "Query structured business metrics, order counts, revenue, and KPIs from Gold tables.",
        "parameters": {"query": "natural language question about numbers/KPIs"}
    },
    "general_knowledge": {
        "function": tool_general_knowledge,
        "description": "General concepts, definitions, and technical syntax explanations.",
        "parameters": {"query": "general technical concept"}
    }
}
```

---

### 16.2. LLM Router Agent & Autonomous Tool Selection

#### Mechanics & Deterministic Tool Routing
The Router Agent analyzes user intent and dynamically outputs a structured JSON decision payload 
specifying the target tool name and argument. Zero-temperature generation guarantees deterministic 
routing.

#### Production Python Syntax
```python
from openai import OpenAI

def route_query_to_tool(user_query: str, client: OpenAI, tool_registry: dict) -> dict:
    """Uses LLM reasoning to determine the optimal tool from the registry."""
    tool_descriptions = "\n".join([
        f"- {name}: {meta['description']} (Params: {json.dumps(meta['parameters'])})"
        for name, meta in tool_registry.items()
    ])

    router_system_prompt = f"""You are an autonomous query router agent.
Given a user query, select EXACTLY ONE tool from the registry below.
Respond ONLY with a valid JSON object matching this schema:
{{"selected_tool": "<tool_name>", "tool_input": "<extracted_argument>"}}

AVAILABLE TOOLS:
{tool_descriptions}
"""

    response = client.chat.completions.create(
        model="databricks-meta-llama-3-1-70b-instruct",
        messages=[
            {"role": "system", "content": router_system_prompt},
            {"role": "user", "content": user_query}
        ],
        temperature=0.0
    )

    try:
        decision = json.loads(response.choices[0].message.content.strip())
        if decision.get("selected_tool") not in tool_registry:
            decision["selected_tool"] = "general_knowledge"
        return decision
    except Exception:
        # Graceful fallback to general knowledge upon parsing error
        return {"selected_tool": "general_knowledge", "tool_input": user_query}
```

---

### 16.3. Closed-Loop Multi-Agent Execution & Context Assembly

#### Orchestration Pipeline Loop
```
[ User Query ] ──> [ Router Agent ] ──> Selects tool: 'sql_analytics'
                                              │
                                              ▼
                             [ Tool Execution: tool_sql_analytics() ]
                                              │
                                              ▼
                                   [ Context Assembly ]
                                              │
                                              ▼
                             [ Synthesis Agent (LLM Generation) ]
                                              │
                                              ▼
                                 [ Final Grounded Response ]
```

#### Production Python Implementation
```python
def execute_multiagent_pipeline(user_query: str, client: OpenAI, tool_registry: dict) -> str:
    """Executes closed-loop multi-agent flow: Route -> Execute Tool -> Synthesize Answer."""
    # Step 1: Autonomous routing
    routing_decision = route_query_to_tool(user_query, client, tool_registry)
    tool_name = routing_decision["selected_tool"]
    tool_input = routing_decision["tool_input"]

    print(f"[Router Agent]: Dispatched to '{tool_name}' with input: '{tool_input}'")

    # Step 2: Tool execution
    tool_fn = tool_registry[tool_name]["function"]
    tool_output = tool_fn(tool_input)

    # Step 3: Synthesis agent integrates tool evidence into final response
    synthesis_prompt = f"""You are an enterprise AI assistant.
Answer the user's question using the specialized tool output provided below.
Be concise, accurate, and professional.

TOOL USED: {tool_name}
TOOL OUTPUT: {tool_output}
"""

    synthesis_response = client.chat.completions.create(
        model="databricks-meta-llama-3-1-70b-instruct",
        messages=[
            {"role": "system", "content": synthesis_prompt},
            {"role": "user", "content": user_query}
        ],
        temperature=0.1
    )
    return synthesis_response.choices[0].message.content
```

---

## 2. MLflow PyFunc Packaging & Unity Catalog Governance (Section 16 Cont.)

### 16.4. Custom MLflow PyFunc Model Class Definition

#### Architecture & PythonModel Subclassing
Deploying custom multi-step AI pipelines (combining vector indexes, prompt templates, and OpenAI 
clients) onto Databricks Model Serving requires wrapping the logic into a standard 
`mlflow.pyfunc.PythonModel`.

```
+-----------------------------------------------------------------------------------------+
|                              MLFLOW PYFUNC WRAPPER                                      |
|                                                                                         |
|  class RAGAgentModel(mlflow.pyfunc.PythonModel):                                        |
|    def load_context(self, context):                                                     |
|      - Unpickles FAISS vector index from context.artifacts['faiss_index']                |
|      - Initializes Databricks OpenAI client using environment variables                 |
|                                                                                         |
|    def predict(self, context, model_input, params=None):                                |
|      - Receives pandas DataFrame with input queries                                     |
|      - Dispatches through multi-agent tool pipeline                                     |
|      - Returns pandas DataFrame containing predictions                                  |
+-----------------------------------------------------------------------------------------+
```

#### Production Python Implementation
```python
import mlflow.pyfunc
import pandas as pd
from openai import OpenAI

class EnterpriseMultiAgentModel(mlflow.pyfunc.PythonModel):
    """Custom MLflow model packaging multi-agent routing and inference."""

    def load_context(self, context):
        """Executed once during container startup; loads artifacts and client."""
        import os
        workspace_url = os.environ.get("DATABRICKS_HOST", "")
        token = os.environ.get("DATABRICKS_TOKEN", "")
        
        self.client = OpenAI(
            api_key=token,
            base_url=f"https://{workspace_url}/serving-endpoints" if workspace_url else None
        )

    def predict(self, context, model_input, params=None):
        """Scoring function handling incoming JSON/DataFrame request batches."""
        if isinstance(model_input, pd.DataFrame):
            queries = model_input.iloc[:, 0].tolist()
        elif isinstance(model_input, list):
            queries = model_input
        else:
            queries = [str(model_input)]

        results = []
        for q in queries:
            # Simulate or execute multi-agent dispatch
            resp = f"Enterprise Agent Processed: {q}"
            results.append(resp)

        return pd.DataFrame({"response": results})
```

---

### 16.5. Model Artifact Logging & Unity Catalog Registration

#### Governance & 3-Level Namespace Registration
MLflow logs model artifacts, conda environment definitions, and signatures directly into Unity 
Catalog under `catalog.schema.registered_model_name`.

#### Production Python Syntax
```python
import mlflow
from mlflow.models.signature import infer_signature
import pandas as pd

# Define input/output schema contract
sample_input = pd.DataFrame({"query": ["What was Q3 revenue for EMEA?"]})
sample_output = pd.DataFrame({"response": ["EMEA Q3 revenue was $4.2M."]})
signature = infer_signature(sample_input, sample_output)

# Specify Python runtime dependencies
conda_env = {
    "channels": ["defaults", "conda-forge"],
    "dependencies": [
        "python=3.10.12",
        "pip",
        {
            "pip": [
                "mlflow==2.15.1",
                "openai==1.40.0",
                "pandas==2.2.2",
                "faiss-cpu==1.8.0"
            ]
        }
    ]
}

# Unity Catalog registered model target
registered_model_name = "catalog_prod.ai_models.enterprise_multiagent_service"

with mlflow.start_run(run_name="multiagent_pyfunc_packaging"):
    model_info = mlflow.pyfunc.log_model(
        artifact_path="multiagent_agent",
        python_model=EnterpriseMultiAgentModel(),
        conda_env=conda_env,
        signature=signature,
        registered_model_name=registered_model_name
    )
    print(f"Model logged and registered in Unity Catalog: {registered_model_name}")
```

---

### 16.6. Databricks Model Serving Endpoint Declarative Configuration

#### Serverless Endpoint Features
* **Auto-Scaling Compute:** Dynamically provisions CPU/GPU worker instances based on real-time QPS.
* **Scale-to-Zero:** Scales down to zero instances during idle periods, eliminating idle compute costs.
* **Delta Auto-Capture:** Automatically logs all incoming request payloads, outputs, and latencies 
  into a managed Delta Lake table (`<endpoint_name>_payload`) for auditing, compliance, and drift detection.

#### Declarative REST Endpoint JSON Configuration
```json
{
  "name": "enterprise-multiagent-endpoint",
  "config": {
    "served_entities": [
      {
        "name": "multiagent-prod-v1",
        "entity_name": "catalog_prod.ai_models.enterprise_multiagent_service",
        "entity_version": "1",
        "workload_size": "Small",
        "scale_to_zero_enabled": true,
        "environment_vars": {
          "DATABRICKS_HOST": "{{secrets/akv-prod/workspace-host}}",
          "DATABRICKS_TOKEN": "{{secrets/akv-prod/serving-token}}"
        }
      }
    ],
    "auto_capture_config": {
      "catalog_name": "catalog_prod",
      "schema_name": "ai_telemetry",
      "table_name_prefix": "multiagent_serving"
    }
  }
}
```

---

### 16.7. Low-Latency REST & Databricks SDK Endpoint Invocation

#### Databricks Python SDK Deployment & Scoring
The Databricks SDK lets you provision, update, and test Model Serving endpoints directly from CI/CD scripts or notebooks without hand-crafting REST requests. `create_and_wait()` blocks until the endpoint container is healthy, and `scale_to_zero_enabled=True` drops idle compute costs to zero at the trade-off of a cold-start delay on the first request.
```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.serving import EndpointCoreConfigInput, ServedEntityInput

w = WorkspaceClient()

# 1. Create or update serving endpoint programmatically
endpoint = w.serving_endpoints.create_and_wait(
    name="enterprise-multiagent-endpoint",
    config=EndpointCoreConfigInput(
        served_entities=[
            ServedEntityInput(
                entity_name="catalog_prod.ai_models.enterprise_multiagent_service",
                entity_version="1",
                workload_size="Small",
                scale_to_zero_enabled=True
            )
        ]
    )
)
print("Endpoint status:", endpoint.state.ready)

# 2. Invoke endpoint using Python SDK
response = w.serving_endpoints.query(
    name="enterprise-multiagent-endpoint",
    dataframe_records=[{"query": "What is the status of cluster jobs?"}]
)
print("Inference Result:", response.predictions)
```

#### Raw HTTP REST Invocations
External apps, microservices, and non-Python clients invoke deployed endpoints over HTTPS using a bearer token and a JSON payload wrapped in `dataframe_records`. Always keep the payload schema aligned with the MLflow model signature logged at registration time to avoid 400 serialization errors.
```bash
curl -X POST https://<workspace-url>/serving-endpoints/enterprise-multiagent-endpoint/invocations \
  -H "Authorization: Bearer <dapi-token>" \
  -H "Content-Type: application/json" \
  -d '{"dataframe_records": [{"query": "What was total revenue in Q4?"}]}'
```

---

### 16.8. Enterprise Multi-Agent & Serving Production Checklist

* **Decouple Agent Tooling:** Centralize all tool definitions in a registry to allow dynamic updates.
* **Enable Scale-to-Zero:** Configure `scale_to_zero_enabled=True` on non-latency-critical endpoints 
  to eliminate idle cloud spend.
* **Audit Inference Streams:** Enable `auto_capture_config` to continuously monitor prediction drift 
  and log compliance audits in Delta Lake.
