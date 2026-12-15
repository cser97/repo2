# Fabric Guide: 01 Fabric Ddl And Ingestion
================================================================================

### 1.1 Create Delta Table with Liquid Clustering & Table Properties
Use this DDL when creating a new Bronze/Silver/Gold Delta table that needs fast filtering without rigid folder partitioning or manual skew management. `CLUSTER BY` dynamically groups data on up to 4 columns as data arrives, while `TBLPROPERTIES` enables row-level Change Data Feed (`CDF`) plus automatic write optimization and small-file compaction. The underscore-prefixed audit columns capture lineage and pipeline run context for debugging and backfills.

```sql
# %sql
# In Microsoft Fabric Lakehouse Spark SQL:
"""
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
"""
print("Delta table DDL with Liquid Clustering defined.")
```

---

### 1.2 Out-of-line Unenforced Primary & Foreign Key Metadata Hints
Microsoft Fabric allows declaring `NOT ENFORCED` constraints. While Spark does not validate them on write, the
**Polaris / Power BI Direct Lake Query Optimizer** uses them to eliminate redundant joins and speed up
aggregations.

```sql
# %sql
"""
-- Out-of-line Unenforced Primary Key
ALTER TABLE dbo.sales_transactions 
ADD CONSTRAINT PK_SalesTransactions PRIMARY KEY (transaction_id) NOT ENFORCED;

-- Out-of-line Unenforced Foreign Key
ALTER TABLE dbo.sales_transactions 
ADD CONSTRAINT FK_Sales_Customer FOREIGN KEY (customer_id) REFERENCES dbo.dim_customer(customer_id) NOT ENFORCED;
"""
print("Unenforced constraints applied for Direct Lake query optimization.")
```

---

### 1.3 Create Warehouse Table with IDENTITY Column and Primary Key (T-SQL)
Use this pattern in Fabric Data Warehouse when building dimension tables that need stable, engine-managed surrogate keys decoupled from source system IDs. `IDENTITY(1,1)` auto-generates unique sequential integers on insert, and the `NOT ENFORCED` primary key gives the query optimizer cardinality metadata without slowing down loads with write-time uniqueness checks.

```python
# Synapse Data Warehouse T-SQL:
"""
CREATE TABLE dbo.dim_customer (
    customer_sk INT IDENTITY(1,1) NOT NULL,
    customer_id VARCHAR(50) NOT NULL,
    customer_name VARCHAR(100),
    email VARCHAR(100),
    is_current BIT
);

ALTER TABLE dbo.dim_customer 
ADD CONSTRAINT PK_DimCustomer PRIMARY KEY (customer_sk) NOT ENFORCED;
"""
print("Warehouse table with IDENTITY surrogate key created.")
```

---

---
## 2. File Ingestion Syntaxes (`COPY INTO` & Auto Loader)

### 2.1 Idempotent Bulk File Ingestion (`COPY INTO`)
Use `COPY INTO` for scheduled bulk loads from OneLake/ADLS where rerunning the job must not insert duplicate rows. Delta tracks every previously ingested file path inside `_delta_log`, so retries only load new arrivals. Setting `mergeSchema` lets the table absorb newly added columns automatically, and `ignoreChanges` skips warnings if source files are overwritten or removed.

```sql
# %sql
"""
COPY INTO dbo.sales_transactions
FROM 'abfss://ws-contoso@onelake.dfs.fabric.microsoft.com/lakehouse.Lakehouse/Files/raw/sales/'
FILEFORMAT = 'PARQUET'
COPY_OPTIONS (
    'mergeSchema' = 'true',
    'ignoreChanges' = 'true'
);
"""
print("COPY INTO command ready.")
```

---

