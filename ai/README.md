# AI Engineering Code & Syntax Playbook (`ai/`)

Copy-pasteable Python syntax extracted from `Projectx/agentic-ai-playbook/` and `AI/notes/` (`T1–T13`). Pairs 1-to-1 with the visual architecture guides in `repo1/ai_engineering/`.

| File | Topics (`AI/notes` T1–T13) | Pairs With (`repo1/ai_engineering/`) |
| :--- | :--- | :--- |
| [01_chunking_embeddings_and_vectors.md](01_chunking_embeddings_and_vectors.md) | `T1–T5`: Cleaning, PII masking, chunking, embeddings, cosine math, BM25 & RRF | `01`, `02` |
| [02_rag_patterns_and_citations.md](02_rag_patterns_and_citations.md) | `T7`: Naive, Advanced, Query-Transform, CRAG, Self-RAG, Adaptive, GraphRAG | `03`, `07` |
| [03_prompts_structured_outputs_and_tools.md](03_prompts_structured_outputs_and_tools.md) | `T6`: Gemini SDK roles, temp/top-p, Pydantic JSON, function calling | `03` |
| [04_agents_react_multiagent_and_mcp.md](04_agents_react_multiagent_and_mcp.md) | `T8`: ReAct loop, `max_steps`, tool registry, Plan-and-Solve, Supervisor, MCP | `04` |
| [05_memory_guardrails_caching_and_routing.md](05_memory_guardrails_caching_and_routing.md) | `T8, T12`: `sqlglot` AST guardrails, memory window, semantic cache, 429 retry | `05` |
| [06_serving_ollama_finetuning_and_evals.md](06_serving_ollama_finetuning_and_evals.md) | `T9–T11, T13`: Ollama CLI/API, FastAPI SSE, LoRA/QLoRA, RAG Triad evals | `06` |

**Related AI Syntax Already in `repo2/`**:
- Google GenAI SDK & BigQuery Vector Search: [`../gemini/`](../gemini/README.md)
- Databricks Foundation Models, LoRA & MLflow: [`../databricks/05_adb_rag_and_foundation_models.md`](../databricks/05_adb_rag_and_foundation_models.md)
- Azure SQL `VECTOR` & DiskANN: [`../azure_sql/03-ai-cicd-integration.md`](../azure_sql/03-ai-cicd-integration.md)
