# Module 5: BigQuery AI/ML & Vector Search Master SQL Syntax
================================================================================

# Module 5: BigQuery AI/ML & Vector Search Master SQL Syntax
================================================================================
A comprehensive production SQL code syntax reference guide for data engineers
implementing Generative AI, Remote Vertex AI Models, Multimodal Embeddings,
and Vector Search natively inside Google BigQuery.

---
## 1. Cloud Resource Connection & IAM Delegation

BigQuery cannot invoke Vertex AI or read Cloud Storage without an authenticated bridge.
A **Cloud Resource Connection** generates a dedicated GCP Service Account that holds IAM permissions.

### 1.A. Create BigQuery External Cloud Resource Connection
Run in Cloud Shell or local gcloud CLI:

```python
# 1. Create External Cloud Connection
# bq mk --connection \
#     --location=us-central1 \
#     --project_id=my-gcp-project \
#     --connection_type=CLOUD_RESOURCE \
#     vector_conn
```

---

### 1.B. Mandatory IAM Roles for Connection Service Account
Grant Vertex AI User role at project level, and Storage Object Viewer on target buckets:

```python
# 1. Grant Vertex AI model invocation permission
# gcloud projects add-iam-policy-binding my-gcp-project \
#     --member="serviceAccount:bqcx-1234567890-abcd@gcp-sa-bigquery-condel.iam.gserviceaccount.com" \
#     --role="roles/aiplatform.user"

# 2. Grant read access to Cloud Storage buckets containing images/documents
# gcloud storage buckets add-iam-policy-binding gs://my-product-bucket \
#     --member="serviceAccount:bqcx-1234567890-abcd@gcp-sa-bigquery-condel.iam.gserviceaccount.com" \
#     --role="roles/storage.objectViewer"
```

---

### 1.C. Show and Inspect Connection Metadata

```python
# bq show --location=us-central1 --connection my-gcp-project.vector_conn
```

---

---
## 2. Object Tables Syntax (Unstructured Cloud Storage Access)

An **Object Table** is a read-only external table providing SQL query access to metadata of unstructured files
(images, audio, PDF) in Google Cloud Storage.

### 2.A. Create Object Table over Images or Documents (GCS)

```python
CREATE OR REPLACE EXTERNAL TABLE `my_project.my_dataset.product_images_object_table`
WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    object_metadata = 'SIMPLE',
    uris = ['gs://my-product-bucket/images/*.jpg', 'gs://my-product-bucket/images/*.png']
);
```

---

### 2.B. Standard Fixed Schema of Object Tables
Object Tables have a fixed metadata schema generated automatically by BigQuery:
- `uri`: Full Cloud Storage object path (`gs://...`).
- `generation`: GCS object generation timestamp identifier.
- `content_type`: MIME type (e.g., `image/jpeg`, `application/pdf`).
- `size`: Object size in bytes (`INT64`).
- `md5_hash`: MD5 checksum string for change detection.
- `updated`: Timestamp when object was last modified.

### 2.C. Querying Object Metadata & Filename Extraction

```python
SELECT 
    uri,
    content_type,
    size,
    -- Extract raw filename from full gs:// URI path:
    REGEXP_EXTRACT(uri, r'[^/]+$') AS filename,
    -- Extract product name by stripping file extension:
    SPLIT(REGEXP_EXTRACT(uri, r'[^/]+$'), '.')[OFFSET(0)] AS product_name,
    updated
FROM `my_project.my_dataset.product_images_object_table`
ORDER BY size DESC
LIMIT 10;
```

---

---
## 3. Remote Model Registration Syntax (`CREATE MODEL`)

BigQuery ML allows registering remote Vertex AI endpoints directly inside SQL.

### 3.A. Register Multimodal Embedding Model (`multimodalembedding@001`)

```python
CREATE OR REPLACE MODEL `my_project.my_dataset.multimodal_embedding_model`
REMOTE WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    ENDPOINT = 'multimodalembedding@001'
);
```

---

### 3.B. Register Text-Only Embedding Model (`text-embedding-005`)

```python
CREATE OR REPLACE MODEL `my_project.my_dataset.text_embedding_model`
REMOTE WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    ENDPOINT = 'text-embedding-005'
);
```

---

### 3.C. Register Remote Gemini Model for SQL Inference

```python
CREATE OR REPLACE MODEL `my_project.my_dataset.gemini_flash_model`
REMOTE WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    ENDPOINT = 'gemini-2.5-flash'
);
```

