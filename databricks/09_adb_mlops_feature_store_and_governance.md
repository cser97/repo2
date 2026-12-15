# 09. Azure Databricks MLOps, Feature Store & AI Governance

A production-grade guide covering **Feature Engineering Pipelines**, **Delta Lake Time Travel for ML Datasets**,
**Databricks Feature Store**, **Incremental RAG Vector Indexing**, **Model Serving Endpoints**, **Automated Drift
Detection**, and **Enterprise Responsible AI Guardrails**.

---

## INDEX

### 1. Feature Engineering Pipelines (Batch vs Streaming)
- 1.1 PySpark batch feature computation (time-window aggregations)
- 1.2 Structured Streaming real-time feature pipelines
- 1.3 Databricks Feature Store integration (`FeatureEngineeringClient`)

### 2. Dataset Versioning & Reproducibility (Delta Time Travel)
- 2.1 Delta Lake history auditing (`DESCRIBE HISTORY`)
- 2.2 Deterministic dataset loading via `VERSION AS OF` and `TIMESTAMP AS OF`
- 2.3 MLflow Dataset tracking (`mlflow.data.from_spark`)
- 2.4 Stratified time-series train/validation/test splitting

### 3. Synthetic Data Generation for Pipeline Stress Testing
- 3.1 Rule-based parameterized event synthesis (class imbalance simulation)
- 3.2 LLM-driven incident description generation with structured outputs

### 4. Incremental RAG Vector Indexing Pipelines
- 4.1 Auto Loader continuous ingestion of incident runbooks
- 4.2 Document chunking and embedding generation via Foundation Models
- 4.3 Delta Sync Vector Search index creation and freshness scheduling

### 5. Production Model Deployment & Real-Time Serving
- 5.1 MLflow Model Registry alias tagging (`challenger` vs `champion`)
- 5.2 Real-time Model Serving endpoint configuration with traffic splitting
- 5.3 Low-latency REST invocation and client-side error handling

### 6. Automated Monitoring, Observability & Drift Detection
- 6.1 Baseline vs Production feature distribution auditing (PSI calculation)
- 6.2 Concept drift tracking and automated retraining triggers
- 6.3 Databricks Lakehouse Monitoring for ML tables

### 7. Governance, Model Cards & Responsible AI Guardrails
- 7.1 Automated Model Card metadata compilation
- 7.2 AI Decision Audit Logger in Delta Lake (immutable compliance trail)
- 7.3 Adversarial red-teaming checks and PII sanitization pre-inference
- 7.4 Summary Cheatsheet & Problem-to-Pattern Lookup Table

---

## 1. Feature Engineering Pipelines (Batch vs Streaming)

Machine learning models require clean, aggregated feature vectors rather than raw event streams. A robust feature
store decouples feature computation from model training and serving, eliminating training-serving skew.

### 1.1 PySpark Batch Feature Pipeline

Batch feature pipelines run on scheduled intervals (hourly or daily) over Delta Lake silver tables to compute
historical rolling aggregations (e.g. login attempt velocity, failed authentication ratios).

```python
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Read clean security authentication events from Silver Delta table
silver_events = spark.table("security_lake.silver.auth_events")

# Define rolling 24-hour and 7-day feature windows per user
feature_df = (
    silver_events
    .groupBy("user_id", F.window("event_timestamp", "1 day", "1 hour"))
    .agg(
        F.count("event_id").alias("login_count_24h"),
        F.sum(F.when(F.col("status") == "FAILED", 1).otherwise(0)).alias("failed_logins_24h"),
        F.countDistinct("source_ip").alias("distinct_ips_24h"),
        F.countDistinct("device_id").alias("distinct_devices_24h"),
        F.max("risk_score").alias("max_observed_risk_24h"),
        F.avg("session_duration_sec").alias("avg_session_duration_24h")
    )
    .withColumn(
        "failed_ratio_24h",
        F.when(F.col("login_count_24h") > 0, F.col("failed_logins_24h") / F.col("login_count_24h"))
        .otherwise(0.0)
    )
    .withColumn("feature_timestamp", F.current_timestamp())
    .select("user_id", "feature_timestamp", "login_count_24h", "failed_ratio_24h", "distinct_ips_24h")
)

# Write to batch feature store Delta table with liquid clustering
(
    feature_df.write
    .format("delta")
    .mode("append")
    .clusterBy("user_id")
    .saveAsTable("security_lake.features.user_security_features_daily")
)
```

