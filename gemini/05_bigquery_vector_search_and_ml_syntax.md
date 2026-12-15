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
BigQuery needs a managed identity bridge before it can read GCS objects or call remote Vertex AI endpoints. Running `bq mk --connection` with `--connection_type=CLOUD_RESOURCE` provisions that bridge and auto-creates a dedicated service account inside GCP. Make sure the connection `--location` matches the dataset region (`us-central1`) or `CREATE MODEL` and Object Tables will fail with a location mismatch error.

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
A newly created Cloud Resource Connection has zero permissions by default, so any query calling Vertex AI or GCS will fail with `403 Access Denied`. Bind `roles/aiplatform.user` on the project so BigQuery can invoke embedding/LLM endpoints, and `roles/storage.objectViewer` on the specific bucket for read-only access to images or PDFs. Copy the exact `bqcx-...` service account email returned when creating or inspecting the connection.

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
Before granting IAM roles, you need the exact Google-managed service account email generated for your connection. `bq show --connection` prints the connection JSON including `cloudResource.serviceAccountId` and its region. Confirm the account email matches before running the IAM policy bindings in step 1.B.

```python
# bq show --location=us-central1 --connection my-gcp-project.vector_conn
```

---

---
## 2. Object Tables Syntax (Unstructured Cloud Storage Access)

An **Object Table** is a read-only external table providing SQL query access to metadata of unstructured files
(images, audio, PDF) in Google Cloud Storage.

### 2.A. Create Object Table over Images or Documents (GCS)
Scanning unstructured files directly from SQL normally forces you to build custom ingestion scripts that copy binaries or catalog file paths manually. Defining an `EXTERNAL TABLE` with `object_metadata = 'SIMPLE'` and wildcard `uris` creates a live read-only index over matching GCS files without duplicating the underlying bytes. BigQuery automatically surfaces each object's URI, size, MIME type, and update timestamp for downstream `ML.GENERATE_EMBEDDING` calls.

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
Object Tables expose full `gs://` URIs, but downstream joins and product catalogs almost always need the bare filename or product ID without the folder path and file extension. `REGEXP_EXTRACT(uri, r'[^/]+$')` isolates everything after the final slash, and `SPLIT(..., '.')[OFFSET(0)]` strips the extension cleanly in SQL. Ordering by `size DESC` is also a quick hygiene check to spot oversized images before sending them to embedding models.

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
To search product images using plain English queries, both images and text must be mapped into the exact same vector space. Registering `multimodalembedding@001` as a remote BigQuery model via `REMOTE WITH CONNECTION` exposes Vertex AI's shared multimodal space directly inside SQL. Once registered, `ML.GENERATE_EMBEDDING` produces 1,408-dimension vectors whether you feed it an Object Table of images or a string of search text.

```python
CREATE OR REPLACE MODEL `my_project.my_dataset.multimodal_embedding_model`
REMOTE WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    ENDPOINT = 'multimodalembedding@001'
);
```

---

### 3.B. Register Text-Only Embedding Model (`text-embedding-005`)
When indexing pure text such as reviews, tickets, or documentation, a dedicated text embedding model is cheaper and sharper for semantic nuance than a multimodal model. Registering `text-embedding-005` binds that Vertex AI endpoint to a reusable BigQuery model object inside your dataset. Never mix vectors generated by `text-embedding-005` and `multimodalembedding@001` in the same `VECTOR_SEARCH` comparison—their dimensions and spaces are incompatible.

```python
CREATE OR REPLACE MODEL `my_project.my_dataset.text_embedding_model`
REMOTE WITH CONNECTION `my_project.us-central1.vector_conn`
OPTIONS (
    ENDPOINT = 'text-embedding-005'
);
```

---

