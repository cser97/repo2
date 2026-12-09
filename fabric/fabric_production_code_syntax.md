# Microsoft Fabric Production Code Syntax & Revision Guide
================================================================================

A comprehensive, single-source code syntax cheat sheet for data engineers writing 
production-grade PySpark, Spark SQL, and T-SQL in Microsoft Fabric & Delta Lake.

---

### Section Index & Table of Contents

#### 1. Table DDL, Liquid Clustering & Constraints Syntax
* **[1.A. Create Delta Table with Liquid Clustering & Table Properties](#a-create-delta-table-with-
  liquid-clustering--table-properties)**
* **[1.B. Out-of-line Unenforced Primary Key metadata hint](#b-out-of-line-unenforced-primary-key-metadata-hint)**
* **[1.C. Out-of-line Unenforced Foreign Key metadata hint](#c-out-of-line-unenforced-foreign-key-metadata-hint)**
* **[1.D. Create Warehouse Table with IDENTITY Column and Primary Key](#d-create-warehouse-table-
  with-identity-column-and-primary-key)**

#### 2. File Ingestion Syntaxes (COPY INTO & Auto Loader)
* **[2.A. Idempotent Bulk File Ingestion (COPY INTO)](#a-idempotent-bulk-file-ingestion-copy-into)**
* **[2.B. Auto Loader Stream-Batch Ingestion (cloudFiles)](#b-auto-loader-stream-batch-ingestion-cloudfiles)**
* **[2.C. Malformed Parsing Reader Modes (PERMISSIVE with _corrupt_record)](#c-malformed-parsing-
  reader-modes-permissive-with-_corrupt_record)**
* **[2.D. Unstructured Binary File Ingestion (PDFs / Images)](#d-unstructured-binary-file-ingestion-pdfs--images)**
* **[2.E. Event Time Windowing & Watermarking (Structured Streaming)](#e-event-time-windowing--
  watermarking-structured-streaming)**

#### 3. Database & Real-Time Ingestion Syntaxes (JDBC & EventHubs)
* **[3.A. Parallel Relational DB Ingestion via JDBC](#a-parallel-relational-db-ingestion-via-jdbc)**
* **[3.B. Real-Time Streaming Ingestion (Kafka / EventHubs)](#b-real-time-streaming-ingestion-kafka--eventhubs)**

#### 4. Advanced SQL Transformations, CTEs, Windowing & Quarantining
* **[4.A. Common Table Expression (CTE) Syntax](#a-common-table-expression-cte-syntax)**
* **[4.B. Windowed Deduplication (Selecting latest row per business key)](#b-windowed-deduplication-
  selecting-latest-row-per-business-key)**
* **[4.C. Data Quality Dead-Letter Quarantining (Split Stream in Pure SQL)](#c-data-quality-dead-
  letter-quarantining-split-stream-in-pure-sql)**

#### 5. Atomic Upserts (MERGE INTO) & CDC Reconciliation Syntaxes
* **[5.A. Atomic SCD Type 1 Upsert Syntax](#a-atomic-scd-type-1-upsert-syntax)**
* **[5.B. Slowly Changing Dimension Type 2 (SCD Type 2) 2-Step Syntax](#b-slowly-changing-dimension-
  type-2-scd-type-2-2-step-syntax)**
* **[5.C. CDC Stream MERGE (Handling DML Operations)](#c-cdc-stream-merge-reconciliation-handling-
  delete-update-insert)**
* **[5.D. Query Native Delta Change Data Feed (CDF)](#d-query-native-delta-change-data-feed-cdf)**

#### 6. Query Plan Inspection (EXPLAIN) & Metadata Commands Syntax
* **[6.A. Inspect PySpark Query Execution Plan (DAG)](#a-inspect-pyspark-query-execution-plan-dag)**
* **[6.B. SQL Query Execution Plan Syntax](#b-sql-query-execution-plan-syntax)**
* **[6.C. Metadata Inspection Commands](#c-metadata-inspection-commands)**

#### 7. Time Travel, Versioning & Table Disaster Recovery Syntax
* **[7.A. Inspect Table History & Commit Versions](#a-inspect-table-history--commit-versions)**
* **[7.B. Query Historical Version (Time Travel by Version Number)](#b-query-historical-version-
  time-travel-by-version-number)**
* **[7.C. Query Historical Version (Time Travel by Timestamp)](#c-query-historical-version-time-travel-by-timestamp)**
* **[7.D. Table Disaster Recovery (Instant Rollback)](#d-table-disaster-recovery-instant-rollback-
  to-previous-commit-version)**

#### 8. Table Maintenance, Performance Tuning & Vacuuming Syntax
* **[8.A. Direct Lake Power BI V-Order Activation](#a-direct-lake-power-bi-v-order-activation)**
* **[8.B. File Compaction & Liquid Clustering Re-indexing](#b-file-compaction--liquid-clustering-re-indexing)**
* **[8.C. Legacy Z-Order Compaction Syntax](#c-legacy-z-order-compaction-syntax)**
* **[8.D. Vacuum Storage Cleanup (Deleting Old Files)](#d-vacuum-storage-cleanup-deleting-
  unreferenced-files-older-than-7-days)**
* **[8.E. Emergency Zero-Retention Vacuum Override Syntax](#e-emergency-zero-retention-vacuum-override-syntax)**

#### 9. Fabric Utilities (mssparkutils), Child Notebook Orchestration & Secrets
* **[9.A. Environment & Workspace Metadata Retrieval](#a-environment--workspace-metadata-retrieval)**
* **[9.B. Secret Retrieval from Azure Key Vault](#b-secret-retrieval-from-azure-key-vault)**
* **[9.C. Programmatic Child Notebook Orchestration](#c-programmatic-child-notebook-orchestration)**
* **[9.D. File System Operations](#d-file-system-operations)**
* **[9.E. Session-Level Spark Hardware Sizing (%%configure magic)](#e-session-level-spark-hardware-
  sizing-configure-magic)**
* **[9.F. Passing Workspace / Session Variables into Spark SQL Cells](#f-passing-workspace--session-
  variables-into-spark-sql-cells)**

#### 10. Data Masking & UDF Syntax (Security vs. Transformation)
* **[10.A. Engine-Level Dynamic Data Masking (DDM) Syntax in SQL](#a-engine-level-dynamic-data-
  masking-ddm-syntax-in-sql)**
* **[10.B. PySpark User Defined Function (UDF) Transformation Syntax](#b-pyspark-user-defined-
  function-udf-transformation-syntax)**
* **[10.C. Dynamic Schema Alignment Across Evolving Source DataFrames](#c-dynamic-schema-alignment-
  across-evolving-source-dataframes)**
* **[10.D. SQL Endpoint / Synapse Warehouse Row-Level Security (RLS) (T-SQL)](#d-sql-endpoint--
  synapse-warehouse-row-level-security-rls-t-sql)**

#### 11. Production Notebook Lifecycle & Orchestration Syntaxes
* **[11.A. Parameter Extraction & Logger Setup](#a-parameter-extraction--logger-setup)**
* **[11.B. Defensive Pre-Execution Guard](#b-defensive-pre-execution-guard)**
* **[11.C. Data Factory Exit Payload](#c-data-factory-exit-payload)**

#### 12. High Concurrency Spark Session Optimization (Preventing Collisions)
* **[12.A. Thread-Safe Dynamic Session View Names (Pattern A)](#a-thread-safe-dynamic-session-view-names-pattern-a)**
* **[12.B. Isolated Physical Staging Tables (Pattern B)](#b-isolated-physical-staging-tables-pattern-b)**

---

## 1. Table DDL, Liquid Clustering & Constraints Syntax


### A. Create Delta Table with Liquid Clustering & Table Properties

```sql
CREATE TABLE IF NOT EXISTS dbo.sales_transactions (
    transaction_id STRING NOT NULL,
    store_id STRING NOT NULL,
    customer_id STRING,
    amount DOUBLE,
    transaction_date DATE,
    transaction_timestamp TIMESTAMP,
    
    -- Operational Metadata Columns
    _source_file STRING,
    _load_timestamp TIMESTAMP,
    _last_updated_timestamp TIMESTAMP,
    _pipeline_run_id STRING
)
USING DELTA
CLUSTER BY (store_id, transaction_date)
TBLPROPERTIES (
    'delta.enableChangeDataFeed' = 'true',        -- Enables row-level CDC tracking
    'delta.autoOptimize.optimizeWrite' = 'true',  -- Prevents small file writes
    'delta.autoOptimize.autoCompact' = 'true'     -- Auto-compacts small files
);
```


### B. Out-of-line Unenforced Primary Key metadata hint

```sql
-- For Polaris/Power BI Query Optimizer
ALTER TABLE dbo.sales_transactions 
ADD CONSTRAINT PK_SalesTransactions PRIMARY KEY (transaction_id) NOT ENFORCED;
```


### C. Out-of-line Unenforced Foreign Key metadata hint

```sql
ALTER TABLE dbo.sales_transactions 
ADD CONSTRAINT FK_Sales_Customer FOREIGN KEY (customer_id) REFERENCES dbo.dim_customer(customer_id) NOT ENFORCED;
```


### D. Create Warehouse Table with IDENTITY Column and Primary Key

```sql
CREATE TABLE dbo.dim_customer (
    customer_sk INT IDENTITY(1,1) NOT NULL,
    customer_id VARCHAR(50) NOT NULL,
    customer_name VARCHAR(100),
    email VARCHAR(100),
    is_current BIT
);

-- Apply Primary Key constraint on the surrogate key
ALTER TABLE dbo.dim_customer 
ADD CONSTRAINT PK_DimCustomer PRIMARY KEY (customer_sk) NOT ENFORCED;
```

---

## 2. File Ingestion Syntaxes (`COPY INTO` & Auto Loader)


### A. Idempotent Bulk File Ingestion (COPY INTO)

```sql
COPY INTO dbo.sales_transactions
FROM 'abfss://ws-contoso@onelake.dfs.fabric.microsoft.com/lakehouse.Lakehouse/Files/raw/sales/'
FILEFORMAT = 'PARQUET'
COPY_OPTIONS (
    'mergeSchema' = 'true',
    'ignoreChanges' = 'true'
);
```


### B. Auto Loader Stream-Batch Ingestion (cloudFiles)

```python
from pyspark.sql.functions import col, current_timestamp, input_file_name

raw_stream = (
    spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "Files/checkpoints/sales_schema")
    .option("cloudFiles.rescuedDataColumn", "_rescued_data") -- Captures corrupted records
    .load("Files/raw/sales/")
    .withColumn("_source_file", input_file_name())
    .withColumn("_load_timestamp", current_timestamp())
)

query = (
    raw_stream.writeStream
    .format("delta")
    .outputMode("append")
    .option("checkpointLocation", "Files/checkpoints/sales_write")
    .trigger(availableNow=True) -- Process pending files and shut down cluster
    .toTable("dbo.sales_transactions")
)
query.awaitTermination()
```


### C. Malformed Parsing Reader Modes (PERMISSIVE with _corrupt_record)

```python
df_legacy = (
    spark.read.format("csv")
    .option("header", "true")
    .option("mode", "PERMISSIVE")
    .option("columnNameOfCorruptRecord", "_corrupt_record")
    .load("Files/raw/legacy_csv/")
)
```


### D. Unstructured Binary File Ingestion (PDFs / Images)

```python
df_binary = (
    spark.read.format("binaryFile")
    .option("pathGlobFilter", "*.pdf")
    .option("recursiveFileLookup", "true")
    .load("Files/raw/documents/")
)
```


### E. Event Time Windowing & Watermarking (Structured Streaming)

```python
# Handles network lag by delaying window closure by a 2-minute watermark
from pyspark.sql.functions import avg, window

df_windowed = (
    df_stream
    .withWatermark("timestamp", "2 minutes")
    .groupBy(
        window("timestamp", "5 minutes"),
        "store_id"
    )
    .agg(avg("temperature").alias("avg_temp"))
)
```

---

## 3. Database & Real-Time Ingestion Syntaxes (JDBC & EventHubs)


### A. Parallel Relational DB Ingestion via JDBC

```python
# SQL Server / Oracle / Postgres parallel ingestion
db_password = mssparkutils.credentials.getSecret("MyVault", "DBPassword")

df_jdbc = (
    spark.read.format("jdbc")
    .option("url", "jdbc:sqlserver://sql-prod.database.windows.net:1433;databaseName=SalesDB")
    .option("dbtable", "sales.Orders")
    .option("user", "sqladmin")
    .option("password", db_password)
    # Parallel Read Partitioning Settings
    .option("partitionColumn", "OrderID")
    .option("lowerBound", 1)
    .option("upperBound", 10000000)
    .option("numPartitions", 16)
    .load()
)
```


### B. Real-Time Streaming Ingestion (Kafka / EventHubs)

```python
eh_connection_string = mssparkutils.credentials.getSecret("MyVault", "EventHubConnectionString")
eh_config = {'eventhubs.connectionString': spark._jvm.org.apache.spark.eventhubs.EventHubsUtils.encrypt(eh_connection_string)}

df_stream = (
    spark.readStream.format("eventhubs").options(**eh_config).load()
    .select(F.col("body").cast("string").alias("payload"), F.current_timestamp().alias("_load_timestamp"))
)
```

---

## 4. Advanced SQL Transformations, CTEs, Windowing & Quarantining


### A. Common Table Expression (CTE) Syntax

```sql
WITH MonthlyMetrics AS (
    SELECT 
        store_id,
        DATE_TRUNC('month', transaction_date) AS sales_month,
        SUM(amount) AS monthly_revenue
    FROM dbo.sales_transactions
    GROUP BY store_id, DATE_TRUNC('month', transaction_date)
)
SELECT * FROM MonthlyMetrics WHERE monthly_revenue > 100000;
```


### B. Windowed Deduplication (Selecting latest row per business key)

```sql
SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY _load_timestamp DESC) AS rn
    FROM dbo.sales_transactions
) WHERE rn = 1;
```


### C. Data Quality Dead-Letter Quarantining (Split Stream in Pure SQL)

```sql
INSERT INTO quarantine.invalid_sales
SELECT 
    transaction_id, store_id, amount,
    CASE 
        WHEN transaction_id IS NULL THEN 'NULL_TRANSACTION_ID'
        WHEN amount <= 0 THEN 'INVALID_AMOUNT'
        ELSE 'UNKNOWN_FAILURE'
    END AS _quarantine_reason,
    CURRENT_TIMESTAMP() AS _quarantine_timestamp
FROM dbo.sales_transactions
WHERE transaction_id IS NULL OR amount <= 0;
```

---

## 5. Atomic Upserts (`MERGE INTO`) & CDC Reconciliation Syntaxes


### A. Atomic SCD Type 1 Upsert Syntax

```sql
MERGE INTO dbo.target_table AS target
USING dbo.source_table AS source
ON target.key1 = source.key1
WHEN MATCHED THEN
    UPDATE SET 
        target.col1 = source.col1,
        target.col2 = source.col2,
        target.modified_time = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN
    INSERT (key1, col1, col2, created_time, modified_time)
    VALUES (source.key1, source.col1, source.col2, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());
```


### B. Slowly Changing Dimension Type 2 (SCD Type 2) 2-Step Syntax

SCD Type 2 tracks historical changes by keeping old records (marked as expired) and adding new ones (marked as current).

#### Why use two queries (UPDATE/MERGE + INSERT)?
1. A single query cannot UPDATE a matching row AND INSERT a new version of it at the same time
   (since each source row matches only once).
2. To use a single MERGE, the source data must be doubled (using UNION ALL) so it can match twice:
   once to expire, and once to insert a new row.
3. Using two separate steps (UPDATE/MERGE to expire, then INSERT to add) is the standard, cleaner,
   and more readable production pattern.

#### Example Table States: Alice moves from Paris to London

**Source Data (New Update):**
| CustomerID | CustomerName | City |
| :--- | :--- | :--- |
| C1 | Alice | London |

**Target Table BEFORE (Old state is active):**
| CustomerID | CustomerName | City | start_date | end_date | is_current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| C1 | Alice | Paris | 2026-01-01 | NULL | 1 |

**Target Table AFTER (Old row is expired, new row is inserted):**
| CustomerID | CustomerName | City | start_date | end_date | is_current |
| :--- | :--- | :--- | :--- | :--- | :--- |
| C1 | Alice | Paris | 2026-01-01 | 2026-08-24 | 0 |
| C1 | Alice | London | 2026-08-25 | NULL | 1 |

```sql
-- Option 1: Standard UPDATE + INSERT Syntax (T-SQL / Synapse Warehouse)
-- Step 1: Expire matching active records in target where values have changed
UPDATE target
SET 
    target.is_current = 0, 
    target.end_date = CAST(GETDATE() - 1 AS DATE)
FROM dbo.dim_customer AS target
INNER JOIN staging.stg_customer AS source 
    ON target.CustomerID = source.CustomerID
WHERE target.is_current = 1 
  AND (target.CustomerName <> source.CustomerName OR target.City <> source.City);

-- Step 2: Insert new/changed active records of the customers
INSERT INTO dbo.dim_customer (CustomerID, CustomerName, City, start_date, end_date, is_current)
SELECT source.CustomerID, source.CustomerName, source.City, CAST(GETDATE() AS DATE), NULL, 1
FROM staging.stg_customer AS source
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.dim_customer d 
    WHERE d.CustomerID = source.CustomerID AND d.is_current = 1
);
```

```sql
-- Option 2: MERGE + INSERT Syntax (Spark SQL / Delta Lake)
-- Step 1: Expire changed records using a simple MERGE statement (No UNION ALL)
MERGE INTO dbo.dim_customer AS target
USING staging.stg_customer AS source
ON target.CustomerID = source.CustomerID
WHEN MATCHED 
  AND target.is_current = 1 
  AND (target.CustomerName <> source.CustomerName OR target.City <> source.City)
THEN
    UPDATE SET 
        target.is_current = 0, 
        target.end_date = CAST(GETDATE() - 1 AS DATE);

-- Step 2: Insert new active versions of the records
INSERT INTO dbo.dim_customer (CustomerID, CustomerName, City, start_date, end_date, is_current)
SELECT 
    source.CustomerID, 
    source.CustomerName, 
    source.City, 
    CAST(GETDATE() AS DATE), 
    NULL, 
    1
FROM staging.stg_customer AS source
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.dim_customer d 
    WHERE d.CustomerID = source.CustomerID AND d.is_current = 1
);
```


### C. CDC Stream MERGE Reconciliation (Handling DELETE, UPDATE, INSERT)

```sql
MERGE INTO dbo.target_table AS target
USING dbo.source_table AS source
ON target.key1 = source.key1
WHEN MATCHED AND source.cdc_op IN ('delete', 'DELETE', 'd', '1') THEN
    DELETE
WHEN MATCHED AND source.cdc_op IN ('update_postimage', 'UPDATE', 'u', '4', 'insert', 'INSERT', 'c', '2') THEN
    UPDATE SET target.col1 = source.col1, target.modified_time = CURRENT_TIMESTAMP()
WHEN NOT MATCHED AND source.cdc_op NOT IN ('delete', 'DELETE', 'd', '1') THEN
    INSERT (key1, col1, col2, created_time, modified_time)
    VALUES (source.key1, source.col1, source.col2, CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP());
```


### D. Query Native Delta Change Data Feed (CDF)

```sql
SELECT * FROM table_changes('dbo.target_table', 1);
```

---

## 6. Query Plan Inspection (`EXPLAIN`) & Metadata Commands Syntax


### A. Inspect PySpark Query Execution Plan (DAG)

```python
query_df = spark.sql("SELECT col1, SUM(col2) FROM dbo.source_table GROUP BY col1")

# Show physical and logical plan (verifies predicate pushdown & join strategy)
query_df.explain(True)
```


### B. SQL Query Execution Plan Syntax

```sql
EXPLAIN EXTENDED 
SELECT col1, SUM(col2) 
FROM dbo.source_table 
WHERE created_time >= '2026-01-01' 
GROUP BY col1;
```


### C. Metadata Inspection Commands

```sql
DESCRIBE TABLE dbo.source_table;          -- Column names, data types, nullability
DESCRIBE EXTENDED dbo.source_table;       -- Schema + storage location, provider, properties
DESCRIBE DETAIL dbo.source_table;         -- Single row file count, size in bytes, partition columns
SHOW TABLES IN my_lakehouse;              -- List all active tables in lakehouse
SHOW COLUMNS IN dbo.source_table;         -- Column names list
SHOW PARTITIONS dbo.table_partitioned;    -- Show existing partition keys
```

---

## 7. Time Travel, Versioning & Table Disaster Recovery Syntax


### A. Inspect Table History & Commit Versions

```sql
DESCRIBE HISTORY dbo.sales_transactions;
```


### B. Query Historical Version (Time Travel by Version Number)

```sql
SELECT * FROM dbo.sales_transactions VERSION AS OF 3;
```


### C. Query Historical Version (Time Travel by Timestamp)

```sql
SELECT * FROM dbo.sales_transactions TIMESTAMP AS OF '2026-08-18 00:00:00';
```


### D. Table Disaster Recovery (Instant Rollback to Previous Commit Version)

```sql
RESTORE TABLE dbo.sales_transactions TO VERSION AS OF 2;
```

---

## 8. Table Maintenance, Performance Tuning & Vacuuming Syntax


### A. Direct Lake Power BI V-Order Activation

```sql
SET spark.sql.parquet.vorder.enabled = true;
```


### B. File Compaction & Liquid Clustering Re-indexing

```sql
OPTIMIZE dbo.sales_transactions;
```


### C. Legacy Z-Order Compaction Syntax

```sql
OPTIMIZE dbo.sales_transactions ZORDER BY (store_id, transaction_date);
```


### D. Vacuum Storage Cleanup (Deleting unreferenced files older than 7 days)

```sql
SET spark.databricks.delta.vacuum.parallelDelete.enabled = true;
VACUUM dbo.sales_transactions RETAIN 168 HOURS;
```


### E. Emergency Zero-Retention Vacuum Override Syntax

```sql
SET spark.databricks.delta.retentionDurationCheck.enabled = false;
VACUUM dbo.sales_transactions RETAIN 0 HOURS;
```

---

## 9. Fabric Utilities (`mssparkutils`), Child Notebook Orchestration & Secrets


### A. Environment & Workspace Metadata Retrieval

```python
from notebookutils import mssparkutils

WORKSPACE_ID = mssparkutils.metadata.getWorkspaceId()
LAKEHOUSE_ID = mssparkutils.metadata.getLakehouseId()
```


### B. Secret Retrieval from Azure Key Vault

```python
db_secret = mssparkutils.credentials.getSecret("https://myvault.vault.azure.net/", "DBPassword")
```


### C. Programmatic Child Notebook Orchestration

```python
# Syntax: mssparkutils.notebook.run("Notebook_Name", timeout_seconds, {parameters_dict})
child_exit_result = mssparkutils.notebook.run(
    "Child_Bronze_Ingestion", 
    3600, 
    {"SOURCE_SYSTEM": "SAP", "BATCH_ID": "BATCH_101"}
)
print(f"Child Notebook Returned Payload: {child_exit_result}")
```


### D. File System Operations

```python
files = mssparkutils.fs.ls("Files/raw/")
mssparkutils.fs.fastcp("Files/raw/", "Files/archive/", recurse=True) # High-speed OneLake fast copy
```


### E. Session-Level Spark Hardware Sizing (%%configure magic)

```python
# Must be declared in the first cell of a notebook before starting the session.
# Modifies immutable JVM-level configurations (cores, memory, instances, custom JARs).
# Note: programmatically changing these settings mid-session via spark.conf.set() will fail.

# %%configure
# {
#   "driverCores": 4,
#   "driverMemory": "28g",
#   "executorCores": 4,
#   "executorMemory": "28g",
#   "conf": {
#     "spark.executor.instances": "8",
#     "spark.sql.parquet.vorder.enabled": "true"
#   }
# }
```


### F. Passing Workspace / Session Variables into Spark SQL Cells

```sql
-- Set session variable in PySpark: spark.conf.set("vars.my_batch_id", BATCH_ID)
-- Access variable dynamically in SQL cell:
SELECT * FROM dbo.sales_transactions WHERE _batch_id = ${vars.my_batch_id};
```

---

## 10. Data Masking & UDF Syntax (Security vs. Transformation)


### A. Engine-Level Dynamic Data Masking (DDM) Syntax in SQL

```sql
-- Masks columns at query execution time
CREATE TABLE dbo.dim_customer_secure (
    customer_id INT,
    customer_name STRING,
    email STRING MASKED WITH (FUNCTION = 'email()'),
    ssn STRING MASKED WITH (FUNCTION = 'partial(2, "XXX-XX-", 4)'),
    credit_card STRING MASKED WITH (FUNCTION = 'default()')
);

-- Alter existing column to apply Dynamic Data Masking
ALTER TABLE dbo.dim_customer_secure 
ALTER COLUMN email ADD MASKED WITH (FUNCTION = 'email()');
```


### B. PySpark User Defined Function (UDF) Transformation Syntax

```python
from pyspark.sql.functions import udf
from pyspark.sql.types import StringType

@udf(returnType=StringType())
def mask_customer_id(val):
    return f"CUST-***{val[-4:]}" if val else None

# Apply custom transformation to a column
df_masked = df.withColumn("masked_id", mask_customer_id(F.col("customer_id")))
```


### C. Dynamic Schema Alignment Across Evolving Source DataFrames

```python
# Merges DataFrames with different columns, filling missing values with NULLs
combined_df = df_jan.unionByName(df_feb, allowMissingColumns=True)
```


### D. SQL Endpoint / Synapse Warehouse Row-Level Security (RLS) (T-SQL)

```sql
-- 1. Create a security lookup table in the warehouse
CREATE TABLE dbo.UserSecurity (
    UserEmail VARCHAR(100) NOT NULL,
    AllowedRegion VARCHAR(50) NOT NULL
);

-- 2. Create the security filter function (Inline Table-Valued Function)
-- Must use WITH SCHEMABINDING to prevent modifying referenced tables
CREATE FUNCTION Security.fn_securitypredicate(@Region AS VARCHAR(50))
    RETURNS TABLE
    WITH SCHEMABINDING
AS
    RETURN SELECT 1 AS fn_securitypredicate_result
           FROM dbo.UserSecurity
           WHERE UserEmail = USER_NAME() AND AllowedRegion = @Region;

-- 3. Apply the security policy to bind function to target table
CREATE SECURITY POLICY Security.SalesFilterPolicy
    ADD FILTERS PREDICATE Security.fn_securitypredicate(Region)
    ON dbo.SalesData
    WITH (STATE = ON);
```

---

## 11. Production Notebook Lifecycle & Orchestration Syntaxes


### A. Parameter Extraction & Logger Setup

```python
import sys, json, logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ProductionPipeline")

PIPELINE_RUN_ID = sys.argv[1] if len(sys.argv) > 1 else "MANUAL_RUN"
BATCH_ID = sys.argv[2] if len(sys.argv) > 2 else f"BATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
```


### B. Defensive Pre-Execution Guard

```python
RAW_PATH = "Files/raw/sales/"
files = mssparkutils.fs.ls(RAW_PATH)
if not any(f.size > 0 for f in files):
    mssparkutils.notebook.exit(json.dumps({"status": "SKIPPED", "message": "No input files."}))
```


### C. Data Factory Exit Payload

```python
mssparkutils.notebook.exit(json.dumps({
    "status": "SUCCESS", 
    "pipeline_run_id": PIPELINE_RUN_ID, 
    "batch_id": BATCH_ID, 
    "completion_time": str(datetime.now())
}))
```

---

## 12. High Concurrency Spark Session Optimization (Preventing Collisions)

When running multiple concurrent notebooks on a shared Spark session (High Concurrency Mode),
session-scoped temporary views share the same JVM
namespace and will overwrite each other. Use the following thread-safe syntax patterns:


### A. Thread-Safe Dynamic Session View Names (Pattern A)

```python
import uuid

# 1. Generate a thread-safe, short unique identifier
unique_id = str(uuid.uuid4())[:8]
temp_view_name = f"temp_sales_data_{unique_id}"

# 2. Register the temporary view with the unique name
df.createOrReplaceTempView(temp_view_name)

# 3. Query the dynamic view safely
df_transformed = spark.sql(f"SELECT * FROM {temp_view_name} WHERE total_amount > 100")
```


### B. Isolated Physical Staging Tables (Pattern B)

```python
# 1. Programmatically capture your unique notebook run name
notebook_name = mssparkutils.notebook.entryPoint().getName().replace(" ", "_").lower()
target_lakehouse = "lh_sales_bronze"
staging_table = f"stg_sales_{notebook_name}"

# 2. Write DataFrame as an isolated, physical Delta Table in OneLake
df.write \
  .format("delta") \
  .mode("overwrite") \
  .saveAsTable(f"{target_lakehouse}.{staging_table}")
```