### 1.2 Structured Streaming Real-Time Feature Pipeline

For real-time risk scoring (e.g., blocking an active credential-stuffing attack), features must be computed with
sub-second or sub-minute latency over Event Hubs or Kafka message streams.

```python
# Stream raw telemetry from Event Hubs / Kafka
stream_df = (
    spark.readStream
    .format("delta")
    .table("security_lake.bronze.stream_auth_telemetry")
)

# Apply 10-minute sliding window with 5-minute watermark for late-arriving events
realtime_features = (
    stream_df
    .withWatermark("event_timestamp", "5 minutes")
    .groupBy(
        "user_id",
        F.window("event_timestamp", "10 minutes", "1 minute")
    )
    .agg(
        F.count("event_id").alias("attempt_count_10m"),
        F.sum(F.when(F.col("status") == "FAILED", 1).otherwise(0)).alias("failed_attempts_10m"),
        F.countDistinct("country_code").alias("distinct_countries_10m")
    )
    .select(
        "user_id",
        F.col("window.end").alias("as_of_time"),
        "attempt_count_10m",
        "failed_attempts_10m",
        "distinct_countries_10m"
    )
)

# Sink to low-latency online Delta table or Cosmos DB / Redis store
query = (
    realtime_features.writeStream
    .format("delta")
    .outputMode("update")
    .option("checkpointLocation", "abfss://checkpoints@adls.dfs.core.windows.net/ml_features/online_auth")
    .table("security_lake.features.online_auth_features")
)
```

### 1.3 Databricks Feature Store Integration (`FeatureEngineeringClient`)

Databricks Feature Engineering in Unity Catalog automatically tracks feature lineage from raw tables to model
artifacts, enabling point-in-time correct lookups during offline training and online scoring.

```python
from databricks.feature_engineering import FeatureEngineeringClient

fe = FeatureEngineeringClient()

# Create feature table in Unity Catalog
fe.create_table(
    name="security_lake.features.user_threat_features",
    primary_keys=["user_id"],
    timeseries_columns=["feature_timestamp"],
    schema=feature_df.schema,
    description="Rolling 24h behavioral and authentication risk metrics per corporate user"
)

# Write features into the registered feature table
fe.write_table(
    name="security_lake.features.user_threat_features",
    df=feature_df,
    mode="merge"
)
```

---

## 2. Dataset Versioning & Reproducibility (Delta Time Travel)

In regulated enterprise environments, any deployed model must be 100% reproducible. If an audit questions an alert
decision made six months ago, data engineers must reconstruct the exact training dataset as it existed at that moment.

### 2.1 Delta Lake History Auditing

Before reproducing an older ML training run, you need to know which exact Delta commit version existed at that time. `DeltaTable.history()` returns an audit table of commit versions, timestamps, operations, and row metrics so you can pinpoint the right snapshot before loading data.

```python
from delta.tables import DeltaTable

delta_table = DeltaTable.forName(spark, "security_lake.features.user_threat_features")
history_df = delta_table.history(20)

# Display transaction history with timestamps, commit users, and operation metrics
history_df.select("version", "timestamp", "operation", "operationMetrics").show(truncate=False)
```

### 2.2 Deterministic Dataset Loading via Time Travel

Training datasets drift as new rows arrive and old rows get corrected, which breaks experiment reproducibility. Passing `versionAsOf` or `timestampAsOf` reads an immutable historical snapshot of the Delta table as long as `VACUUM` has not purged those older Parquet files.

```python
# Load exact dataset by version number
train_dataset_v4 = (
    spark.read
    .format("delta")
    .option("versionAsOf", 4)
    .table("security_lake.features.user_threat_features")
)

# Load exact dataset by historical timestamp
train_dataset_ts = (
    spark.read
    .format("delta")
    .option("timestampAsOf", "2026-10-15 00:00:00")
    .table("security_lake.features.user_threat_features")
)

print(f"Row count at Version 4: {train_dataset_v4.count():,}")
```

### 2.3 MLflow Dataset Tracking (`mlflow.data.from_spark`)

Logging training datasets directly into MLflow links every model run to its exact input Delta table name, schema, and version number. That removes guesswork during audits and makes it trivial to trace why a retrained model changed behavior.

