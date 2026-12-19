# 🚀 Modern Data Engineering: SQL, Python, Databricks & Microsoft Fabric Playbook

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-ANSI%20%7C%20DuckDB-yellow.svg)](sql/01_ddl_dml_and_indexing.md)
[![Gemini](https://img.shields.io/badge/Google%20GenAI-Gemini%20%7C%20Vertex%20AI-4285F4.svg)](gemini/01_gemini_core_sdk_syntax.md)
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
* **Azure Databricks (ADB) Syntax**: Moved into inline collapsible drill-downs inside [`repo1/azure/databricks/`](https://github.com/cser97/repo1/tree/main/azure/databricks).
* **Microsoft Fabric Syntax**: Moved into inline collapsible drill-downs inside [`repo1/azure/fabric/`](https://github.com/cser97/repo1/tree/main/azure/fabric).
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

    subgraph Track5["🤖 Gemini & GenAI Track"]
        G1["01: Core SDK & Prompts"] --> G2["02: Multimodal & Tools"]
        G2 --> G3["03: Structured JSON & SFT"]
        G3 --> G4["04: Chat & Cloud Run"]
        G4 --> G5["05: BigQuery Vector Search"]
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

## 🔷 3. Microsoft Fabric Production Curriculum (Moved to `repo1`)

All Microsoft Fabric syntax guides now live inline inside collapsible drill-down sections in [`repo1/azure/fabric/`](https://github.com/cser97/repo1/tree/main/azure/fabric) (`04`, `06`–`09`).

---

## 🧱 4. Azure Databricks (ADB) Production Curriculum (Moved to `repo1`)

All 11 Azure Databricks syntax guides now live inline inside collapsible drill-down sections in [`repo1/azure/databricks/`](https://github.com/cser97/repo1/tree/main/azure/databricks) (`01`–`07`, `09`).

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

## 🧠 6. AI Engineering Code & Syntax Curriculum (Moved to `repo1`)

All 8 AI Engineering syntax guides now live inline inside collapsible drill-down sections in [`repo1/ai_engineering/`](https://github.com/cser97/repo1/tree/main/ai_engineering) (`01`–`07`).

---

## 📄 License
This repository is open-sourced under the MIT License.