### 2.2 Auto Loader Stream-Batch Ingestion (`cloudFiles`)
Use Auto Loader when landing folders grow large and full directory listings become slow or expensive on scheduled runs. `cloudFiles` tracks discovered files and inferred schema inside `checkpointLocation` and `schemaLocation`, while sending malformed fields to `_rescued_data` instead of failing the batch. Using `trigger(availableNow=True)` drains all pending files incrementally and then shuts down the job like a batch pipeline.

```python
# PySpark Auto Loader Ingestion:
# from pyspark.sql.functions import col, current_timestamp, input_file_name

def run_autoloader_stream(spark, source_path, checkpoint_path, target_table):
    raw_stream = (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", f"{checkpoint_path}/schema")
        .option("cloudFiles.rescuedDataColumn", "_rescued_data") # Captures corrupted records
        .load(source_path)
        .withColumn("_source_file", input_file_name())
        .withColumn("_load_timestamp", current_timestamp())
    )
    
    query = (
        raw_stream.writeStream
        .format("delta")
        .outputMode("append")
        .option("checkpointLocation", f"{checkpoint_path}/write")
        .trigger(availableNow=True) # Process all pending files as a batch and stop
        .toTable(target_table)
    )
    return query

print("Auto Loader stream-batch pattern defined.")
```

---

### 2.3 Malformed Parsing Reader Modes (`PERMISSIVE` with `_corrupt_record`)
Use `PERMISSIVE` mode when ingesting messy CSV or JSON files so a single malformed row does not crash the entire pipeline. Spark routes any unparseable raw line into the `_corrupt_record` string column while still loading valid rows normally. Inspect and quarantine non-null `_corrupt_record` rows before writing downstream, or that extra column will break strict schema expectations.

```python
def read_with_quarantine_mode(spark, path):
    df_legacy = (
        spark.read.format("csv")
        .option("header", "true")
        .option("mode", "PERMISSIVE")
        .option("columnNameOfCorruptRecord", "_corrupt_record")
        .load(path)
    )
    return df_legacy

print("PERMISSIVE corrupt record reader mode configured.")
```

---

### 2.4 Event Time Windowing & Watermarking (Structured Streaming)
Use event-time watermarking when streaming sensor or app events arrive late or out of order due to network lag. `withWatermark("timestamp", "2 minutes")` tells Spark to hold each 5-minute aggregation window open for 2 extra minutes past the latest seen event time before finalizing the output. Events arriving later than the watermark are dropped, which keeps streaming memory bounded instead of growing forever.

```python
# from pyspark.sql.functions import avg, window

def aggregate_streaming_windows(df_stream):
    df_windowed = (
        df_stream
        .withWatermark("timestamp", "2 minutes")
        .groupBy(
            window("timestamp", "5 minutes"),
            "store_id"
        )
        .agg(avg("temperature").alias("avg_temp"))
    )
    return df_windowed

print("Event-time watermarking logic defined.")
```

---

---
## 3. Database & Real-Time Ingestion (JDBC & EventHubs)

### 3.1 Parallel Relational Database Ingestion via JDBC
Use parallel JDBC reads when pulling large SQL tables so Spark does not funnel the entire extract through a single executor connection. Supplying `partitionColumn`, `lowerBound`, `upperBound`, and `numPartitions` splits the numeric key range into 16 concurrent queries across workers. Pick a uniformly distributed, indexed integer column — skewed IDs still leave one worker stuck with most of the data, and too many partitions can overload the source database.

```python
def read_jdbc_parallel(spark, db_password):
    df_jdbc = (
        spark.read.format("jdbc")
        .option("url", "jdbc:sqlserver://sql-prod.database.windows.net:1433;databaseName=SalesDB")
        .option("dbtable", "sales.Orders")
        .option("user", "sqladmin")
        .option("password", db_password)
        # Parallel Read Partitioning
        .option("partitionColumn", "OrderID")
        .option("lowerBound", 1)
        .option("upperBound", 10000000)
        .option("numPartitions", 16)
        .load()
    )
    return df_jdbc

print("Parallel JDBC ingestion logic defined.")
```

---
