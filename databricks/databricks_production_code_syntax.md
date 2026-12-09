# Azure Databricks (ADB) Production Code Syntax & Revision Guide
================================================================================

A comprehensive, single-source code syntax cheat sheet for data engineers writing 
production-grade PySpark, Spark SQL, and Delta Lake in Azure Databricks.

---

### Section Index & Table of Contents

#### 1. Unity Catalog & Ingestion Syntaxes
* **[1.A. Unity Catalog 3-Level Namespace DDL](#1a-unity-catalog-3-level-namespace-ddl)**
* **[1.B. UC Volumes for Unstructured File Staging](#1b-unity-catalog-volumes-for-unstructured-file-staging)**
* **[1.C. StructType with Corrupt Record Quarantine](#1c-explicit-structtype-schema-with-corrupt-record-quarantine)**
* **[1.D. Auto Loader Streaming with Rescued Data](#1d-auto-loader-cloudfiles-streaming-ingestion-with-rescued-data)**

#### 2. Complex Data Transformations & SCD Upsert Syntaxes
* **[2.A. Explode Arrays & Struct Flattening](#2a-explode-arrays--struct-flattening)**
* **[2.B. JSON String Parsing (from_json & get_json_object)](#2b-json-string-parsing-from_json--get_json_object)**
* **[2.C. Windowed Deduplication (ROW_NUMBER over Partition)](#2c-windowed-deduplication-row_number-over-partition)**
* **[2.D. Atomic SCD Type 1 MERGE INTO](#2d-atomic-scd-type-1-merge-into)**
* **[2.E. SCD Type 2 Historical MERGE](#2e-slowly-changing-dimension-type-2-scd-type-2-historical-merge)**
* **[2.F. Delta Change Data Feed (CDF) Query & Streaming](#2f-delta-change-data-feed-cdf-query--streaming)**

#### 3. Physical Layout, Performance Tuning & Optimization Syntaxes
* **[3.A. Liquid Clustering (CLUSTER BY) DDL](#3a-liquid-clustering-cluster-by-ddl--in-place-alteration)**
* **[3.B. Compaction (OPTIMIZE) and Purging (VACUUM)](#3b-compaction-optimize-and-purging-vacuum)**
* **[3.C. Time Travel & Disaster Recovery Rollback](#3c-time-travel--disaster-recovery-rollback)**
* **[3.D. Broadcast Hash Join vs Shuffle Join Tuning](#3d-broadcast-hash-join-vs-shuffle-join-tuning)**
* **[3.E. AQE Production Parameters & Switches](#3e-adaptive-query-execution-aqe-production-parameters)**

#### 4. Lakeflow Pipelines (SDP/DLT), dbutils & CI/CD Syntaxes
* **[4.A. dbutils Widgets (ADF Parameter Passing) & Secrets](#4a-dbutils-widgets-adf-parameter-passing--secrets)**
* **[4.B. Lakeflow DLT Tables with Expectations](#4b-lakeflow--dlt-declarative-tables-with-data-quality-expectations)**
* **[4.C. Pure PySpark Data Quality Quarantine Pattern](#4c-pure-pyspark-data-quality-quarantine-pattern)**
* **[4.D. Declarative Asset Bundles (DABs)](#4d-databricks-asset-bundles-dabs-databricksyml-definition)**

#### 5. GenAI, RAG, Foundation Models & Model Serving Syntaxes
* **[5.A. Foundation Models via OpenAI SDK](#5a-databricks-foundation-model-serving-via-openai-sdk-client)**
* **[5.B. Vector Indexing with FAISS Normalization](#5b-in-memory-vector-indexing-with-faiss-cosine-normalization)**
* **[5.C. Hugging Face PyTorch Manual Inference](#5c-hugging-face-pytorch-manual-inference--softmax-probabilities)**
* **[5.D. PEFT / LoRA Fine-Tuning with Trainer](#5d-parameter-efficient-fine-tuning-lora--peft-with-trainer)**
* **[5.E. Multi-Agent & Tool Registry Pattern](#5e-multi-agent-orchestration--tool-registry-pattern)**
* **[5.F. Custom MLflow PyFunc & Serving Config](#5f-custom-mlflow-pyfunc-packaging--serving-endpoint-config)**

---

## 1. Unity Catalog & Ingestion Syntaxes

### 1.A. Unity Catalog 3-Level Namespace DDL
```sql
CREATE CATALOG IF NOT EXISTS enterprise_dw;
USE CATALOG enterprise_dw;

CREATE SCHEMA IF NOT EXISTS raw_bronze;
USE SCHEMA raw_bronze;

CREATE TABLE IF NOT EXISTS enterprise_dw.raw_bronze.orders (
    order_id STRING NOT NULL,
    customer_id STRING NOT NULL,
    order_date DATE,
    amount DOUBLE,
    status STRING,
    _ingested_at TIMESTAMP,
    _source_file STRING
)
USING DELTA
COMMENT 'Bronze raw orders managed table in Unity Catalog';
```

### 1.B. Unity Catalog Volumes for Unstructured File Staging
```sql
-- Create managed volume for raw landing files
CREATE VOLUME IF NOT EXISTS enterprise_dw.raw_bronze.raw_landing_files
COMMENT 'Landing zone for inbound external batch files';

-- Query volume files directly in SQL:
-- LIST '/Volumes/enterprise_dw/raw_bronze/raw_landing_files/';
```

### 1.C. Explicit StructType Schema with Corrupt Record Quarantine
```python
from pyspark.sql.types import StructType, StructField, StringType, DoubleType
from pyspark.sql import functions as F

orders_schema = StructType([
    StructField("order_id", StringType(), False),
    StructField("customer_id", StringType(), True),
    StructField("amount", DoubleType(), True),
    StructField("_corrupt_record", StringType(), True)
])

df_orders = (
    spark.read
    .format("csv")
    .option("header", "true")
    .schema(orders_schema)
    .option("mode", "PERMISSIVE")
    .option("columnNameOfCorruptRecord", "_corrupt_record")
    .load("/Volumes/enterprise_dw/raw_bronze/raw_landing_files/orders/")
)

# Split into clean and quarantine
clean_df = df_orders.filter(F.col("_corrupt_record").isNull()).drop("_corrupt_record")
quarantine_df = df_orders.filter(F.col("_corrupt_record").isNotNull())
```

### 1.D. Auto Loader (cloudFiles) Streaming Ingestion with Rescued Data
```python
checkpoint_path = "/Volumes/enterprise_dw/raw_bronze/raw_landing_files/_checkpoints/orders"

streaming_autoloader_df = (
    spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", checkpoint_path + "/schema")
    .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
    .option("cloudFiles.rescuedDataColumn", "_rescued_data")
    .option("cloudFiles.maxFilesPerTrigger", 1000)
    .load("/Volumes/enterprise_dw/raw_bronze/raw_landing_files/inbound_orders/")
)

query = (
    streaming_autoloader_df.writeStream
    .format("delta")
    .option("checkpointLocation", checkpoint_path + "/write")
    .outputMode("append")
    .trigger(availableNow=True)
    .toTable("enterprise_dw.raw_bronze.orders")
)
```

---

## 2. Complex Data Transformations & SCD Upsert Syntaxes

### 2.A. Explode Arrays & Struct Flattening
```python
from pyspark.sql import functions as F

# Explode array of items into separate rows
df_exploded = df.withColumn("item", F.explode("items"))

# Dot notation for nested struct fields
df_flattened = df_exploded.select(
    F.col("order_id"),
    F.col("item.item_id").alias("item_id"),
    F.col("item.qty").alias("item_qty"),
    F.col("customer.address.city").alias("customer_city")
)
```

### 2.B. JSON String Parsing (from_json & get_json_object)
```python
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType

# Fast path query for single JSON element without full schema
df_quick = df.withColumn("device_os", F.get_json_object(F.col("raw_json_str"), "$.device.os"))

# Full schema typed parsing
device_schema = StructType([
    StructField("os", StringType(), True),
    StructField("version", StringType(), True)
])
df_parsed = df.withColumn("device", F.from_json(F.col("raw_json_str"), device_schema))
```

### 2.C. Windowed Deduplication (ROW_NUMBER over Partition)
```python
from pyspark.sql import functions as F
from pyspark.sql.window import Window

dedup_window = Window.partitionBy("order_id").orderBy(F.col("updated_timestamp").desc())

deduped_df = (
    df_raw
    .withColumn("rn", F.row_number().over(dedup_window))
    .filter(F.col("rn") == 1)
    .drop("rn")
)
```

### 2.D. Atomic SCD Type 1 MERGE INTO
```sql
MERGE INTO enterprise_dw.silver_curated.dim_customer AS target
USING silver_customer_stg AS source
ON target.customer_id = source.customer_id
WHEN MATCHED AND (
    target.customer_name <> source.customer_name OR
    target.email <> source.email
) THEN UPDATE SET
    target.customer_name = source.customer_name,
    target.email = source.email,
    target._last_updated_at = current_timestamp()
WHEN NOT MATCHED THEN INSERT (
    customer_id, customer_name, email, _last_updated_at
) VALUES (
    source.customer_id, source.customer_name, source.email, current_timestamp()
);
```

### 2.E. Slowly Changing Dimension Type 2 (SCD Type 2) Historical MERGE
```sql
WITH staged_updates AS (
    SELECT source.customer_id AS merge_key, source.*
    FROM silver_customer_stg source
    
    UNION ALL
    
    -- Rows that exist and changed: force an insert by generating a NULL merge_key
    SELECT NULL AS merge_key, source.*
    FROM silver_customer_stg source
    JOIN enterprise_dw.silver_curated.dim_customer_scd2 target
      ON target.customer_id = source.customer_id
     AND target.is_current = true
    WHERE target.email <> source.email OR target.tier <> source.tier
)
MERGE INTO enterprise_dw.silver_curated.dim_customer_scd2 AS target
USING staged_updates AS source
ON target.customer_id = source.merge_key AND target.is_current = true
WHEN MATCHED AND (target.email <> source.email OR target.tier <> source.tier) THEN
    UPDATE SET 
        target.is_current = false,
        target.end_date = current_date()
WHEN NOT MATCHED THEN
    INSERT (customer_id, email, tier, start_date, end_date, is_current)
    VALUES (source.customer_id, source.email, source.tier, current_date(), NULL, true);
```

### 2.F. Delta Change Data Feed (CDF) Query & Streaming
```sql
-- 1. Enable CDF on table
ALTER TABLE enterprise_dw.silver_curated.dim_customer 
SET TBLPROPERTIES (delta.enableChangeDataFeed = true);

-- 2. Query changes across commit versions
SELECT * FROM table_changes('enterprise_dw.silver_curated.dim_customer', 1, 5);
```

---

## 3. Physical Layout, Performance Tuning & Optimization Syntaxes

### 3.A. Liquid Clustering (CLUSTER BY) DDL & In-Place Alteration
```sql
-- Create table clustered dynamically (replaces partitionBy and Z-ORDER)
CREATE TABLE IF NOT EXISTS enterprise_dw.gold_analytics.fact_orders (
    order_id STRING,
    customer_id STRING,
    store_id STRING,
    order_date DATE,
    revenue DOUBLE
)
USING DELTA
CLUSTER BY (order_date, store_id);

-- Change clustering columns dynamically without rewriting existing data
ALTER TABLE enterprise_dw.gold_analytics.fact_orders
CLUSTER BY (customer_id, order_date);
```

### 3.B. Compaction (OPTIMIZE) and Purging (VACUUM)
```sql
-- Bin-pack small files into 1GB files
OPTIMIZE enterprise_dw.gold_analytics.fact_orders;

-- Purge stale uncommitted and deleted files older than retention period (default 168 hours = 7 days)
VACUUM enterprise_dw.gold_analytics.fact_orders RETAIN 168 HOURS;
```

### 3.C. Time Travel & Disaster Recovery Rollback
```sql
-- Query past state by version or timestamp
SELECT * FROM enterprise_dw.gold_analytics.fact_orders VERSION AS OF 3;
SELECT * FROM enterprise_dw.gold_analytics.fact_orders TIMESTAMP AS OF '2026-11-20 00:00:00';

-- Disaster recovery: Roll table back to prior known-good commit
RESTORE TABLE enterprise_dw.gold_analytics.fact_orders TO VERSION AS OF 2;
```

### 3.D. Broadcast Hash Join vs Shuffle Join Tuning
```python
from pyspark.sql import functions as F

# Adjust automatic broadcast threshold (default 10MB; set to 50MB)
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", str(50 * 1024 * 1024))

# Explicit broadcast hint
joined_df = fact_df.join(
    F.broadcast(dim_store_df),
    on="store_id",
    how="inner"
)
```

### 3.E. Adaptive Query Execution (AQE) Production Parameters
```python
# Adaptive Query Execution (AQE) optimization flags
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true") # Merges small partitions post-shuffle
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")          # Splits skewed partition keys
spark.conf.set("spark.sql.adaptive.localShuffleReader.enabled", "true")# Fast local shuffle reads
```

---

## 4. Lakeflow Pipelines (SDP/DLT), dbutils & CI/CD Syntaxes

### 4.A. dbutils Widgets (ADF Parameter Passing) & Secrets
```python
import json
from pyspark.sql import functions as F
from delta.tables import DeltaTable

# 1. Simple Widgets for ADF parameter injection
dbutils.widgets.text("pipeline_run_id", "default_001", "Pipeline Run ID")
dbutils.widgets.dropdown("env", "dev", ["dev", "staging", "prod"], "Environment")
run_id = dbutils.widgets.get("pipeline_run_id")
env = dbutils.widgets.get("env")

# 2. Enterprise Metadata-Driven Ingestion Pattern (Serialized JSON Widget)
# ADF passes dynamic table/entity configuration via single 'adlsParameters' widget:
dbutils.widgets.text("adlsParameters", json.dumps({
    "source_path": "abfss://raw@adlsgen2.dfs.core.windows.net/orders/",
    "source_format": "parquet",
    "target_table": "catalog_prod.silver.orders",
    "flow_type": "incremental",
    "upsert_key": "order_id"
}), "ADF Parameter Payload")

raw_params = dbutils.widgets.get("adlsParameters")
config = json.loads(raw_params) if raw_params else {}

# 3. Dynamic Ingestion, Temp View Staging & Lineage
df_source = spark.read.format(config.get("source_format", "parquet")).load(config["source_path"])
df_source.createOrReplaceTempView("vwData")
df_transformed = spark.table("vwData").withColumn("_ingested_at", F.current_timestamp())

# 4. Idempotent Delta Upsert / Merge
target_tbl = config["target_table"]
key = config["upsert_key"]
if DeltaTable.isDeltaTable(spark, target_tbl):
    delta_target = DeltaTable.forName(spark, target_tbl)
    (delta_target.alias("tgt").merge(
        df_transformed.alias("src"),
        f"tgt.{key} = src.{key}"
    ).whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
else:
    df_transformed.write.format("delta").mode("overwrite").saveAsTable(target_tbl)

# 5. Handshake Exit Telemetry back to ADF
dbutils.notebook.exit(json.dumps({
    "status": "SUCCESS",
    "rows_processed": df_transformed.count(),
    "target": target_tbl
}))

# Key Vault secret access
secret_val = dbutils.secrets.get(scope="keyvault-scope", key="storage-account-key")
```

### 4.B. Lakeflow / DLT Declarative Tables with Data Quality Expectations
```python
import dlt
from pyspark.sql import functions as F

# Bronze streaming table via Auto Loader
@dlt.table(
    name="bronze_orders",
    comment="Raw ingested orders stream from cloud landing zone"
)
def bronze_orders():
    return (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "json")
        .load("/Volumes/enterprise_dw/raw_bronze/raw_landing_files/orders/")
    )

# Silver table with data quality constraints
@dlt.table(
    name="silver_orders",
    comment="Cleaned orders with valid amount and non-null customer"
)
@dlt.expect_or_drop("valid_order_id", "order_id IS NOT NULL")
@dlt.expect_or_drop("positive_amount", "amount > 0")
@dlt.expect("recent_date", "order_date >= '2020-01-01'") # Logs warning metric without dropping
def silver_orders():
    return (
        dlt.read_stream("bronze_orders")
        .select("order_id", "customer_id", "amount", "order_date", "_ingested_at")
    )
```

### 4.C. Pure PySpark Data Quality Quarantine Pattern
```python
from pyspark.sql import functions as F

def split_and_quarantine(df, validation_rule: str, quarantine_reason: str):
    valid_df = df.filter(validation_rule)
    quarantine_df = (
        df.filter(f"NOT ({validation_rule})")
        .withColumn("_quarantine_reason", F.lit(quarantine_reason))
        .withColumn("_quarantined_at", F.current_timestamp())
    )
    return valid_df, quarantine_df
```

### 4.D. Databricks Asset Bundles (DABs) databricks.yml Definition
```yaml
bundle:
  name: enterprise-dw-pipeline

targets:
  dev:
    mode: development
    default: true
    workspace:
      host: https://adb-dev.azuredatabricks.net

  prod:
    mode: production
    workspace:
      host: https://adb-prod.azuredatabricks.net
    run_as:
      service_principal_name: 00000000-0000-0000-0000-000000000000

resources:
  jobs:
    nightly_etl_job:
      name: "Nightly-Silver-Gold-Pipeline"
      tasks:
        - task_key: "run_etl"
          notebook_task:
            notebook_path: ./notebooks/01_etl_runner.py
          job_cluster_key: "standard_etl_cluster"
```

---

## 5. GenAI, RAG, Foundation Models & Model Serving Syntaxes

### 5.A. Databricks Foundation Model Serving via OpenAI SDK Client
```python
from openai import OpenAI
import os

# Dynamic resolution of Databricks authentication token and serving URL
try:
    token = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()
    host = dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiUrl().get()
except Exception:
    token = os.environ.get("DATABRICKS_TOKEN", "")
    host = os.environ.get("DATABRICKS_HOST", "https://<databricks-instance>.azuredatabricks.net")

client = OpenAI(api_key=token, base_url=f"{host.rstrip('/')}/serving-endpoints")

# 1. Text Generation with Foundation Model (Claude / Llama / DBRX)
chat_response = client.chat.completions.create(
    model="databricks-claude-opus-4-6",
    messages=[
        {"role": "system", "content": "You are a Databricks enterprise data architect."},
        {"role": "user", "content": "Explain Liquid Clustering benefits."}
    ],
    max_tokens=1000,
    temperature=0.1
)
response_text = chat_response.choices[0].message.content

# 2. Embedding Generation with Databricks BGE Foundation Model
embedding_response = client.embeddings.create(
    model="databricks-bge-large-en",
    input=["Delta Lake provides ACID transactions.", "Spark unifies batch and streaming."]
)
embeddings = [item.embedding for item in embedding_response.data]  # 1024-dim vectors
```

### 5.B. In-Memory Vector Indexing with FAISS Cosine Normalization
```python
import numpy as np
import faiss

# Convert embeddings list to float32 matrix
embeddings_matrix = np.array(embeddings, dtype="float32")
dimension = embeddings_matrix.shape[1]  # 1024 for BGE-large

# Cosine trick: L2 normalization converts Inner Product to Cosine Similarity
faiss.normalize_L2(embeddings_matrix)
index = faiss.IndexFlatIP(dimension)
index.add(embeddings_matrix)

# Vector Query Search
query = "How does Delta Lake guarantee atomicity?"
query_emb = np.array([item.embedding for item in client.embeddings.create(
    model="databricks-bge-large-en", input=[query]
).data], dtype="float32")
faiss.normalize_L2(query_emb)

top_k = 3
scores, indices = index.search(query_emb, top_k)
# indices[0] contains chunk IDs, scores[0] contains exact cosine similarity [0.0 - 1.0]
```

### 5.C. Hugging Face PyTorch Manual Inference & Softmax Probabilities
```python
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

model_name = "distilbert-base-uncased-finetuned-sst-2-english"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSequenceClassification.from_pretrained(model_name)

# Manual tokenization and forward pass (inspecting internal tensor math)
text = "Databricks Liquid Clustering resolved our query latency bottlenecks."
inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)

with torch.no_grad():
    outputs = model(**inputs)
    logits = outputs.logits  # Raw unnormalized scores
    probabilities = torch.softmax(logits, dim=-1)

predicted_class = torch.argmax(probabilities, dim=-1).item()
label = model.config.id2label[predicted_class]
confidence = probabilities[0][predicted_class].item()
```

### 5.D. Parameter-Efficient Fine-Tuning (LoRA / PEFT) with Trainer
```python
from transformers import AutoTokenizer, AutoModelForSequenceClassification, TrainingArguments, Trainer
from peft import LoraConfig, get_peft_model, TaskType

base_model_name = "distilbert-base-uncased"
tokenizer = AutoTokenizer.from_pretrained(base_model_name)
base_model = AutoModelForSequenceClassification.from_pretrained(base_model_name, num_labels=3)

# Configure LoRA adapter (trains 0.22% of parameters: ~150K vs ~67M)
lora_config = LoraConfig(
    task_type=TaskType.SEQ_CLS,
    r=8,                                # Rank of low-rank matrices
    lora_alpha=32,                      # Scaling factor (alpha/r = 4x multiplier)
    lora_dropout=0.1,
    target_modules=["q_lin", "v_lin"]   # Adapt Query and Value attention projections
)
peft_model = get_peft_model(base_model, lora_config)

training_args = TrainingArguments(
    output_dir="/tmp/lora-finetuned",
    num_train_epochs=3,
    per_device_train_batch_size=4,
    learning_rate=2e-4,                 # Higher LR typical for LoRA
    eval_strategy="epoch",
    report_to="none"                    # Set to "mlflow" in production
)
trainer = Trainer(model=peft_model, args=training_args, train_dataset=train_ds, eval_dataset=eval_ds)
trainer.train()
```

### 5.E. Multi-Agent Orchestration & Tool Registry Pattern
```python
import json

# Define specialized tools dictionary
TOOLS = {
    "rag_search": {"fn": tool_rag_search, "desc": "Search document database using RAG"},
    "sql_query": {"fn": tool_sql_query, "desc": "Run SQL queries on Spark catalog tables"},
    "summarize": {"fn": tool_summarize, "desc": "Summarize long technical documents"}
}

def router_agent(question: str) -> dict:
    # Uses LLM structured reasoning to dynamically route to the best tool
    tool_descs = "\n".join([f"- {k}: {v['desc']}" for k, v in TOOLS.items()])
    prompt = (
        f"Select the best tool for this question: '{question}'\n"
        f"Available tools:\n{tool_descs}\n"
        f"Respond ONLY with valid JSON: {{\"tool\": \"tool_name\", \"reason\": \"explanation\"}}"
    )
    res = client.chat.completions.create(
        model="databricks-claude-opus-4-6",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.0
    )
    return json.loads(res.choices[0].message.content)
```

### 5.F. Custom MLflow PyFunc Packaging & Serving Endpoint Config
```python
import mlflow
import mlflow.pyfunc
import pickle
import numpy as np
import faiss

# Custom PyFunc Class definition for serving complete RAG pipeline
class RAGPipelineModel(mlflow.pyfunc.PythonModel):
    def load_context(self, context):
        with open(context.artifacts["chunks"], "rb") as f:
            self.chunks = pickle.load(f)
        self.index = faiss.read_index(context.artifacts["faiss_index"])
        
    def predict(self, context, model_input):
        questions = model_input["question"].tolist()
        answers = []
        for q in questions:
            # Query FAISS index + call foundation model
            answers.append(self._rag_infer(q))
        return {"response": answers}

# Databricks Model Serving Endpoint creation configuration
serving_config = {
    "name": "rag-document-qa-endpoint",
    "config": {
        "served_entities": [{
            "entity_name": "enterprise_catalog.ai_schema.rag_model",
            "entity_version": "1",
            "workload_size": "Small",
            "scale_to_zero_enabled": True,       # Scale-to-zero cost optimization
            "environment_vars": {
                "DATABRICKS_TOKEN": "{{secrets/scope/token}}",
                "DATABRICKS_HOST": "{{secrets/scope/host}}"
            }
        }],
        "auto_capture_config": {
            "catalog_name": "enterprise_catalog",
            "schema_name": "ai_schema",
            "table_name_prefix": "rag_inference_payloads"  # Auto-logs to Delta
        }
    }
}
```
