# 🚀 Modern Data Engineering: SQL, Python, Databricks & Microsoft Fabric Playbook

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://github.com/cser97/repo1/tree/main/python)
[![SQL](https://img.shields.io/badge/SQL-ANSI%20%7C%20DuckDB-yellow.svg)](https://github.com/cser97/repo1/tree/main/sql)
[![Gemini](https://img.shields.io/badge/Google%20GenAI-Gemini%20%7C%20Vertex%20AI-4285F4.svg)](gemini/01_gemini_core_sdk_syntax.md)
[![License](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

An enterprise-grade, 100% comprehensive **Production Code Syntax & Quick Revision Guide** 
specifically authored for rapid technical lookup, interview preparation, and production-ready, 
copy-pasteable syntaxes across modern data platforms. Every guide is presented in clean, 
lightweight Markdown (`.md`) format—designed for zero-friction reading, architectural study, and 
immediate syntax reference without requiring live cloud compute or interactive kernel runtimes:

* **Master SQL Syntax**: Moved to [`repo1/sql/`](https://github.com/cser97/repo1/tree/main/sql).
* **Python for Data Engineering Syntax**: Moved to [`repo1/python/`](https://github.com/cser97/repo1/tree/main/python).
* **Azure Databricks (ADB) Syntax**: Moved into inline collapsible drill-downs inside [`repo1/azure/databricks/`](https://github.com/cser97/repo1/tree/main/azure/databricks).
* **Microsoft Fabric Syntax**: Moved into inline collapsible drill-downs inside [`repo1/azure/fabric/`](https://github.com/cser97/repo1/tree/main/azure/fabric).
* **Gemini & GenAI Syntax**: Multi-constraint prompts, multimodal vision, structured JSON schemas, 
  function calling tools, and BigQuery vector search SQL.

```mermaid
flowchart TD
    subgraph Track5["🤖 Gemini & GenAI Track"]
        G1["01: Core SDK & Prompts"] --> G2["02: Multimodal & Tools"]
        G2 --> G3["03: Structured JSON & SFT"]
        G3 --> G4["04: Chat & Cloud Run"]
        G4 --> G5["05: BigQuery Vector Search"]
        G5 --> G6["06: Google ADK, MCP & A2A"]
    end
```

---

## 📁 Repository Structure

```
repo2/
├── agents/
│   ├── README.md                                  # 🤖 AI Agents Overview, Core Components & Design Guide
│   └── 1.adb_agent.md                             # 🧱 Azure Databricks AI Agent Example Workflow
│
├── gemini/
│   ├── 01_gemini_core_sdk_syntax.md               # 🤖 Guide 1: Dual Auth, Streaming, Zero/Few-Shot, Hyperparams
│   ├── 02_gemini_multimodal_and_tools_syntax.md   # 🤖 Guide 2: Vision Analysis, Grounding, Code Execution
│   ├── 03_gemini_structured_outputs_and_json_syntax.md # 🤖 Guide 3: Pydantic Schemas, Enums, Function Calling
│   ├── 04_gemini_chat_and_streaming_apps_syntax.md     # 🤖 Guide 4: Stateful Chat, Streamlit Streaming, Docker
│   ├── 05_bigquery_vector_search_and_ml_syntax.md # 🤖 Guide 5: Object Tables, Embeddings, VECTOR_SEARCH
│   ├── 06_google_adk_mcp_and_a2a_guide.md         # 🤖 Guide 6: Google ADK, MCP & A2A Protocols
│   ├── GCP_PORTAL_HANDS_ON_PROCEDURES.md          # 📋 Complete GCP Web Console Guide (APIs, IAM, BigQuery)
│   ├── gcp_foundations_qna.md                     # ❓ GCP Foundations Q&A
│   ├── README.md                                  # 📖 Track Architecture & Getting Started Guide
│   └── archive/                                   # Raw .ipynb archive
│
├── devops/
│   ├── example1/adf-devops-cicd/                  # Azure Data Factory ADLS Gen2 → Azure SQL CI/CD starter (visual guides in repo1)
│   └── example2/adb-agent-starter/                # Azure Databricks Agent starter (DAB, pytest, Copilot guardrails)
│
├── voice_companion_agent/
│   ├── README.md                                  # 🎙️ Voice Companion Agent Guide
│   ├── launch_voice_session.bat                   # Windows launcher batch script
│   └── voice_session.ps1                          # PowerShell voice session script
│
├── .agents/
│   └── skills/
│       ├── mermaid-visual-learning/               # 📊 Mermaid Visual Learning Skill
│       └── shivam-svg-graphics/
│           └── SKILL.md                           # 🎨 SVG & Visual Diagram Reference Skill
├── .gitignore                                     # Clean git exclusions
└── README.md                                      # Master handbook documentation
```

---

## 🗄️ 1. Master SQL Curriculum (Moved to `repo1`)

All 4 SQL syntax guides now live in [`repo1/sql/`](https://github.com/cser97/repo1/tree/main/sql).

---

## 🐍 2. Python for Data Engineering Curriculum (Moved to `repo1`)

All 5 Python syntax guides now live in [`repo1/python/`](https://github.com/cser97/repo1/tree/main/python).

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
| **`06_google_adk_mcp_and_a2a_guide.md`** | **Google ADK, MCP & A2A** | Code-first ADK vs. Agentspace, MCP (tools) vs. A2A (`agent.json`), AgentOps evals, and current `google-genai` SDK. |

---

## 🧠 6. AI Engineering Code & Syntax Curriculum (Moved to `repo1`)

All 8 AI Engineering syntax guides now live inline inside collapsible drill-down sections in [`repo1/ai_engineering/`](https://github.com/cser97/repo1/tree/main/ai_engineering) (`01`–`07`).

---

## 🕹️ 7. AI Agents (`agents/`)

Conceptual overview and real-world agent workflow examples.

- [`agents/README.md`](agents/README.md) — AI Agents overview, core components, loop (`Plan -> Act -> Observe -> Correct`), and design principles.
- [`agents/1.adb_agent.md`](agents/1.adb_agent.md) — Azure Databricks AI Agent example workflow with VS Code, GitHub Copilot, and Azure DevOps.

---

## 🎙️ 8. Voice Companion Agent (`voice_companion_agent/`)

Windows launcher and PowerShell scripts for a voice companion session — see [`voice_companion_agent/README.md`](voice_companion_agent/README.md).

---

## 📄 License
This repository is open-sourced under the MIT License.