---

---
## 4. Batch Embedding Generation Syntax (`ML.GENERATE_EMBEDDING`)

Pass tables to `ML.GENERATE_EMBEDDING` to compute vectors at scale in parallel across BigQuery slots.

### 4.A. Generate Image Embeddings from Object Table

```python
CREATE OR REPLACE TABLE `my_project.my_dataset.product_image_embeddings` AS
SELECT 
    SPLIT(REGEXP_EXTRACT(uri, r'[^/]+$'), '.')[OFFSET(0)] AS product_name,
    uri,
    content_type,
    size,
    ml_generate_embedding_result AS image_embedding,
    ml_generate_embedding_status AS embedding_status
FROM ML.GENERATE_EMBEDDING(
    MODEL `my_project.my_dataset.multimodal_embedding_model`,
    TABLE `my_project.my_dataset.product_images_object_table`,
    STRUCT(TRUE AS flatten_json_output)
);
```

---

### 4.B. Generate Text Embeddings from Relational Table Column

```python
CREATE OR REPLACE TABLE `my_project.my_dataset.customer_reviews_embedded` AS
SELECT 
    review_id,
    review_text,
    ml_generate_embedding_result AS text_embedding
FROM ML.GENERATE_EMBEDDING(
    MODEL `my_project.my_dataset.text_embedding_model`,
    (SELECT review_id, review_text, review_text AS content FROM `my_project.my_dataset.customer_reviews`),
    STRUCT(TRUE AS flatten_json_output)
);
```

---

### 4.C. Generate Embeddings for Inline Dynamic Query String

```python
SELECT ml_generate_embedding_result AS search_vector
FROM ML.GENERATE_EMBEDDING(
    MODEL `my_project.my_dataset.multimodal_embedding_model`,
    (SELECT 'Waterproof hiking boots for men' AS content),
    STRUCT(TRUE AS flatten_json_output)
);
```

---

### 4.D. Inspecting Generated Embeddings & Vector Dimensions
Verify extracted columns and confirm vectors have exactly 1,408 dimensions:

```python
SELECT 
    product_name,
    uri,
    content_type,
    size,
    ARRAY_LENGTH(image_embedding) AS vector_dimensions,
    image_embedding
FROM `my_project.my_dataset.product_image_embeddings`
LIMIT 5;
```

---

---
## 5. Cross-Modal & Semantic Vector Search Syntax (`VECTOR_SEARCH`)

Compute distances between query vectors and stored vectors using matrix algebra in parallel.

### 5.A. Text-to-Image Cross-Modal Vector Search

```python
CREATE OR REPLACE TABLE `my_project.my_dataset.search_results` AS
SELECT 
    base.product_name,
    base.uri,
    distance
FROM VECTOR_SEARCH(
    -- 1. Base table containing pre-computed image embeddings
    TABLE `my_project.my_dataset.product_image_embeddings`,
    'image_embedding',
    
    -- 2. Query vector generated dynamically from user text
    (
        SELECT ml_generate_embedding_result AS query_embedding
        FROM ML.GENERATE_EMBEDDING(
            MODEL `my_project.my_dataset.multimodal_embedding_model`,
            (SELECT 'Men Sweaters' AS content),
            STRUCT(TRUE AS flatten_json_output)
        )
    ),
    
    -- 3. Search parameters
    top_k => 5,
    distance_type => 'COSINE'  -- Choices: 'COSINE', 'EUCLIDEAN', 'DOT_PRODUCT'
);
```

---

### 5.B. Text-to-Text Semantic Document Retrieval

```python
SELECT 
    base.review_id,
    base.review_text,
    distance
FROM VECTOR_SEARCH(
    TABLE `my_project.my_dataset.customer_reviews_embedded`,
    'text_embedding',
    (
        SELECT ml_generate_embedding_result AS query_embedding
        FROM ML.GENERATE_EMBEDDING(
            MODEL `my_project.my_dataset.text_embedding_model`,
            (SELECT 'Battery life dies too quickly' AS content),
            STRUCT(TRUE AS flatten_json_output)
        )
    ),
    top_k => 10,
    distance_type => 'COSINE'
)
ORDER BY distance ASC;
```

---

### 5.C. Vector Search with Post-Filtering & Distance Threshold
Filter results to only high-confidence semantic matches (e.g., Cosine Distance <= 0.35):