### 3.C. Register Remote Gemini Model for SQL Inference
Exporting millions of warehouse rows to Python microservices just to run classification or extraction adds network overhead and orchestration glue. Registering `gemini-2.5-flash` as a remote model lets you invoke Gemini directly from SQL with `ML.GENERATE_TEXT`, reusing the same Cloud Resource Connection for auth. Keep an eye on Vertex AI quota limits and billing since every table row in a query triggers a model inference call.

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
Pre-computing image vectors once and persisting them to a native BigQuery table avoids expensive re-embedding on every user search. `ML.GENERATE_EMBEDDING` iterates across the Object Table in parallel and writes each vector to `ml_generate_embedding_result` when `flatten_json_output` is set to `TRUE` (producing a clean `ARRAY<FLOAT64>` instead of nested JSON). Always keep `ml_generate_embedding_status` in the output table so you can filter or retry rows where a corrupt image returned an API error.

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
`ML.GENERATE_EMBEDDING` expects its input query or table to contain a column literally named `content` when embedding relational text. Wrapping the source table in a subquery that aliases `review_text AS content` satisfies that contract while passing `review_id` and `review_text` straight through to the output table. Enabling `flatten_json_output` extracts the embedding array cleanly so you can index it or pass it straight to `VECTOR_SEARCH`.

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
At query time, a user's search phrase lives only as a string literal rather than a row inside an Object Table. Passing `(SELECT '...' AS content)` directly into `ML.GENERATE_EMBEDDING` computes the query vector on the fly in the same model space as your stored embeddings. This pattern is typically nested right inside the query subquery of `VECTOR_SEARCH`.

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
Before building a vector index or running production searches, you should confirm embeddings populated cleanly and share a uniform length. `ARRAY_LENGTH(image_embedding)` verifies every row holds the expected 1,408 floats for `multimodalembedding@001`—empty arrays or mismatched lengths point to failed API rows you can inspect via `embedding_status`. Limiting to 5 rows keeps console output fast and avoids dumping huge float arrays unnecessarily.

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
Keyword search fails on product images unless every photo has been manually tagged with accurate labels. `VECTOR_SEARCH` embeds the user's text query (`'Men Sweaters'`) with the same multimodal model used on the images, computes `COSINE` distance against every stored image vector, and returns the closest `top_k => 5` matches. Lower `distance` means higher semantic similarity (0.0 is an exact directional match).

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
Exact SQL `LIKE '%battery%'` misses complaints phrased as "power drains in two hours" or "won't hold a charge." `VECTOR_SEARCH` embeds the query with `text-embedding-005` and ranks stored reviews by cosine distance so conceptually similar issues surface even with zero keyword overlap. Adding `ORDER BY distance ASC` explicitly guarantees results display from strongest match to weakest.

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
`top_k => 20` always returns up to 20 rows even if none of them are actually relevant to the user's query. Adding `WHERE distance <= 0.35` trims weak tail matches so downstream apps return fewer but higher-confidence results, while `fraction_lists_to_search: 0.05` tunes the IVF index speed-vs-recall trade-off (searching 5% of clusters). Keep in mind that BigQuery applies `WHERE` *after* `top_k` selection, so request a larger `top_k` than you ultimately want to display.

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
Classifying millions of feedback rows with Python UDFs or external API loops creates scaling bottlenecks and retry plumbing. `ML.GENERATE_TEXT` runs Gemini directly inside BigQuery slots, applying your prompt instruction to each row and returning the text in `ml_generate_text_llm_result`. Setting `temperature` to `0.0` and capping `max_output_tokens` at `20` enforces consistent single-word labels and prevents wasted output token spend.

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
Support tickets bundle urgency and issue category inside free-form prose that downstream BI dashboards cannot group or filter directly. Prompting `ML.GENERATE_TEXT` to emit compact JSON lets you parse `urgency` and `issue_type` straight into typed columns using `JSON_EXTRACT_SCALAR`. Gotcha: models occasionally wrap JSON in markdown fences (` ```json `), which makes `JSON_EXTRACT_SCALAR` return `NULL` unless you strip fences or enforce structured output schemas.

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
Without an index, `VECTOR_SEARCH` executes a brute-force scan comparing the query against 100% of rows, which gets slow and expensive as tables reach millions of vectors. `CREATE VECTOR INDEX` with `index_type = 'IVF'` clusters similar vectors into `num_lists` buckets (here 1,000) so searches only probe the nearest clusters for sub-second approximate nearest-neighbor retrieval. Remember the `distance_type` (`COSINE`) must match the metric you pass in `VECTOR_SEARCH`, or BigQuery falls back to brute force.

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
`CREATE VECTOR INDEX` returns quickly while BigQuery builds the IVF clusters asynchronously in the background, so querying too early silently falls back to brute-force scanning. Querying `INFORMATION_SCHEMA.VECTOR_INDEXES` shows the live `index_status` (`ACTIVE` when ready) and `coverage_percentage` (fraction of table rows indexed so far). Wait until coverage hits 100% (or near it) before benchmarking production search latency.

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
