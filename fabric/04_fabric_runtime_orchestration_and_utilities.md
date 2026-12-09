# 🔷 Microsoft Fabric Guide 4: Runtime Configuration, mssparkutils & Orchestration
================================================================================

# 🔷 Microsoft Fabric Guide 4: Runtime Configuration, mssparkutils & Orchestration

A production reference for session hardware sizing (`%%configure`), Adaptive Query Execution (AQE), dynamic
ABFSS path resolution, Azure Key Vault secret retrieval, child notebook orchestration
(`mssparkutils.notebook.run`), and concurrency isolation.

---
## 1. Hardware Sizing & Software Tuning

### 1.1 Session Hardware Sizing (`%%configure` Magic)
Must be placed in the **very first cell** of the notebook before the Spark session initializes. Changes take
effect on JVM startup.

```python
# %%configure
# {
#     "driverCores": 4,
#     "driverMemory": "28g",
#     "executorCores": 4,
#     "executorMemory": "28g",
#     "conf": {
#         "spark.executor.instances": "8",
#         "spark.sql.parquet.vorder.enabled": "true",
#         "spark.microsoft.delta.optimizeWrite.enabled": "true",
#         "spark.microsoft.delta.autoCompact.enabled": "true"
#     }
# }
print("%%configure template defined.")
```

---

### 1.2 Runtime Software Tuning (`spark.conf.set`)
Configured mid-session to tune Adaptive Query Execution (AQE) and shuffle partitions.

```python
def apply_runtime_spark_tuning(spark):
    # Adaptive Query Execution for dynamic partition coalescing and skew join resolution
    spark.conf.set("spark.sql.adaptive.enabled", "true")
    spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
    spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
    
    # Tune shuffle partitions (lower from default 200 to 16-32 for medium workloads)
    spark.conf.set("spark.sql.shuffle.partitions", "16")
    
    # Consistent UTC timestamps
    spark.conf.set("spark.sql.session.timeZone", "UTC")

print("Runtime Spark software tuning function ready.")
```

---

---
## 2. Fabric Utilities (`mssparkutils` / `notebookutils`) & Secrets

### 2.1 Dynamic Environment Metadata & Medallion Paths
Retrieves Workspace and Lakehouse IDs dynamically without hardcoding environment GUIDs.

```python
def resolve_lakehouse_paths(mssparkutils):
    WORKSPACE_ID = mssparkutils.metadata.getWorkspaceId()
    LAKEHOUSE_ID = mssparkutils.metadata.getLakehouseId()
    
    BASE_PATH = f"abfss://{WORKSPACE_ID}@onelake.dfs.fabric.microsoft.com/{LAKEHOUSE_ID}"
    
    paths = {
        "bronze": f"{BASE_PATH}/Files/bronze",
        "silver": f"{BASE_PATH}/Tables/silver",
        "gold": f"{BASE_PATH}/Tables/gold",
        "checkpoints": f"{BASE_PATH}/Files/checkpoints"
    }
    return paths

print("Dynamic OneLake Medallion path resolver defined.")
```

---

### 2.2 Secure Credential Management via Azure Key Vault

```python
def fetch_db_secret(mssparkutils, vault_url, secret_name):
    # Retrieves secret securely without logging plaintext credentials
    secret_value = mssparkutils.credentials.getSecret(vault_url, secret_name)
    return secret_value

print("Azure Key Vault secret retrieval helper defined.")
```

---

### 2.3 OneLake Fast Copy File System Operations
High-speed serverless file movement across OneLake directories.

```python
def copy_raw_to_archive(mssparkutils, raw_path, archive_path):
    files = mssparkutils.fs.ls(raw_path)
    # Fast copy runs server-side in OneLake without pulling data through Spark driver
    mssparkutils.fs.fastcp(raw_path, archive_path, recurse=True)
    return len(files)

print("OneLake Fast Copy helper configured.")
```

---

---
## 3. Production Notebook Lifecycle & Orchestration

### 3.1 Child Notebook Programmatic Orchestration
Spawns child pipeline notebooks with parameters and captures exit payloads.

```python
def execute_child_pipeline(mssparkutils, child_name, params_dict):
    # Syntax: mssparkutils.notebook.run(notebook_path, timeout_seconds, arguments_dict)
    exit_payload = mssparkutils.notebook.run(child_name, 3600, params_dict)
    return exit_payload

print("Child notebook execution orchestrator defined.")
```

---

### 3.2 Defensive Pre-Execution Guard & Exit Payloads
Gracefully skips processing when input files are empty, and returns structured JSON exit status to Azure Data
Factory / Fabric Pipelines.

```python
import json
from datetime import datetime

def guard_and_exit(mssparkutils, raw_path, pipeline_run_id, batch_id):
    files = mssparkutils.fs.ls(raw_path)
    if not any(f.size > 0 for f in files):
        mssparkutils.notebook.exit(json.dumps({"status": "SKIPPED", "message": "No input files found."}))
        return
    
    # Successful execution payload:
    result = {
        "status": "SUCCESS",
        "pipeline_run_id": pipeline_run_id,
        "batch_id": batch_id,
        "completion_time": str(datetime.now())
    }
    mssparkutils.notebook.exit(json.dumps(result))

print("Defensive pre-execution guard & exit payload logic defined.")
```

---

---
## 4. High Concurrency Spark Session Optimization

### 4.1 Thread-Safe Dynamic Temporary Views (Preventing Collisions)
In Fabric High Concurrency mode, concurrent notebook sessions share the same Spark JVM. Static view names
overwrite each other. Use UUID-suffixed view names to guarantee thread safety.

```python
import uuid

def create_threadsafe_view(spark, df, base_name="temp_sales"):
    unique_id = str(uuid.uuid4())[:8]
    temp_view_name = f"{base_name}_{unique_id}"
    df.createOrReplaceTempView(temp_view_name)
    print(f"Registered thread-safe view: {temp_view_name}")
    return temp_view_name

print("Thread-safe dynamic view generator configured.")
```

---

### 4.2 Isolated Physical Staging Tables in OneLake

```python
def write_isolated_staging_table(mssparkutils, df, target_lakehouse="lh_sales_bronze"):
    notebook_name = mssparkutils.notebook.entryPoint().getName().replace(" ", "_").lower()
    staging_table = f"stg_sales_{notebook_name}"
    
    df.write \
      .format("delta") \
      .mode("overwrite") \
      .saveAsTable(f"{target_lakehouse}.{staging_table}")
    print(f"Written isolated staging table: {target_lakehouse}.{staging_table}")

print("Isolated physical staging writer configured.")
```

---
