# Gemini & Generative AI Hands-On Playbook (Google Cloud Stack Only)

> **Clean Separation:** This folder holds **Google-specific** syntax and guides (`google-genai`, Vertex AI, BigQuery Vector Search, ADK). Vendor-neutral RAG, Context Engineering, MCP/A2A concepts, and Agent Evals live in `cser97/repo1/ai_engineering/`. Legacy `.ipynb` notebooks are tucked cleanly inside [`./archive/`](./archive/).

---

## 🔑 Authentication: API Key vs. Vertex AI

All notebooks in this repository are configured to run **out-of-the-box on your local machine using
a standard API Key**, while including exact reference code for enterprise **Google Cloud Vertex
AI**.

### 1. Default (Local / Personal): Google AI Studio API Key
- Get your free API key at [aistudio.google.com](https://aistudio.google.com).
- Set it in your environment:
  ```powershell
  $env:GEMINI_API_KEY="AIzaSy..."
  ```
- Or pass it directly to the client:
  ```python
  from google import genai
  client = genai.Client(api_key="your-api-key")
  ```

### 2. Enterprise: Google Cloud Vertex AI
- Used in corporate GCP environments, Qwiklabs, and production pipelines.
- Authenticates via IAM / ADC with a Google Cloud Project:
  ```python
  client = genai.Client(vertexai=True, project="my-gcp-project", location="us-central1")
  ```

---

## 📚 Curriculum Structure

| Guide | Focus Area | Key Concepts Covered |
| :--- | :--- | :--- |
| **[`01_gemini_core_sdk_syntax.md`](./01_gemini_core_sdk_syntax.md)** | **Core SDK & Text Generation** | Dual Authentication (AI Studio vs. Vertex AI), All-at-Once vs. Streaming token generation, Zero-shot, Few-shot dialect conversion demonstrations, System Instructions, and Parameter Tuning (`temperature`, `top_p`, `top_k`, `max_output_tokens`, `stop_sequences`). |
| **[`02_gemini_multimodal_and_tools_syntax.md`](./02_gemini_multimodal_and_tools_syntax.md)** | **Multimodal Vision & Tool Grounding** | Image analysis with local bytes and GCS (`gs://`) URIs, PDF & audio ingestion, real-time Google Search grounding tool (`types.Tool`), citations metadata retrieval, Python code execution sandbox, and safety threshold filters. |
| **[`03_gemini_structured_outputs_and_json_syntax.md`](./03_gemini_structured_outputs_and_json_syntax.md)** | **Structured Outputs & JSON Schemas** | Pydantic model response schemas (`response_mime_type="application/json"`), Domain Enum constraints, unstructured log entity extraction, custom Function Calling tools, and SFT JSONL dataset preparation. |
| **[`04_gemini_chat_and_streaming_apps_syntax.md`](./04_gemini_chat_and_streaming_apps_syntax.md)** | **Chat Sessions & App Streaming** | Stateful multi-turn chat sessions (`client.chats.create`), conversation history management, reactive Streamlit token streaming (`st.write_stream`), Dockerfile port `8080` containerization, and Cloud Run CI/CD CLI commands. |
| **[`05_bigquery_vector_search_and_ml_syntax.md`](./05_bigquery_vector_search_and_ml_syntax.md)** | **BigQuery AI/ML & Vector Search SQL** | Cloud Resource Connections & IAM, GCS Object Tables DDL, Remote Embedding Models (`multimodalembedding@001`), Batch Embeddings (`ML.GENERATE_EMBEDDING`), Cross-modal `VECTOR_SEARCH`, IVF Vector Indexing, and in-database Gemini LLM SQL (`ML.GENERATE_TEXT`). |
| **[`06_google_adk_mcp_and_a2a_guide.md`](./06_google_adk_mcp_and_a2a_guide.md)** | **Google ADK, MCP, A2A & AgentOps** | Code-first ADK vs. Google Agentspace, MCP (tools) vs. A2A (`agent.json` Agent Card), GraphRAG grounding, AgentOps evals, and current `google-genai` SDK pattern. |
| **[`GCP_PORTAL_HANDS_ON_PROCEDURES.md`](./GCP_PORTAL_HANDS_ON_PROCEDURES.md)** | **GCP Portal Setup & Hands-On Tasks** | Complete non-coding, click-by-click web console guide: Enabling APIs, GCS buckets, BigQuery Connections, IAM security permissions, Vertex AI Studio, Artifact Registry, and Cloud Run GUI deployment. |
| **[`gcp_foundations_qna.md`](./gcp_foundations_qna.md)** | **GCP Foundations Knowledge Bank (Q&A)** | Google Cloud Computing Fundamentals assessment questions: Resource hierarchy, Cloud SDK tools (`gcloud`, `bq`, `gsutil`), Quotas vs. Budgets, Project identifiers, and Service APIs. |

*(Raw `.ipynb` backups for modules `01–05` live in [`./archive/`](./archive/) — safe to keep or remove anytime per anti-clutter rule.)*

---

## 💡 What a Data Engineer Needs to Know About Vertex AI

1. **Vertex AI Studio**: The web prompt playground (Agent Platform) where you design, test prompts,
   and export Python SDK code.
2. **BigQuery + Gemini Integration**: Calling Gemini inside SQL queries via `ML.GENERATE_TEXT` over
   BigQuery tables (no Python server required).
3. **Vertex AI Search & Agent Builder**: Managed enterprise RAG over BigQuery datasets and GCS
   storage without building custom vector databases.
4. **Vertex AI Feature Store & Vector Search**: High-throughput vector indexing (ScaNN) for enterprise embeddings.
