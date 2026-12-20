# Module 6: Google Cloud Agent Development Kit (ADK), MCP & A2A

> **Scope:** Vendor-specific Google Cloud / Gemini agent stack. Vendor-neutral agent architecture, context engineering, and evals live in `cser97/repo1/ai_engineering/`.

---

## 1. Google Cloud's Agent Build Options (Pick the Right Lane)

| Pathway | Best For | Key Tool |
| :--- | :--- | :--- |
| **Code-First Custom Agent** | Engineering teams needing full control over tools, state, routing & CI/CD | **Agent Development Kit (ADK)** + `google-genai` SDK |
| **App-First / No-Code** | Orchestrating an enterprise AI workforce across business users | **Google Agentspace** |
| **Grounded Search / RAG** | Managed enterprise RAG over BigQuery & GCS without building vector infra | **Vertex AI Search & Agent Builder** |
| **In-DB SQL AI** | Batch embeddings / summaries directly inside SQL queries | **BigQuery `ML.GENERATE_TEXT` & `VECTOR_SEARCH`** |
| **Dev & Analytics Copilots** | Speeding up coding and notebook debugging | **Gemini Code Assist** / **Gemini in Colab Enterprise** |

---

## 2. Interoperability: MCP vs. A2A in Google ADK

ADK separates *connecting tools* from *talking to other agents*:

- **MCP (Model Context Protocol):** Standardizes **agent ↔ tools & data sources** (consume external MCP servers or expose your own ADK tools as an MCP server — zero custom glue code per client).
- **A2A (Agent-to-Agent Protocol):** Standardizes **agent ↔ agent** communication over HTTP using a discoverable **`agent.json` Agent Card**, letting ADK agents collaborate with remote/third-party agents without sharing internal prompts or credentials.

```mermaid
flowchart LR
    U(["User"]) --> ADK[["ADK Orchestrator Agent"]]
    ADK <-->|"MCP (tools & data)"| BQ[("BigQuery / GCS / APIs")]
    ADK <-->|"A2A (HTTP + agent.json)"| REM[["Partner / Remote Agent"]]
```

---

## 3. Core Production Pillars (ADK + AgentOps)

1. **Right-Size the Model:** Match model tier to task complexity (`gemini-2.5-flash` for routing/fast calls, reasoning models for complex multi-step plans) — never default every step to the heaviest model.
2. **Ground Before Generating:** Combine structured retrieval (BigQuery / Vertex AI Search) and **GraphRAG** when answers depend on multi-hop entity relationships (*symptom → cause → treatment*).
3. **Evaluate Beyond "Vibe-Testing":** Use ADK's built-in evaluation & observability hooks to systematically test **tool-call trajectories** and final outputs before deploying to Cloud Run / Vertex AI Agent Engine.
4. **Ship Securely (AgentOps):** Least-privilege IAM per agent tool, secret management (Secret Manager, never inline keys), output safety filters, and human-in-the-loop gates on irreversible actions.

---

## 4. Minimal `google-genai` SDK Pattern (Current SDK Reminder)

Always use the unified **`google-genai`** package (`from google import genai`) — avoid legacy `google-generativeai`:

```python
import os
from google import genai

# Local AI Studio key OR Vertex AI IAM/ADC:
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
# client = genai.Client(vertexai=True, project="my-gcp-project", location="us-central1")

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Explain MCP vs A2A in 2 plain-English lines.",
)
print(response.text)
```

> Source distilled from Google Cloud's *Startup Technical Guide: AI Agents* (64p) sitting in `sources/knowledge_intake/`.