```python
import mlflow
import mlflow.data
from mlflow.data.spark_dataset import SparkDataset

# Convert PySpark DataFrame to MLflow Spark Dataset object
mlflow_dataset: SparkDataset = mlflow.data.from_spark(
    train_dataset_v4,
    table_name="security_lake.features.user_threat_features",
    version="4"
)

with mlflow.start_run(run_name="xgboost_threat_classifier_v4"):
    # Log dataset metadata to MLflow run artifacts
    mlflow.log_input(mlflow_dataset, context="training")
    
    # Log model hyperparameters
    mlflow.log_params({
        "max_depth": 6,
        "n_estimators": 250,
        "learning_rate": 0.05,
        "delta_version": 4
    })
```

### 2.4 Stratified Time-Series Train/Validation/Test Split

Standard random splitting leaks temporal future data into past predictions. Time-series data requires chronological
window partitioning, combined with stratification for highly imbalanced threat labels.

```python
# Split chronologically by event timestamp to avoid temporal leakage
train_df = feature_df.filter(F.col("feature_timestamp") < "2026-09-01")
val_df   = feature_df.filter((F.col("feature_timestamp") >= "2026-09-01") & (F.col("feature_timestamp") < "2026-10-01"))
test_df  = feature_df.filter(F.col("feature_timestamp") >= "2026-10-01")

print(f"Train: {train_df.count():,} | Val: {val_df.count():,} | Test: {test_df.count():,}")
```

---

## 3. Synthetic Data Generation for Pipeline Stress Testing

Enterprise security datasets exhibit severe class imbalance (e.g. 99.98% benign events, 0.02% critical security
incidents). Data engineers generate synthetic edge cases to stress-test pipeline scaling and train robust detectors.

### 3.1 Rule-Based Parameterized Event Synthesis

Real security datasets are heavily skewed toward benign events, making it hard to stress-test pipelines or test alerting rules against rare attacks. This generator produces reproducible labeled telemetry with a tunable `anomaly_rate` and controlled IP/status distributions using a fixed NumPy seed.

```python
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

def generate_synthetic_auth_events(num_records=100000, anomaly_rate=0.01):
    np.random.seed(42)
    user_ids = [f"USR_{i:05d}" for i in range(1000)]
    ip_pool = [f"192.168.1.{i}" for i in range(1, 255)] + [f"10.0.0.{i}" for i in range(1, 100)]
    suspicious_ips = ["203.0.113.195", "198.51.100.42", "192.0.2.1"]
    
    records = []
    base_time = datetime(2026, 11, 1, 0, 0, 0)
    
    for i in range(num_records):
        is_anomaly = np.random.rand() < anomaly_rate
        records.append({
            "event_id": f"EVT_{i:08d}",
            "user_id": np.random.choice(user_ids),
            "event_timestamp": base_time + timedelta(seconds=int(np.random.randint(0, 86400 * 7))),
            "source_ip": np.random.choice(suspicious_ips if is_anomaly else ip_pool),
            "status": "FAILED" if is_anomaly and np.random.rand() < 0.85 else "SUCCESS",
            "risk_score": float(np.random.uniform(75, 100) if is_anomaly else np.random.uniform(0, 30)),
            "is_threat": 1 if is_anomaly else 0
        })
    return pd.DataFrame(records)

synthetic_pd = generate_synthetic_auth_events(50000)
synthetic_spark = spark.createDataFrame(synthetic_pd)
synthetic_spark.write.mode("overwrite").saveAsTable("security_lake.testing.synthetic_auth_telemetry")
```

### 3.2 LLM-Driven Incident Description Synthesis (Pydantic Output)

Rule-based generators create realistic numbers, but text fields for SIEM or RAG testing still need believable log narratives. Pairing Gemini's `response_schema` with a Pydantic model forces the LLM to return strictly typed JSON objects that match your target table schema without regex cleanup.

```python
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

class SecurityIncidentSample(BaseModel):
    title: str = Field(description="Short incident title")
    attack_vector: str = Field(description="MITRE ATT&CK technique e.g. T1110 Brute Force")
    raw_log_summary: str = Field(description="Simulated syslog payload")
    severity: str = Field(description="LOW, MEDIUM, HIGH, CRITICAL")

client = genai.Client()
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Generate 3 realistic cloud security telemetry incident descriptions for SIEM testing.",
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=list[SecurityIncidentSample],
        temperature=0.7
    )
)
print(response.text)
```

---

## 4. Incremental RAG Vector Indexing Pipelines

Production RAG systems require continuous knowledge ingestion. When security teams update standard operating
procedures (SOPs) or publish new zero-day advisories, the vector index must synchronize automatically.

### 4.1 Auto Loader Continuous Ingestion

