# 🚀 Modern Data Engineering: SQL, Python, Databricks & Microsoft Fabric Playbook

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-ANSI%20%7C%20DuckDB-yellow.svg)](sql/01_ddl_dml_and_indexing.md)
[![Databricks](https://img.shields.io/badge/Azure%20Databricks-Unity%20Catalog%20%7C%20Delta-orange.svg)](databricks/01_adb_unity_catalog_and_ingestion.md)
[![Fabric](https://img.shields.io/badge/Microsoft%20Fabric-Delta%20Lake%20%7C%20PySpark-0078D4.svg)](fabric/01_fabric_ddl_and_ingestion.md)
[![Gemini](https://img.shields.io/badge/Google%20GenAI-Gemini%20%7C%20Vertex%20AI-4285F4.svg)](gemini/01_gemini_core_sdk_syntax.md)
[![Azure SQL](https://img.shields.io/badge/Azure%20SQL-T--SQL%20%7C%20Vector%20AI-0078D4.svg)](azure_sql/01-core-t-sql.md)
[![License](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

An enterprise-grade, 100% comprehensive **Production Code Syntax & Quick Revision Guide** 
specifically authored for rapid technical lookup, interview preparation, and production-ready, 
copy-pasteable syntaxes across modern data platforms. Every guide is presented in clean, 
lightweight Markdown (`.md`) format—designed for zero-friction reading, architectural study, and 
immediate syntax reference without requiring live cloud compute or interactive kernel runtimes:

* **Master SQL Syntax**: Basic DDL/DML, 6 index types, DuckDB analytical patterns, `QUALIFY`, 
  `PIVOT`, and Lakehouse `MERGE INTO`.
* **Python for Data Engineering Syntax**: Generators, regex sanitization, context managers, 
  vectorized Pandas pipelines, PySpark MLlib features, and distributed NLP.
* **Azure Databricks (ADB) Syntax**: Unity Catalog 3-level DDL, Auto Loader, Liquid Clustering, 
  AQE tuning, Lakeflow SDP/DLT, RAG indexing, PEFT/LoRA fine-tuning, and Multi-Agent serving.
* **Microsoft Fabric Syntax**: Liquid Clustering, SCD Type 1 & 2 historical MERGE, CDC streams, 
  V-Order optimization, `mssparkutils`, and OneLake high concurrency.
* **Gemini & GenAI Syntax**: Multi-constraint prompts, multimodal vision, structured JSON schemas, 
  function calling tools, and BigQuery vector search SQL.

```mermaid
flowchart TD
    subgraph Track1["🗄️ Master SQL Track"]
        S1["01: DDL & 6 Index Types"] --> S2["02: DQL, Joins & Aggs"]
        S2 --> S3["03: Window Functions & CTEs"]
        S3 --> S4["04: DuckDB & Lakehouse SQL"]
    end

    subgraph Track2["🐍 Python for Data Engineering Track"]
        P1["01: Types & Comprehensions"] --> P2["02: Loops, Args & Exceptions"]
        P2 --> P3["03: Concurrency, IO & Regex"]
        P3 --> P4["04: Vectorized Pandas Pipelines"]
        P4 --> P5["05: NLP & Text Processing"]
    end

    subgraph Track3["🔷 Microsoft Fabric & Delta Lake Track"]
        F1["01: Liquid Clustering & Ingestion"] --> F2["02: SCD Type 2 & CDC Streams"]
        F2 --> F3["03: V-Order, Vacuum & RLS/DDM"]
        F3 --> F4["04: mssparkutils & Concurrency"]
        F4 --> F5["05: Semantic Link & OneLake"]
    end

    subgraph Track4["🧱 Azure Databricks (ADB) Track"]
        D1["01: Unity Catalog & Auto Loader"] --> D2["02: Complex Types & SCD"]
        D2 --> D3["03: Layout, AQE & Streaming"]
        D3 --> D4["04: Lakeflow SDP & DABs"]
        D4 --> D5["05: Foundation Models & RAG"]
        D5 --> D6["06: Transformers & LoRA"]
        D6 --> D7["07: Multi-Agent & Serving"]
        D7 --> D8["08: Production Systems"]
    end

    subgraph Track5["🤖 Gemini & GenAI Track"]
        G1["01: Core SDK & Prompts"] --> G2["02: Multimodal & Tools"]
        G2 --> G3["03: Structured JSON & SFT"]
        G3 --> G4["04: Chat & Cloud Run"]
        G4 --> G5["05: BigQuery Vector Search"]
    end

    subgraph Track6["☁️ Azure SQL & T-SQL AI Track"]
        A1["01: Core T-SQL & Tables"] --> A2["02: Security & Performance"]
        A2 --> A3["03: Vector AI, DiskANN & CI/CD"]
    end
    subgraph Track7["🧠 AI Engineering Syntax Track"]
        AI1["01: Ingestion & Chunking"] --> AI2["02: Embeddings & Vector Indexes"]
        AI2 --> AI3["03: Hybrid Search"]
        AI3 --> AI4["04: Prompts, JSON & Tools"]
        AI4 --> AI5["05: RAG Patterns & Citations"]
        AI5 --> AI6["06: Agents & MCP"]
        AI6 --> AI7["07: Memory & Guardrails"]
        AI7 --> AI8["08: Serving, LoRA & Evals"]
    end
```

---

## 📁 Repository Structure

```
repo2/
├── sql/
│   ├── 01_ddl_dml_and_indexing.md                 # 🗄️ Guide 1: DDL, Constraints, 6 Indexes, DML & Upsert
│   ├── 02_queries_joins_aggregations.md           # 🗄️ Guide 2: DQL, Operators, Math/Date, Joins & Sets
│   ├── 03_subqueries_ctes_window_functions.md     # 🗄️ Guide 3: Subqueries, Chained CTEs, Windows, TCL
│   ├── 04_lakehouse_duckdb_patterns.md            # 🗄️ Guide 4: Query Plans, DuckDB, QUALIFY, MERGE INTO
│   └── archive/                                   # Raw .ipynb archive
│
├── python/
│   ├── 01_core_syntax_and_structures.md           # 🐍 Guide 1: Types, Walrus, Collections, Comprehensions
│   ├── 02_control_flow_and_functions.md           # 🐍 Guide 2: Loops, *args/**kwargs, Lambdas, Exceptions
│   ├── 03_io_concurrency_and_regex.md             # 🐍 Guide 3: Context Managers, Threads, Pathlib, Regex
│   ├── 04_pandas_for_data_engineering.md          # 🐍 Guide 4: Ingestion, Missing Data, Typing, Joins
│   ├── 05_nlp_and_text_processing.md              # 🐍 Guide 5: Distributed NLP, Arrow UDFs, HF & ROUGE
│   └── archive/                                   # Raw .ipynb archive
│
├── fabric/
│   ├── 01_fabric_ddl_and_ingestion.md             # 🔷 Guide 1: Liquid Clustering, Constraints, Auto Loader
│   ├── 02_fabric_transformations_scd_and_cdc.md   # 🔷 Guide 2: CTEs, Quarantining, SCD Type 1 & 2, CDC
│   ├── 03_fabric_delta_tuning_and_governance.md   # 🔷 Guide 3: Explain Plans, Time Travel, V-Order, RLS
│   ├── 04_fabric_runtime_orchestration_and_utilities.md # 🔷 Guide 4: %%configure, mssparkutils, High Concurrency
│   ├── 05_fabric_semantic_link_onelake_and_realtime.md  # 🔷 Guide 5: Semantic Link, Shortcuts & Sizing
│   ├── fabric_production_code_syntax.md           # 📋 Master Microsoft Fabric Production Code Syntax Reference
│   └── archive/                                   # Raw .ipynb archive
│
├── databricks/
│   ├── 01_adb_unity_catalog_and_ingestion.md      # 🧱 Guide 1: Unity Catalog, Auto Loader, Corrupt Records
│   ├── 02_adb_transformations_complex_types_and_scd.md # 🧱 Guide 2: Complex Types, Deduplication, SCD-1 & 2, CDF
│   ├── 03_adb_performance_tuning_and_optimization.md   # 🧱 Guide 3: Liquid Clustering, AQE, Photon, Streaming
│   ├── 04_adb_lakeflow_sdp_and_devops.md          # 🧱 Guide 4: Lakeflow SDP, Expectations, DABs databricks.yml
│   ├── 05_adb_rag_and_foundation_models.md        # 🧱 Guide 5: Foundation Models, FAISS Indexing & RAG
│   ├── 06_adb_transformers_and_lora_finetuning.md # 🧱 Guide 6: HF Pipelines, PyTorch & LoRA Fine-Tuning
│   ├── 07_adb_multiagent_and_model_serving.md     # 🧱 Guide 7: Multi-Agent ReAct, Tool Calling & MLflow Serving
│   ├── 08_adb_enterprise_production_systems.md    # 🧱 Guide 8: Synapse Views, BCDR, BizDART, AutoHeal & Celonis
│   ├── 09_adb_mlops_feature_store_and_governance.md # 🧱 Guide 9: Feature Store, Delta Time Travel, Drift & AI Governance
│   ├── pyspark_adb_notes.md                       # 📋 Core PySpark & Databricks Concept Notes
│   ├── databricks_production_code_syntax.md       # 📋 Master Azure Databricks Production Code Syntax Reference
│   └── archive/                                   # Raw .ipynb archive
│
├── gemini/
│   ├── 01_gemini_core_sdk_syntax.md               # 🤖 Guide 1: Dual Auth, Streaming, Zero/Few-Shot, Hyperparams
│   ├── 02_gemini_multimodal_and_tools_syntax.md   # 🤖 Guide 2: Vision Analysis, Grounding, Code Execution
│   ├── 03_gemini_structured_outputs_and_json_syntax.md # 🤖 Guide 3: Pydantic Schemas, Enums, Function Calling
│   ├── 04_gemini_chat_and_streaming_apps_syntax.md     # 🤖 Guide 4: Stateful Chat, Streamlit Streaming, Docker
│   ├── 05_bigquery_vector_search_and_ml_syntax.md # 🤖 Guide 5: Object Tables, Embeddings, VECTOR_SEARCH
│   ├── GCP_PORTAL_HANDS_ON_PROCEDURES.md          # 📋 Complete GCP Web Console Guide (APIs, IAM, BigQuery)
│   ├── gcp_foundations_qna.md                     # ❓ GCP Foundations Q&A
│   ├── README.md                                  # 📖 Track Architecture & Getting Started Guide
│   └── archive/                                   # Raw .ipynb archive
│
├── azure_sql/
│   ├── 01-core-t-sql.md                           # ☁️ Guide 1: Temporal, Ledger, Graph, JSON & T-SQL
│   ├── 02-security-performance.md                 # ☁️ Guide 2: RLS/DDM, Parameter Sniffing, Columnstore
│   └── 03-ai-cicd-integration.md                  # ☁️ Guide 3: VECTOR, DiskANN, Hybrid Search & CI/CD
│
├── ai/
│   ├── 01_ingestion_and_chunking.md               # 🧠 Guide 1: Cleaning, PII, Tokens & Chunking
│   ├── 02_embeddings_and_vector_indexes.md        # 🧠 Guide 2: Gemini Embeddings, Cosine, FAISS & Chroma
│   ├── 03_hybrid_search.md                        # 🧠 Guide 3: BM25, Dense Search & RRF
│   ├── 04_prompts_structured_outputs_and_tools.md # 🧠 Guide 4: Gemini Roles, Pydantic JSON & Tool Calling
│   ├── 05_rag_patterns_and_citations.md           # 🧠 Guide 5: Naive, Advanced, CRAG, Self-RAG, Adaptive & GraphRAG
│   ├── 06_agents_react_multiagent_and_mcp.md      # 🧠 Guide 6: ReAct Loop, Supervisor Handoffs & FastMCP
│   ├── 07_memory_guardrails_caching_and_routing.md # 🧠 Guide 7: sqlglot AST Guardrails, Memory, Cache & 429 Retry
│   ├── 08_serving_ollama_finetuning_and_evals.md  # 🧠 Guide 8: Ollama, FastAPI SSE, LoRA/QLoRA & RAG Triad
│   └── README.md                                  # 📖 AI Syntax Index (pairs 1:1 with repo1/ai_engineering/)
│
├── devops/
│   └── example1/adf-devops-cicd/                  # Azure Data Factory ADLS Gen2 → Azure SQL CI/CD starter (visual guides in repo1)
│
├── .agents/
│   └── skills/
│       └── shivam-svg-graphics/
│           └── SKILL.md                           # 🎨 SVG & Visual Diagram Reference Skill
├── .gitignore                                     # Clean git exclusions
└── README.md                                      # Master handbook documentation
```

---

## 🗄️ 1. Master SQL Curriculum (`sql/`)

A complete, self-contained SQL curriculum utilizing Python's built-in **in-memory SQLite** engine and 
high-performance **DuckDB** for analytical warehouse patterns.

| Notebook | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_ddl_dml_and_indexing.md`** | **DDL, Constraints & Indexes** | `CREATE TABLE`, `PRIMARY KEY`, `NOT NULL`, `CHECK`, Foreign Keys, Generated Columns, 6 Index Types, and Upsert (`ON CONFLICT`). |
| **`02_queries_joins_aggregations.md`** | **DQL, Aggregations & Joins** | `SELECT`, `DISTINCT`, Pattern Matching, `COALESCE`, date arithmetic, `GROUP BY`, `HAVING`, Joins, and Set Operations (`UNION`, `EXCEPT`). |
| **`03_subqueries_ctes_window_functions.md`** | **Subqueries, CTEs & Windows** | Scalar/correlated subqueries, Chained CTEs, Recursive sequence generators, Windows (`ROW_NUMBER`, `RANK`, `LAG`, `LEAD`), and Transactions. |
| **`04_lakehouse_duckdb_patterns.md`** | **Lakehouse & DuckDB** | Query plans, `COUNT(DISTINCT)`, `QUALIFY`, `PIVOT`/`UNPIVOT`, `ROLLUP`, `LAST_VALUE` frame trap, and SCD-1 `MERGE INTO`. |

---

## 🐍 2. Python for Data Engineering Curriculum (`python/`)

Focuses on high-performance data ingestion, string parsing, concurrency,
Pandas pipelines, and distributed text engineering.

| Notebook | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_core_syntax_and_structures.md`** | **Syntax & Core Collections** | Primitive types, type casting, walrus operator (`:=`), NamedTuples, Dictionaries, Sets, and Comprehensions. |
| **`02_control_flow_and_functions.md`** | **Control Flow & Functions** | Loops, Structural Pattern Matching (`match / case`), `*args/**kwargs`, lambdas, type hints, and custom exceptions. |
| **`03_io_concurrency_and_regex.md`** | **I/O, Concurrency & Regex** | Context managers, `ThreadPoolExecutor`, `asyncio`, `pathlib.Path`, JSON serialization, and Advanced Regex (`re`). |
| **`04_pandas_for_data_engineering.md`** | **Pandas for DE Pipelines** | Ingestion, handling missing data, type coercion, vectorized `.str` ops, DateTime parsing, and relational merges. |
| **`05_nlp_and_text_processing.md`** | **Distributed NLP & Text Pipelines** | PySpark MLlib (`RegexTokenizer`, `StopWordsRemover`, `HashingTF`, `IDF`, `Word2Vec`), Arrow Pandas UDFs, and BLEU/ROUGE metrics. |

---

## 🔷 3. Microsoft Fabric Production Curriculum (`fabric/`)

Extracted directly from real-world enterprise engineering projects and production pipelines.

| Notebook | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_fabric_ddl_and_ingestion.md`** | **DDL, Clustering & Ingestion** | Liquid Clustering (`CLUSTER BY`), unenforced PK/FK hints, Warehouse `IDENTITY`, `COPY INTO`, Auto Loader stream-batch, and watermarking. |
| **`02_fabric_transformations_scd_and_cdc.md`** | **Transformations, SCD & CDC** | CTE aggregations, Windowed Deduplication, Dead-Letter Quarantining, SCD Type 1 & 2 Two-Step architecture, and Change Data Feed. |
| **`03_fabric_delta_tuning_and_governance.md`** | **Performance & Governance** | Execution Plan inspection (`explain(True)`), Time Travel, Disaster Recovery (`RESTORE TABLE`), V-Order optimization, and Row-Level Security (RLS). |
| **`04_fabric_runtime_orchestration_and_utilities.md`** | **mssparkutils & Orchestration** | Sizing via `%%configure`, runtime Spark tuning (AQE, skew join), ABFSS paths, OneLake fast copy (`fastcp`), and dynamic temp views. |
| **`05_fabric_semantic_link_onelake_and_realtime.md`** | **Semantic Link & OneLake Shortcuts** | Semantic Link (`sempy.fabric`), Best Practice Analyzer (BPA), Direct Lake cache warming (`sempy_labs`), OneLake shortcuts, and engine decision matrix. |

> 📋 **Comprehensive Quick Reference**:
> See [`fabric/fabric_production_code_syntax.md`](fabric/fabric_production_code_syntax.md)
> for the master Fabric production code syntax reference.

---

## 🧱 4. Azure Databricks (ADB) Production Curriculum (`databricks/`)

Extracted from real-world enterprise engineering projects covering
Unity Catalog, Lakeflow pipelines, foundation models, fine-tuning,
and production architectures.

| Notebook | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_adb_unity_catalog_and_ingestion.md`** | **SparkSession, dbutils & Ingestion** | SparkSession detection, `dbutils.fs`, `dbutils.widgets`, `dbutils.secrets`, explicit schemas, and 3-step Auto Loader. |
| **`02_adb_transformations_complex_types_and_scd.md`** | **Complex Types & Delta Upserts** | Nested structures (`explode`, `from_json`), schema evolution, Atomic SCD Type 1 `MERGE INTO`, Time Travel, and Change Data Feed. |
| **`03_adb_performance_tuning_and_optimization.md`** | **Layout, Tuning & Streaming** | Liquid Clustering, `explain(extended)`, Broadcast Hash Joins, Adaptive Query Execution (AQE), Photon, and Structured Streaming. |
| **`04_adb_lakeflow_sdp_and_devops.md`** | **Lakeflow (SDP) & DABs DevOps** | Spark Declarative Pipelines (`@dlt.table`, `@dlt.expect_or_drop`), Databricks Asset Bundles (`databricks.yml`), and Federation. |
| **`05_adb_rag_and_foundation_models.md`** | **Foundation Models & RAG** | Managed Model Serving (OpenAI SDK), PyPDF extraction, Recursive Chunking, BGE-Large dense embeddings, FAISS indexing, and MLflow. |
| **`06_adb_transformers_and_lora_finetuning.md`** | **Transformers & LoRA Fine-Tuning** | Hugging Face pipelines, PyTorch tensor inference, Zero-shot BART classification, PEFT/LoRA adapter rank decomposition, and Trainer API. |
| **`07_adb_multiagent_and_model_serving.md`** | **Multi-Agent Systems & Serving** | ReAct loops, tool execution safety, Unity Catalog functions, MLflow PyFunc packaging, and production endpoint serving. |
| **`08_adb_enterprise_production_systems.md`** | **Enterprise Production Architectures** | Synapse Serverless views over Delta, DBFS metadata tables, disaster recovery BCDR, BizDART testing, Celonis REST, and AutoHeal. |
| **`09_adb_mlops_feature_store_and_governance.md`** | **MLOps, Feature Store & Governance** | Feature Engineering pipelines (batch/stream), Delta time travel versioning, Vector Search sync, PSI drift detection, and AI audit logging. |

> 📋 **Comprehensive Quick References**:
> * [databricks_production_code_syntax.md](databricks/databricks_production_code_syntax.md)
>   (Master Syntax Reference)
> * [pyspark_adb_notes.md](databricks/pyspark_adb_notes.md)
>   (Core Architecture Notes)

---

## 🤖 5. Gemini & Generative AI Production Curriculum (`gemini/`)

Step-by-step guides covering Google GenAI SDK patterns, multimodal prompt engineering, and BigQuery vector search.

| Notebook | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_gemini_core_sdk_syntax.md`** | **Core SDK & Prompt Engineering** | Dual Authentication (AI Studio vs. Vertex AI), streaming token generation, Few-shot prompting, and hyperparameter tuning. |
| **`02_gemini_multimodal_and_tools_syntax.md`** | **Multimodal Vision & Tools** | Image, PDF & audio ingestion, real-time Google Search grounding tool, and Python code execution. |
| **`03_gemini_structured_outputs_and_json_syntax.md`** | **Structured Outputs & Functions** | Pydantic model response schemas, Domain Enums, entity extraction from dirty logs, and function calling tools. |
| **`04_gemini_chat_and_streaming_apps_syntax.md`** | **Chat Sessions & Cloud Run** | Multi-turn chat sessions, Streamlit reactive token streaming (`st.write_stream`), Docker containerization, and Cloud Run deployment. |
| **`05_bigquery_vector_search_and_ml_syntax.md`** | **BigQuery AI/ML & Vector Search** | Object Tables DDL, remote embedding models, batch embeddings, and cross-modal `VECTOR_SEARCH` SQL. |

---

## ☁️ 6. Azure SQL & T-SQL AI Curriculum (`azure_sql/`)

Covers Azure SQL Database & SQL Server T-SQL internals, security, performance tuning, `.dacpac` CI/CD, and native Vector/RAG workflows.

| Guide | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01-core-t-sql.md`** | **Core T-SQL & Table Types** | Temporal, Ledger, Graph, In-Memory & External tables, `IDENTITY` vs `SEQUENCE`, CTEs/Windows, and native JSON handling. |
| **`02-security-performance.md`** | **Security & Performance** | RLS, DDM, Always Encrypted, Least Privilege, Parameter Sniffing, Isolation Levels/Deadlocks, Columnstore, and Partitioning. |
| **`03-ai-cicd-integration.md`** | **Vector AI, RAG & CI/CD** | SDK-style SQL projects (`.dacpac`), Change Tracking vs CDC, `VECTOR` + DiskANN + Hybrid Search (RRF), `AI_GENERATE_CHUNKS`, `sp_invoke_external_rest_endpoint`, DAB & SQL MCP Server. |

---

## 🧠 7. AI Engineering Code & Syntax Curriculum (`ai/`)

Copy-pasteable syntax distilled from `Projectx/agentic-ai-playbook/` and `AI/notes/` (`T1–T13`), paired 1-to-1 with `repo1/ai_engineering/`. The sequence follows the implementation flow from document preparation through retrieval, RAG, and serving.

| Guide | Focus Area | Key Concepts Demonstrated |
| :--- | :--- | :--- |
| **`01_ingestion_and_chunking.md`** | **Ingestion & Chunking (`T1–T2`)** | Unicode cleaning, PII masking, `tiktoken`, and fixed/section chunking. |
| **`02_embeddings_and_vector_indexes.md`** | **Embeddings & Indexes (`T3–T4`)** | Gemini embeddings, cosine similarity, FAISS and Chroma vector indexes. |
| **`03_hybrid_search.md`** | **Lexical & Hybrid Search (`T5`)** | BM25 scoring, dense results, and Reciprocal Rank Fusion. |
| **`04_prompts_structured_outputs_and_tools.md`** | **Prompts & Structured JSON (`T6`)** | `google-genai` roles/hyperparameters, Pydantic `response_schema`, function calling & Few-Shot/CoT template. |
| **`05_rag_patterns_and_citations.md`** | **RAG Patterns (`T7`)** | Grounded context prompt, Query-Transform, CRAG, Self-RAG, Adaptive Router, lightweight GraphRAG & citation validation. |
| **`06_agents_react_multiagent_and_mcp.md`** | **Agents & MCP (`T8`)** | Tool registry, bounded ReAct loop (`max_steps`), Supervisor/Worker handoffs & minimal `FastMCP` server. |
| **`07_memory_guardrails_caching_and_routing.md`** | **Guardrails & Resilience (`T8, T12`)** | `sqlglot` read-only AST validator, sliding window memory, semantic cache, 429 backoff+jitter & model router. |
| **`08_serving_ollama_finetuning_and_evals.md`** | **Serving, LoRA & Evals (`T9–T11, T13`)** | Ollama CLI/HTTP, FastAPI SSE streaming, `PEFT`/QLoRA setup, RAG Triad metrics & Docker vLLM command. |

---

## 📄 License
This repository is open-sourced under the MIT License.
