# Azure Databricks Playbook: 05 Foundation Models, Embeddings & RAG
================================================================================

A comprehensive, production-grade reference guide for building enterprise Retrieval-Augmented 
Generation (RAG) pipelines in Azure Databricks. Covers Foundation Model Serving (OpenAI SDK client), 
document parsing (PyPDF), recursive character chunking, dense vector embeddings (BGE-large), 
in-memory vector indexing (Meta FAISS with cosine normalization), prompt engineering (Few-Shot & 
Chain-of-Thought), and MLflow GenAI experiment evaluation tracking.

---

### Section Index & Table of Contents

#### 1. Foundation Models & Environment Configuration (Section 14)
* **[14.1. Foundation Model Serving Client & Authentication](#141-foundation-model-client)**
* **[14.2. Runtime Environment & Library Dependencies](#142-environment-setup)**
* **[14.3. Document Ingestion via Unity Catalog Volumes](#143-document-ingestion)**
* **[14.4. Recursive Text Chunking Strategies](#144-recursive-text-chunking)**
* **[14.5. Dense Embeddings Generation (BGE-Large)](#145-embeddings-generation)**
* **[14.6. High-Performance Vector Indexing (FAISS)](#146-faiss-vector-indexing)**
* **[14.7. End-to-End RAG Query & Inference Pipeline](#147-end-to-end-rag-pipeline)**
* **[14.8. Enterprise Prompt Engineering (Few-Shot & CoT)](#148-prompt-engineering-patterns)**
* **[14.9. MLflow GenAI Experiment Tracking & Latency Telemetry](#149-mlflow-experiment-tracking)**
* **[14.10. Production RAG Architecture Checklist & Takeaways](#1410-rag-takeaways)**

---

## 1. Foundation Models & Environment Configuration (Section 14)

### 14.1. Foundation Model Serving Client & Authentication

#### Concept & Architecture
Databricks Foundation Model Serving provides fully managed, pay-per-token API endpoints hosting 
open-source LLMs (e.g., DBRX, LLaMA-3, Mixtral) and embedding models. These endpoints adhere to the 
standard OpenAI REST specification, enabling the standard `openai` Python SDK to communicate 
directly with Databricks without vendor lock-in.

#### Production Python Syntax
```python
import os
from openai import OpenAI

# 1. Retrieve workspace endpoint URL and session token dynamically
workspace_url = spark.conf.get("spark.databricks.workspaceUrl")
token = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()

# 2. Configure OpenAI client targeting Databricks Foundation Model Serving
client = OpenAI(
    api_key=token,
    base_url=f"https://{workspace_url}/serving-endpoints"
)

# 3. Test connectivity against managed endpoint
response = client.chat.completions.create(
    model="databricks-meta-llama-3-1-70b-instruct",
    messages=[
        {"role": "system", "content": "You are an enterprise data engineering assistant."},
        {"role": "user", "content": "Explain Delta Lake Liquid Clustering in one concise sentence."}
    ],
    max_tokens=100,
    temperature=0.1
)

print("Model Response:", response.choices[0].message.content)
```

#### Production Decision Rules
* **No Hardcoded Tokens:** Never paste Personal Access Tokens (PAT) into notebook code; extract 
  tokens via runtime context or secret scopes (`dbutils.secrets.get()`).
* **Private Network Egress:** Model queries never leave the enterprise cloud boundary, ensuring 
  compliance with GDPR, HIPAA, and corporate data privacy standards.

---

### 14.2. Runtime Environment & Library Dependencies

#### Concept & Dynamic Installation
GenAI workloads require specialized vector search and parsing libraries. On standard Databricks 
Runtime (DBR), dependencies are installed into the active Python session using `%pip`.

#### Production Setup Syntax
```python
# Install core GenAI dependencies into notebook session
%pip install -q langchain==0.2.14 langchain-community==0.2.12 langchain-text-splitters==0.2.2 faiss-cpu==1.8.0 pypdf==4.3.1 openai==1.40.0 mlflow==2.15.1

# Restart Python kernel to refresh site-packages without clearing variables
dbutils.library.restartPython()
```

---

### 14.3. Document Ingestion via Unity Catalog Volumes

#### Concept & Storage Pattern
Unstructured enterprise files (PDF reports, technical manuals, architectural specifications) are 
stored in Unity Catalog Volumes. Volumes provide POSIX-compliant paths accessible directly via 
standard operating system file loaders.

#### Production Python Syntax
```python
from langchain_community.document_loaders import PyPDFLoader

# POSIX volume path pointing to enterprise documents
pdf_volume_path = "/Volumes/catalog_prod/raw_documents/manuals/architecture_guide.pdf"

# Load document pages into structured LangChain Document objects
loader = PyPDFLoader(pdf_volume_path)
raw_documents = loader.load()

print(f"Total pages successfully loaded: {len(raw_documents)}")
print(f"Page 1 Character Count: {len(raw_documents[0].page_content)}")
print(f"Page 1 Metadata: {raw_documents[0].metadata}")
```

---

### 14.4. Recursive Text Chunking Strategies

#### Mechanics & Context Retention
LLM context windows and embedding models perform best when documents are broken into dense, 
semantically cohesive segments. `RecursiveCharacterTextSplitter` attempts splits in order:
paragraphs (`\n\n`), newlines (`\n`), spaces (` `), and characters.

#### Production Python Syntax
```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Configure chunking with contextual boundary overlap
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,       # Target tokens/characters per segment
    chunk_overlap=50,     # Preserves context across chunk boundaries
    separators=["\n\n", "\n", ". ", " ", ""]
)

split_chunks = text_splitter.split_documents(raw_documents)
print(f"Document split into {len(split_chunks)} semantic chunks.")
```

#### Sizing Guidelines
| Content Type | Target Chunk Size | Recommended Overlap | Rationale |
| :--- | :--- | :--- | :--- |
| **Technical Manuals / DDL** | 300–500 chars | 50 chars | High precision; avoids mixing disparate technical steps |
| **Narrative / FAQ / Policies** | 800–1200 chars | 100–150 chars | Broad context needed to capture multi-sentence reasoning |
| **Source Code / SQL Scripts** | 500–800 chars | 80 chars | Preserves complete function bodies and CTE structures |

---

### 14.5. Dense Embeddings Generation (BGE-Large)

#### Mechanics & Semantic Projection
Embeddings convert text chunks into high-dimensional numerical vectors (1024 dimensions for 
BGE-Large). Chunks with similar semantic meaning cluster closely in vector space.

#### Production Python Syntax
```python
import numpy as np

def generate_embeddings(client, texts, model="databricks-bge-large-en"):
    """Generates dense vector embeddings using Databricks Model Serving."""
    response = client.embeddings.create(
        input=texts,
        model=model
    )
    # Extract floating-point vector arrays
    return np.array([item.embedding for item in response.data], dtype=np.float32)

# Generate embeddings for document chunks
chunk_texts = [doc.page_content for doc in split_chunks]
chunk_embeddings = generate_embeddings(client, chunk_texts)

print(f"Generated embeddings shape: {chunk_embeddings.shape}")  # (N_chunks, 1024)
```

---

### 14.6. High-Performance Vector Indexing (FAISS)

#### Mechanics & Cosine Inner-Product Equivalence
Meta FAISS (`IndexFlatIP`) computes fast inner-product (dot product) vector comparisons. 
By **normalizing all vectors to unit length (L2 norm = 1.0)** prior to insertion, the inner 
product becomes mathematically identical to **Cosine Similarity**:
$$\cos(\theta) = \frac{u \cdot v}{\|u\| \|v\|} = u \cdot v \quad (\text{when } \|u\| = \|v\| = 1)$$

#### Production Python Syntax
```python
import faiss

# 1. Normalize chunk vectors to unit L2 length
faiss.normalize_L2(chunk_embeddings)

# 2. Build in-memory Inner Product index (dimension = 1024)
embedding_dim = chunk_embeddings.shape[1]
index = faiss.IndexFlatIP(embedding_dim)
index.add(chunk_embeddings)

print(f"FAISS index built successfully containing {index.ntotal} vectors.")
```

---

### 14.7. End-to-End RAG Query & Inference Pipeline

#### Complete Retrieval & Generation Architecture
1. Ingest user query string.
2. Generate 1024-d query embedding vector via Foundation Model Serving.
3. Normalize query vector and query FAISS index for top-$k$ most similar chunks.
4. Construct grounded prompt injecting retrieved context into LLM system prompt.
5. Generate grounded response.

#### Production Python Implementation
```python
def answer_rag_query(query, client, index, chunks, top_k=3):
    # Step 1: Embed and normalize incoming query
    query_vector = generate_embeddings(client, [query])
    faiss.normalize_L2(query_vector)

    # Step 2: Semantic vector search for nearest chunks
    scores, indices = index.search(query_vector, top_k)
    retrieved_contexts = [chunks[i].page_content for i in indices[0]]
    combined_context = "\n\n---\n\n".join(retrieved_contexts)

    # Step 3: Grounded prompt template
    prompt_messages = [
        {
            "role": "system",
            "content": (
                "You are an enterprise technical expert. Answer the question using ONLY the "
                "provided context below. If the answer cannot be deduced from the context, "
                "reply: 'I do not have sufficient information in the knowledge base.'\n\n"
                f"CONTEXT:\n{combined_context}"
            )
        },
        {"role": "user", "content": query}
    ]

    # Step 4: Synthesize grounded response
    completion = client.chat.completions.create(
        model="databricks-meta-llama-3-1-70b-instruct",
        messages=prompt_messages,
        temperature=0.0
    )
    return completion.choices[0].message.content, scores[0]

# Execute query
answer, similarity_scores = answer_rag_query("What is the primary benefit of Liquid Clustering?", client, index, split_chunks)
print("Answer:\n", answer)
```

---

### 14.8. Enterprise Prompt Engineering (Few-Shot & CoT)

#### Few-Shot Prompting for Strict JSON Output
When downstream pipelines parse LLM output programmatically, zero-shot prompts often return extra prose or inconsistent keys. Providing 2–3 concrete input/output examples directly in the system prompt anchors the model to the exact JSON schema and field types you expect.
```python
few_shot_system_prompt = """You are a metadata extraction engine. Extract technical concepts into strict JSON.
Schema: {"technology": string, "category": string, "production_ready": boolean}

Example 1:
User: "We use Delta Lake for our lakehouse storage."
Assistant: {"technology": "Delta Lake", "category": "Storage", "production_ready": true}

Example 2:
User: "We are experimenting with DuckDB on worker nodes."
Assistant: {"technology": "DuckDB", "category": "Embedded Engine", "production_ready": false}
"""
```

#### Chain-of-Thought (CoT) Prompting
For complex diagnostic or architectural tasks, asking an LLM to jump straight to an answer increases reasoning errors. Breaking the system prompt into explicit step-by-step instructions forces the model to reason through intermediate facts before emitting its final recommendation.
```python
cot_system_prompt = """You are a senior data architect. When diagnosing a performance bottleneck:
1. First, think step-by-step through the Catalyst execution phases (Analysis, Logical, Physical).
2. Second, identify whether the issue is I/O-bound, shuffle-bound, or compute-bound.
3. Third, output your recommended remediation command inside a markdown code block.
"""
```

---

### 14.9. MLflow GenAI Experiment Tracking & Latency Telemetry

#### Telemetry & Evaluation Logging
Comparing RAG experiments by eyeball fails once you start tuning chunk sizes, embedding models, and `top_k` values together. Logging hyperparameters alongside latency and similarity scores in MLflow gives you a reproducible experiment ledger to pick the best-performing configuration before deployment.

#### Production Python Syntax
```python
import mlflow
import time

mlflow.set_experiment("/Shared/RAG_Architecture_Evaluations")

with mlflow.start_run(run_name="bge_large_llama3_70b_top3"):
    start_time = time.time()
    
    # Log hyperparameters
    mlflow.log_params({
        "embedding_model": "databricks-bge-large-en",
        "llm_model": "databricks-meta-llama-3-1-70b-instruct",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "top_k": 3,
        "temperature": 0.0
    })
    
    # Run test evaluation
    answer, scores = answer_rag_query("What is Liquid Clustering?", client, index, split_chunks, top_k=3)
    duration = time.time() - start_time
    
    # Log performance metrics
    mlflow.log_metrics({
        "latency_seconds": duration,
        "top1_similarity_score": float(scores[0]),
        "mean_similarity_score": float(np.mean(scores))
    })
    print(f"Evaluation logged to MLflow run: {mlflow.active_run().info.run_id} ({duration:.2f}s)")
```

---

### 14.10. Production RAG Architecture Checklist & Takeaways

* **Zero-Temperature Generation:** Set `temperature=0.0` for technical document Q&A to eliminate 
  stochastic hallucinations.
* **Normalize Before Search:** Always call `faiss.normalize_L2()` prior to inner-product vector search.
* **Context Guardrails:** Explicitly instruct the model to state ignorance when retrieved context 
  does not contain sufficient evidence.