Manually tracking which PDFs or Markdown runbooks have already been indexed leads to missed updates and duplicate embeddings. Auto Loader (`cloudFiles`) with `binaryFile` format incrementally picks up only newly arrived or modified documents from ADLS Gen2 and captures raw bytes plus file metadata for downstream chunking.

```python
# Ingest new PDF/Markdown security advisories incrementally from ADLS Gen2
raw_docs_stream = (
    spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "binaryFile")
    .option("cloudFiles.schemaLocation", "abfss://checkpoints@adls.dfs.core.windows.net/rag/schema")
    .load("abfss://raw-docs@adls.dfs.core.windows.net/security_advisories/")
)

# Extract file metadata and raw text content
processed_docs = (
    raw_docs_stream
    .select(
        F.col("path").alias("doc_uri"),
        F.col("modificationTime").alias("modified_time"),
        F.col("length").alias("byte_size"),
        F.col("content").alias("binary_payload")
    )
)
```

### 4.2 Document Chunking & Delta Sync Vector Indexing

Keeping a standalone vector database in sync with source documents usually requires fragile custom upsert scripts. A Databricks Delta Sync Vector Search index automatically watches your chunked Delta table, embeds new rows via `databricks-bge-large-en`, and updates the index whenever `index.sync()` runs or continuously.

```python
from databricks.vector_search.client import VectorSearchClient

vsc = VectorSearchClient()

# Create or connect to Databricks Vector Search endpoint
endpoint_name = "security-knowledge-vector-endpoint"
# vsc.create_endpoint(name=endpoint_name, endpoint_type="STANDARD")

# Create incremental Delta Sync index that synchronizes whenever the source table appends
index = vsc.create_delta_sync_index(
    endpoint_name=endpoint_name,
    index_name="security_lake.gold.security_runbooks_index",
    source_table_name="security_lake.gold.security_runbooks_chunked",
    pipeline_type="TRIGGERED",          # Runs on scheduled trigger or Continuous
    primary_key="chunk_id",
    embedding_source_column="chunk_text",
    embedding_model_endpoint_name="databricks-bge-large-en"
)

# Trigger synchronization
index.sync()
```

---

## 5. Production Model Deployment & Real-Time Serving

Once trained and evaluated against baseline metrics, models are promoted to the MLflow Model Registry and served
behind autoscaling REST endpoints supporting zero-downtime blue/green or canary rollouts.

### 5.1 MLflow Model Registry Alias Promotion

Hardcoding numeric model versions in downstream apps forces code deployments every time you retrain. MLflow aliases like `champion` and `challenger` act as mutable pointers so you can test a new version safely and promote it instantly without touching client URLs or config.

```python
import mlflow
from mlflow import MlflowClient

client = MlflowClient()
model_name = "security_threat_detection_classifier"

# Register model from latest active run
run_id = mlflow.active_run().info.run_id if mlflow.active_run() else "RUN_ID_PLACEHOLDER"
model_uri = f"runs:/{run_id}/model"
model_version = client.create_model_version(name=model_name, source=model_uri, run_id=run_id)

# Assign 'challenger' alias for canary testing
client.set_registered_model_alias(name=model_name, alias="challenger", version=model_version.version)

# Promote to 'champion' once canary evaluation passes
client.set_registered_model_alias(name=model_name, alias="champion", version=model_version.version)
```

### 5.2 Real-Time Serving Endpoint Configuration (Traffic Splitting)

Replacing a production model all at once risks breaking live scoring if the new version behaves unexpectedly. Defining multiple `served_entities` with a `traffic_config` splits live requests (e.g., 90% champion, 10% challenger) so you can validate latency and accuracy on real traffic before cutting over.

```python
import requests

# Databricks Model Serving REST endpoint config (90% Champion, 10% Canary Challenger)
serving_config = {
    "name": "threat-detection-prod-endpoint",
    "config": {
        "served_entities": [
            {
                "name": "champion-entity",
                "entity_name": "security_threat_detection_classifier",
                "entity_version": "3",
                "workload_size": "Small",
                "scale_to_zero_enabled": False
            },
            {
                "name": "challenger-entity",
                "entity_name": "security_threat_detection_classifier",
                "entity_version": "4",
                "workload_size": "Small",
                "scale_to_zero_enabled": False
            }
        ],
        "traffic_config": {
            "routes": [
                {"served_model_name": "champion-entity", "traffic_percentage": 90},
                {"served_model_name": "challenger-entity", "traffic_percentage": 10}
            ]
        }
    }
}
```

