# AI Engineering Code & Syntax Playbook (`ai/`)

Copy-pasteable syntax extracted from `Projectx/agentic-ai-playbook/` and `AI/notes/` (`T1–T13`). The guides follow the implementation flow: prepare documents, create searchable vectors, retrieve and rank results, then build RAG and agent workflows. Pairs 1-to-1 with the visual architecture guides in `repo1/ai_engineering/`.

| File | Topics (`AI/notes` T1–T13) | Pairs With (`repo1/ai_engineering/`) |
| :--- | :--- | :--- |
| [01_ingestion_and_chunking.md](01_ingestion_and_chunking.md) | `T1–T2`: Text cleaning, PII masking, token counting, fixed-window and section chunking | `01` |
| [02_embeddings_and_vector_indexes.md](02_embeddings_and_vector_indexes.md) | `T3–T4`: Gemini embeddings, cosine similarity, FAISS and Chroma indexes | `02` |
| [03_hybrid_search.md](03_hybrid_search.md) | `T5`: BM25 lexical search, dense results and Reciprocal Rank Fusion | `02` |
| [04_prompts_structured_outputs_and_tools.md](04_prompts_structured_outputs_and_tools.md) | `T6`: Gemini SDK roles, temp/top-p, Pydantic JSON, function calling | `03` |
| [05_rag_patterns_and_citations.md](05_rag_patterns_and_citations.md) | `T7`: Naive, Advanced, Query-Transform, CRAG, Self-RAG, Adaptive, GraphRAG | `03`, `07` |
| [06_agents_react_multiagent_and_mcp.md](06_agents_react_multiagent_and_mcp.md) | `T8`: ReAct loop, `max_steps`, tool registry, Plan-and-Solve, Supervisor, MCP | `04` |
| [07_memory_guardrails_caching_and_routing.md](07_memory_guardrails_caching_and_routing.md) | `T8, T12`: `sqlglot` AST guardrails, memory window, semantic cache, 429 retry | `05` |
| [08_serving_ollama_finetuning_and_evals.md](08_serving_ollama_finetuning_and_evals.md) | `T9–T11, T13`: Ollama CLI/API, FastAPI SSE, LoRA/QLoRA, RAG Triad evals | `06` |

**Related AI Syntax Already in `repo2/`**:
- Google GenAI SDK & BigQuery Vector Search: [`../gemini/`](../gemini/README.md)
- Databricks Foundation Models, LoRA & MLflow: [`../databricks/05_adb_rag_and_foundation_models.md`](../databricks/05_adb_rag_and_foundation_models.md)
- Azure SQL `VECTOR` & DiskANN: [`../azure_sql/03-ai-cicd-integration.md`](../azure_sql/03-ai-cicd-integration.md)