```python
SELECT 
    base.product_name,
    base.uri,
    distance
FROM VECTOR_SEARCH(
    TABLE `my_project.my_dataset.product_image_embeddings`,
    'image_embedding',
    (
        SELECT ml_generate_embedding_result AS query_embedding
        FROM ML.GENERATE_EMBEDDING(
            MODEL `my_project.my_dataset.multimodal_embedding_model`,
            (SELECT 'Red running sneakers' AS content),
            STRUCT(TRUE AS flatten_json_output)
        )
    ),
    top_k => 20,
    distance_type => 'COSINE',
    options => '{"fraction_lists_to_search": 0.05}'
)
WHERE distance <= 0.35
ORDER BY distance ASC;
```

---

---
## 6. BigQuery Gemini LLM Inference in SQL (`ML.GENERATE_TEXT`)

Invoke Gemini directly inside SQL queries across millions of rows without Python microservices.

### 6.A. Batch Sentiment Classification over Table Rows

```python
SELECT 
    review_id,
    review_text,
    ml_generate_text_llm_result AS sentiment_output
FROM ML.GENERATE_TEXT(
    MODEL `my_project.my_dataset.gemini_flash_model`,
    TABLE `my_project.my_dataset.customer_feedback`,
    STRUCT(
        0.0 AS temperature,
        20 AS max_output_tokens,
        'Classify the sentiment of the text as Positive, Neutral, or Negative. Output one word only:' AS prompt
    )
);
```

---

### 6.B. Structured JSON Extraction from Unstructured Text

```python
SELECT 
    ticket_id,
    ml_generate_text_llm_result AS parsed_json,
    JSON_EXTRACT_SCALAR(ml_generate_text_llm_result, '$.urgency') AS urgency,
    JSON_EXTRACT_SCALAR(ml_generate_text_llm_result, '$.issue_type') AS issue_type
FROM ML.GENERATE_TEXT(
    MODEL `my_project.my_dataset.gemini_flash_model`,
    TABLE `my_project.my_dataset.support_tickets`,
    STRUCT(
        0.1 AS temperature,
        150 AS max_output_tokens,
        'Extract {urgency: High|Low, issue_type: Billing|Technical|Other} as valid JSON:' AS prompt
    )
);
```

---

---
## 7. Production Vector Indexing & Acceleration (`CREATE VECTOR INDEX`)

Without an index, BigQuery performs a Brute-Force k-Nearest Neighbors (k-NN) scan of 100% of rows.
With an index, BigQuery uses Approximate Nearest Neighbor (ANN) algorithms for sub-second retrieval.

### 7.A. Create Inverted File Flat (IVF) Vector Index

```python
CREATE VECTOR INDEX IF NOT EXISTS product_image_ivf_idx
ON `my_project.my_dataset.product_image_embeddings`(image_embedding)
OPTIONS (
    index_type = 'IVF',
    distance_type = 'COSINE',
    ivf_options = '{"num_lists": 1000}'
);
```

---

### 7.B. Monitor Index Status via `INFORMATION_SCHEMA`
Vector indexing builds asynchronously in the background. Check if indexing is complete:

```python
SELECT 
    table_name,
    index_name,
    index_status,
    coverage_percentage
FROM `my_project.my_dataset.INFORMATION_SCHEMA.VECTOR_INDEXES`
WHERE table_name = 'product_image_embeddings';
```

---

---
## 8. Architectural Comparison: BigQuery vs. Databricks Vector Search

| Feature | Databricks Lakehouse | Google BigQuery |
| :--- | :--- | :--- |
| **Connection Security** | Unity Catalog Storage Credential | BigQuery Cloud Resource Connection (`vector_conn`) |
| **Unstructured Access** | Volume mounts (`/Volumes/...`) | Object Tables (`EXTERNAL TABLE ... OPTIONS(object_metadata='SIMPLE')`) |
| **Embedding Generation** | `ai_query('databricks-bge-large-en', col)` | `ML.GENERATE_EMBEDDING(MODEL, TABLE)` |
| **Vector Search Engine** | Databricks Vector Search Endpoints | BigQuery Native `VECTOR_SEARCH()` |
| **LLM Batch Prompting** | `ai_query('databricks-meta-llama-3-70b-instruct', ...)` | `ML.GENERATE_TEXT(MODEL, TABLE, STRUCT(...))` |