### 5.3 Low-Latency Endpoint Invocation with Retry Logic

Real-time callers hit Model Serving endpoints over HTTPS, where transient timeouts and HTTP `429` rate limits happen under burst load. Wrapping the POST request in a tight timeout with exponential backoff retries absorbs brief hiccups without stalling the caller indefinitely.

```python
import requests
import json
import time

def query_threat_endpoint(features_dict, max_retries=3):
    url = "https://<databricks-instance>/serving-endpoints/threat-detection-prod-endpoint/invocations"
    headers = {
        "Authorization": "Bearer <DATABRICKS_TOKEN>",
        "Content-Type": "application/json"
    }
    payload = {"dataframe_records": [features_dict]}
    
    for attempt in range(max_retries):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=2.0)
            if resp.status_code == 200:
                return resp.json()["predictions"][0]
            elif resp.status_code == 429:
                time.sleep(0.1 * (2 ** attempt))  # Exponential backoff
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(0.1 * (2 ** attempt))
    return None
```

---

## 6. Automated Monitoring, Observability & Drift Detection

Data drift occurs when incoming feature distributions shift over time (e.g. users transitioning to mobile devices or
new ISP subnet ranges). Concept drift occurs when the statistical relationship between features and labels changes
(e.g. an attacker modifying behavior to bypass static thresholds).

### 6.1 Feature Distribution Drift (Population Stability Index - PSI)

$$PSI = \sum \left( (Actual\% - Expected\%) 	imes \ln\left(rac{Actual\%}{Expected\%}ight) ight)$$

* $PSI < 0.10$: No significant change; model is stable.
* $0.10 \le PSI \le 0.25$: Moderate drift; warning triggered, schedule retraining.
* $PSI > 0.25$: Severe drift; automatic fallback to rule-based engine and immediate alert.

This helper histograms baseline and live feature scores into identical bins and computes the symmetric divergence between them. Adding a tiny `eps` (`1e-4`) prevents division-by-zero and `log(0)` errors when a production bucket happens to be empty.

```python
import numpy as np

def calculate_psi(baseline, target, num_buckets=10):
    baseline_pct, bins = np.histogram(baseline, bins=num_buckets)
    target_pct, _ = np.histogram(target, bins=bins)
    
    # Normalize to probabilities with small epsilon to prevent division by zero
    eps = 1e-4
    b_prop = (baseline_pct / len(baseline)) + eps
    t_prop = (target_pct / len(target)) + eps
    
    psi_value = np.sum((t_prop - b_prop) * np.log(t_prop / b_prop))
    return float(psi_value)

baseline_scores = np.random.normal(loc=15.0, scale=5.0, size=10000)
prod_scores     = np.random.normal(loc=19.5, scale=6.2, size=10000)

psi = calculate_psi(baseline_scores, prod_scores)
print(f"Computed Population Stability Index: {psi:.4f}")
if psi > 0.25:
    print("[ALERT] Severe feature drift detected! Triggering automated retraining pipeline.")
```

### 6.2 Concept Drift Tracking via Ground Truth Reconciliation

Feature drift shows that inputs changed, but only comparing predictions against verified outcomes tells you whether accuracy actually dropped. Joining past inference logs with delayed analyst-verified incidents lets you track a 7-day rolling accuracy window and spot model degradation early.

```python
# Join historical model predictions with delayed incident confirmation from security analysts
drift_audit_df = (
    spark.table("security_lake.gold.model_inference_logs")
    .join(
        spark.table("security_lake.silver.analyst_verified_incidents"),
        on="event_id",
        how="inner"
    )
    .withColumn("is_prediction_correct", F.col("predicted_label") == F.col("verified_label"))
)

accuracy_window = (
    drift_audit_df
    .groupBy(F.window("inference_timestamp", "7 days", "1 day"))
    .agg(
        F.avg(F.when(F.col("is_prediction_correct"), 1.0).otherwise(0.0)).alias("rolling_accuracy_7d"),
        F.count("event_id").alias("sample_count")
    )
    .orderBy("window.start", ascending=False)
)
```

---

## 7. Governance, Model Cards & Responsible AI Guardrails

AI-powered security products require strict adherence to fairness, transparency, and auditability. Every decision
must be recorded in an immutable ledger, and models must be protected against prompt injection and data poisoning.

### 7.1 Automated Model Card Metadata Standard

Stakeholders and auditors need a concise summary of what a model does, what data trained it, and how it performed without digging through scattered notebooks. Storing a structured model card dictionary captures lineage (`delta_version`), evaluation metrics, and Responsible AI checks alongside the registered model artifact.

```python
model_card = {
    "model_name": "enterprise-threat-classifier-v4",
    "owner": "sec-ops-ml-team@enterprise.com",
    "model_architecture": "XGBoost Classifier + TreeSHAP",
    "training_data": {
        "source": "security_lake.features.user_threat_features",
        "delta_version": 4,
        "sample_size": "1,450,000 events",
        "time_span": "2026-01-01 to 2026-09-01"
    },
    "metrics": {
        "auc_roc": 0.984,
        "f1_score": 0.941,
        "precision": 0.962,
        "recall": 0.921,
        "latency_p99_ms": 42.5
    },
    "responsible_ai": {
        "geographic_bias_check": "PASSED (max divergence < 1.5% across APAC/EMEA/NA)",
        "adversarial_red_teaming": "PASSED (tested against 500 evasion payloads)",
        "pii_sanitization": "ENFORCED (source IPs masked with SHA-256 salts)"
    }
}
```

### 7.2 AI Decision Audit Logger in Delta Lake

When an automated model triggers high-impact actions like forcing MFA or blocking an account, regulations such as SOC 2 and ISO 27001 require an immutable trail. Appending every prediction, model version, action taken, and latency to a clustered Delta table gives compliance teams fast, queryable history.

```python
# Write immutable audit logs of all AI inferences for SOC2 / ISO27001 regulatory compliance
audit_schema = "event_id STRING, user_id STRING, model_version STRING, raw_prediction DOUBLE, final_action STRING, timestamp TIMESTAMP, latency_ms DOUBLE"

audit_record = [
    ("EVT_90218491", "USR_04921", "v4.2", 0.94, "FORCE_MFA_CHALLENGE", datetime.utcnow(), 38.2)
]

(
    spark.createDataFrame(audit_record, schema=audit_schema)
    .write
    .format("delta")
    .mode("append")
    .clusterBy("timestamp", "model_version")
    .saveAsTable("security_lake.compliance.ai_decision_audit_log")
)
```

### 7.3 Adversarial Red-Teaming & Pre-Inference PII Sanitization

Sending raw logs containing email addresses or IP addresses to external LLMs or inference tables creates privacy and compliance exposure. This pre-inference sanitizer strips emails and deterministically hashes IPv4 addresses with a secret salt so models can still group repeat offenders without ever seeing real PII.

```python
import re
import hashlib

def sanitize_telemetry_payload(raw_text: str, salt: str = "enterprise_salt") -> str:
    # Redact email addresses
    redacted = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED_EMAIL]', raw_text)
    
    # Hash IPv4 addresses deterministically while preserving grouping
    def hash_ip(match):
        ip = match.group(0)
        return hashlib.sha256(f"{ip}_{salt}".encode()).hexdigest()[:12]
    
    redacted = re.sub(r'(?:\d{1,3}\.){3}\d{1,3}', hash_ip, redacted)
    return redacted

clean_sample = sanitize_telemetry_payload("User bob@corp.com failed login from 192.168.1.100")
print(f"Sanitized log: {clean_sample}")
```

---

## 8. Summary Cheatsheet & Lookup Table

| Production Problem | Root Cause | Architectural Solution | Key Syntax / API |
|---|---|---|---|
| **Training-Serving Skew** | Features computed differently in batch vs online inference | Centralized Feature Store with point-in-time joins | `fe.create_table()`, `fe.write_table()` |
| **Model Inauditability** | Unversioned datasets used during training | Delta Lake Time Travel + MLflow Dataset Logging | `spark.read.option("versionAsOf", N)`, `mlflow.log_input()` |
| **Stale RAG Context** | Knowledge base changes but vector index is static | Delta Sync Vector Search with Triggered/Continuous sync | `vsc.create_delta_sync_index()`, `index.sync()` |
| **Severe Class Imbalance** | 99.9% benign security telemetry hides 0.1% attacks | Synthetic edge case generation + Stratified splitting | `np.histogram()`, `sklearn.model_selection.train_test_split(stratify=y)` |
| **Silent Performance Drop** | User behaviors or telemetry schemas shift over time | Population Stability Index (PSI) + Lakehouse Monitoring | `calculate_psi()`, `create_monitor()` |
| **Compliance Audit Risk** | Unlogged AI automated actions in production | Immutable Delta Lake Decision Audit Table | `clusterBy("timestamp", "model_version")` |
