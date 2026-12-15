# Azure Databricks Playbook: 03 Partitioning, Performance Tuning & Streaming
================================================================================

A comprehensive, production-grade reference guide for physical data layout, query 
optimization, Adaptive Query Execution (AQE), Catalyst execution plans, and 
Structured Streaming architectures in Azure Databricks.

---

### Section Index & Table of Contents

#### 1. Physical Partitioning & Data Layout (Section 8)
* **[8.1. Physical Directory Partitioning (partitionBy)](#81-physical-directory-partitioning-partitionby)**
* **[8.2. Repartition vs. Coalesce Mechanics](#82-repartition-vs-coalesce-mechanics)**
* **[8.3. Dynamic Partition Overwrite Pattern](#83-dynamic-partition-overwrite-pattern)**
* **[8.4. Liquid Clustering (CLUSTER BY) Modern Architecture](#84-liquid-clustering-cluster-by-modern-architecture)**
* **[8.5. Partition vs. Cluster vs. Z-Order](#85-architecture-decision-matrix-partitioning-vs-clustering-vs-z-order)**

#### 2. Engine Performance Tuning & Optimization (Section 9)
* **[9.1. Catalyst Optimizer Pipeline & Explain Plans](#91-catalyst-optimizer-pipeline--explain-plans)**
* **[9.2. Broadcast Hash Join vs. Shuffle Sort-Merge Join](#92-broadcast-hash-join-vs-shuffle-sort-merge-join)**
* **[9.3. AQE Production Switches & Parameters](#93-adaptive-query-execution-aqe-production-parameters)**
* **[9.4. Caching & In-Memory Persistence Lifecycle](#94-caching--in-memory-persistence-lifecycle)**
* **[9.5. Shuffle Partition Right-Sizing Guidelines](#95-shuffle-partition-right-sizing-guidelines)**
* **[9.6. Photon Engine & 10-Point Checklist](#96-photon-vectorized-engine--10-point-performance-checklist)**

#### 3. Structured Streaming & Incremental Processing (Section 10)
* **[10.1. Streaming Core Architecture & Checkpoints](#101-structured-streaming-core-architecture--checkpoints)**
* **[10.2. Triggers: AvailableNow vs. ProcessingTime](#102-trigger-strategies-availablenow-vs-fixed-processingtime)**
* **[10.3. Watermarks & Stateful Window Aggregations](#103-watermarks--stateful-window-aggregations)**
* **[10.4. Event Hubs / Kafka Streaming Ingestion](#104-azure-event-hubs--kafka-streaming-ingestion-pattern)**
* **[10.5. Production Streaming Operational Checklist](#105-production-streaming-operational-checklist)**

---

## 1. Physical Partitioning & Data Layout (Section 8)

### 8.1. Physical Directory Partitioning (partitionBy)

#### Concept & Storage Mechanics
Physical partitioning creates separate subdirectories in cloud object storage 
(`abfss://.../table/month=2026-05/`) based on distinct column values. When a query 
filters on the partition column (`WHERE month = '2026-05'`), Spark applies 
**Partition Pruning**, skipping non-matching subdirectories entirely during the read.

#### Production PySpark Syntax
```python
from pyspark.sql import functions as F

# Write DataFrame physically partitioned by low-cardinality date column
(df_events.write
 .format("delta")
 .partitionBy("event_date")
 .mode("append")
 .saveAsTable("catalog_prod.silver.user_events"))

# Query benefiting from partition pruning (scans only matching directory)
df_filtered = spark.sql("""
    SELECT event_id, user_id, amount 
    FROM catalog_prod.silver.user_events 
    WHERE event_date = '2026-05-15'
""")
```

#### Production Decision Rules: When to Partition
* **Table Volume:** Apply only when the table size exceeds **1 TB**.
* **Cardinality:** The column must have low cardinality (< 1,000 distinct values, 
  e.g., `event_date`, `region`, `department`).
* **Partition Size:** Each individual partition directory should contain at 
  least **1 GB** of data.
* **Anti-Pattern Warning:** Never partition by high-cardinality keys (`user_id`, 
  `order_id`, `timestamp`). Doing so creates hundreds of thousands of tiny files 
  and directory paths, degrading cloud storage metadata and driver performance.

---

### 8.2. Repartition vs. Coalesce Mechanics

#### Conceptual Comparison & Execution Graph
Controlling partition counts directly impacts network shuffle I/O, executor task 
scheduling, and output file sizes.

| Feature | `df.repartition(N)` | `df.coalesce(N)` |
| :--- | :--- | :--- |
| **Shuffle Behavior** | Full network shuffle across all executors | No full shuffle; combines local partitions |
| **Partition Count** | Can increase OR decrease partition count | Can ONLY decrease partition count |
| **Data Distribution** | Rebalances rows uniformly via hash partitioning | Can produce unevenly sized partitions |
| **Primary Use Case** | Eliminating severe data skew before heavy joins | Merging output files before final write |

#### Production Code Syntax
```python
# Check current partition count
initial_partitions = df.rdd.getNumPartitions()

# Case 1: Increase partitions to parallelize intensive transformation
df_expanded = df.repartition(64)

# Case 2: Hash repartition on join key to eliminate data skew
df_keyed = df.repartition(32, "customer_id")

# Case 3: Merge small partitions down to 4 files before export (no shuffle)
df_compact = df.coalesce(4)

# Case 4: Single file export pattern (use strictly for small reports <1-2 GB)
(df.filter("report_month = '2026-05'")
 .coalesce(1)
 .write.format("csv")
 .option("header", "true")
 .save("/Volumes/catalog_prod/exports/monthly_summary/"))
```

---

### 8.3. Dynamic Partition Overwrite Pattern

#### Problem Statement: Static vs. Dynamic Overwrite
By default, Spark executes table overwrites in `static` mode. If a daily batch 
contains data for a single date (e.g. `2026-05-15`) and runs 
`df.write.mode("overwrite").partitionBy("date").saveAsTable(...)`, Spark drops 
the **entire table** or all existing partition directories.

#### Solution: Dynamic Overwrite Configuration
Dynamic partition overwrite ensures Spark deletes and replaces ONLY the 
specific partition directories present in the incoming micro-batch, preserving 
all historical dates.

#### Production Implementation
```python
# Step 1: Enable dynamic partition overwrite mode in session
spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")

# Step 2: Write batch data — only incoming partitions are touched
(df_incoming.write
 .format("delta")
 .partitionBy("load_date")
 .mode("overwrite")
 .saveAsTable("catalog_prod.silver.daily_transactions"))

# Step 3: SQL native syntax on partitioned Delta tables is dynamic by default
spark.sql("""
    INSERT OVERWRITE TABLE catalog_prod.silver.daily_transactions
    PARTITION (load_date)
    SELECT id, user_id, amount, load_date 
    FROM staging_transactions
""")
```

---

### 8.4. Liquid Clustering (CLUSTER BY) Modern Architecture

#### Overview & Databricks Runtime Evolution
Liquid Clustering (`CLUSTER BY`) is the next-generation table layout engine 
introduced in Databricks Runtime 13.3 LTS. It completely replaces traditional 
Hive partitioning (`partitionBy`) and manual `Z-ORDER BY` indexing.

#### Key Architectural Advantages
1. **No Over-Partitioning Traps:** Works efficiently across both high-cardinality 
   and low-cardinality columns without creating directory proliferation.
2. **Flexible Evolution:** You can alter clustering keys in-place without 
   rewriting table historical data.
3. **Data Skew Immunity:** Automatically balances storage file sizes to prevent 
   straggler tasks caused by uneven key distributions.

#### Production DDL & Management Syntax
```sql
-- Create table using Liquid Clustering on query filter keys
CREATE TABLE catalog_prod.silver.customer_interactions (
    interaction_id BIGINT,
    customer_id STRING,
    channel STRING,
    event_timestamp TIMESTAMP,
    payload STRING
)
USING DELTA
CLUSTER BY (customer_id, channel);

-- Trigger incremental clustering compaction (re-clusters newly appended data)
OPTIMIZE catalog_prod.silver.customer_interactions;

-- Non-destructive clustering key alteration (effective for future data writes)
ALTER TABLE catalog_prod.silver.customer_interactions 
CLUSTER BY (customer_id, event_timestamp);
```

---

### 8.5. Architecture Decision Matrix: Partitioning vs. Clustering vs. Z-Order

| Capability | Traditional Hive `partitionBy` | Delta `Z-ORDER BY` | Liquid Clustering (`CLUSTER BY`) |
| :--- | :--- | :--- | :--- |
| **Storage Structure** | Physical directory tree (`key=val/`) | Linear multidimensional Hilbert curve | Adaptive space-filling curve index |
| **Max Recommended Keys**| 1 to 2 low-cardinality keys | 2 to 4 high-cardinality keys | 1 to 4 keys of arbitrary cardinality |
| **Cardinality Handling**| Fails on high cardinality (>1,000) | Handles high cardinality well | Exceptional across all cardinalities |
| **Key Alteration** | Destructive: requires full rewrite | Requires re-running full OPTIMIZE | Non-destructive: instant metadata change |
| **Small File Risk** | High (creates tiny files per folder)| Low (managed via OPTIMIZE) | Zero (auto-managed target file sizes) |
| **Databricks Recommendation** | Legacy: use only for compatibility | Legacy: superseded on DBR 13.3+ | **Default Standard for all new tables** |

---

## 2. Engine Performance Tuning & Optimization (Section 9)

### 9.1. Catalyst Optimizer Pipeline & Explain Plans

#### The 4-Stage Optimization Lifecycle
Every SQL query and PySpark DataFrame transformation passes through the 4 
stages of the Catalyst Optimizer before execution:

1. **Analysis:** Unresolved Logical Plan verified against Catalog metadata.
2. **Logical Optimization:** Applies rule-based transformations:
   * **Constant Folding:** Evaluates static expressions (`1 + 1` $	o$ `2`).
   * **Predicate Pushdown:** Pushes `WHERE` filters directly down to file scans.
   * **Column Pruning:** Discards unreferenced columns early to minimize I/O.
3. **Physical Planning:** Generates multiple physical execution candidates and 
   uses a Cost-Based Optimizer (CBO) to choose the cheapest plan.
4. **Code Generation:** Compiles physical plan into Java bytecode via Whole-Stage 
   Code Generation (or C++ loops in Photon).

#### Diagnosing Execution DAGs via PySpark
```python
# Analyze complete execution stages and pushed filters
df_query = (spark.table("catalog_prod.silver.orders")
            .filter("order_date >= '2026-01-01'")
            .groupBy("customer_id")
            .agg(F.sum("amount").alias("total_spend")))

# Print concise, human-readable plan breakdown
df_query.explain("formatted")

# What to inspect in the execution output:
# 1. PushedFilters: Verifies whether predicates reached storage Parquet scans.
# 2. PartitionFilters: Verifies whether partition pruning was applied.
# 3. ReadFields: Confirms that unnecessary columns were pruned.
# 4. Exchange hashpartitioning: Highlights expensive shuffle stages.
```

---

### 9.2. Broadcast Hash Join vs. Shuffle Sort-Merge Join

#### Mechanics & Network Impact
* **SortMergeJoin (Default):** Both DataFrames are hashed and shuffled across the 
  cluster network by join key, written to shuffle disk files, sorted on executor 
  nodes, and joined. High network latency and disk I/O.
* **BroadcastHashJoin (Optimized):** The driver node collects the small lookup 
  table and broadcasts a read-only copy to all executor JVMs. Executors join 
  their local data partitions without any network shuffle.

#### Production Code Implementation
```python
from pyspark.sql import functions as F

# Fact table (large: billions of rows)
df_fact = spark.table("catalog_prod.silver.transactions")

# Dimension lookup table (small: <10 MB)
df_dim = spark.table("catalog_prod.silver.dim_regions")

# Explicit broadcast hint forces BroadcastHashJoin (bypasses shuffle entirely)
df_joined = df_fact.join(
    F.broadcast(df_dim),
    on="region_id",
    how="inner"
)

# Configure auto-broadcast threshold (default is 10 MB = 10485760 bytes)
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "20971520")  # 20 MB
```

---

### 9.3. Adaptive Query Execution (AQE) Production Parameters

#### Overview
Adaptive Query Execution (enabled by default in Databricks) continuously 
re-optimizes physical query execution plans at runtime based on actual stage 
completion metrics.

#### The 3 Core AQE Capabilities
1. **Dynamic Partition Coalescing:** Automatically collapses hundreds of small 
   post-shuffle partitions into optimal ~128 MB target partitions.
2. **Dynamic Skew Join Handling:** Detects skewed partitions exceeding split 
   thresholds and breaks them into smaller sub-partitions automatically.
3. **Dynamic Join Re-Planning:** Switches SortMergeJoin to BroadcastHashJoin at 
   runtime if a filtered table is smaller than the broadcast threshold.

#### Production Configuration Matrix
```python
# Core AQE switches
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true")
spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "134217728")  # 128 MB

# Skew join remediation switches
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionFactor", "5")
spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes", "268435456")  # 256 MB
```

---

### 9.4. Caching & In-Memory Persistence Lifecycle

#### Purpose & Storage Levels
Caching stores an evaluated DataFrame in executor memory/disk so that subsequent 
actions reuse the materialized blocks without re-executing the upstream DAG.

#### Production Best Practices
* **When to Cache:** Only cache a DataFrame if it is referenced by **two or more 
  independent actions** (e.g., writing to Delta AND evaluating `.count()`).
* **Always Unpersist:** Dangling cached DataFrames consume executor RAM, 
  causing execution memory starvation and triggering disk spills.

#### Code Syntax
```python
from pyspark.storage import StorageLevel

# Materialize in memory with disk spillback fallback
df_featured = (spark.table("catalog_prod.silver.events")
               .filter("status = 'COMPLETED'")
               .withColumn("feature_hash", F.sha2("user_id", 256)))

df_featured.persist(StorageLevel.MEMORY_AND_DISK)
df_featured.count()  # Materializing action

# Downstream consumer 1: Export audit batch
df_featured.filter("amount > 1000").write.format("delta").saveAsTable("high_value_events")

# Downstream consumer 2: Aggregate metrics
summary_df = df_featured.groupBy("region").agg(F.avg("amount"))

# Reclaim executor RAM immediately after downstream operations finish
df_featured.unpersist()
```

---

### 9.5. Shuffle Partition Right-Sizing Guidelines

#### The Sizing Formula
The default configuration `spark.sql.shuffle.partitions = 200` is rarely optimal:
* On small datasets, 200 partitions creates severe task scheduling overhead.
* On multi-terabyte datasets, 200 partitions causes executor Out-Of-Memory (OOM) 
  and massive disk spilling.

$$	ext{Optimal Partitions} = rac{	ext{Shuffle Stage Input Volume}}{	ext{Target Partition Size (100MB – 200MB)}}$$

* **Target Partition Size:** Aim for **100 MB to 200 MB** per shuffle partition.
* **Cluster Core Alignment:** Set partition count to **2x – 3x the total cluster 
  available CPU cores** for balanced task pipelines.

---

### 9.6. Photon Vectorized Engine & 10-Point Performance Checklist

#### What is Photon?
Photon is Databricks' high-performance vectorized query engine written in C++. 
It bypasses JVM bytecode execution and executes operations directly on native 
CPU hardware registers, providing 2x–10x acceleration for SQL, scans, and writes.

#### Production Performance Checklist
1. **Use Liquid Clustering:** Apply `CLUSTER BY` on frequently filtered keys.
2. **Enable AQE:** Keep `spark.sql.adaptive.enabled = true` active.
3. **Broadcast Lookups:** Wrap small tables (<50 MB) in `F.broadcast()`.
4. **Avoid Python UDFs:** Always use native `pyspark.sql.functions` or vectorized 
   Pandas UDFs (`@pandas_udf`).
5. **Eliminate .collect():** Never call `.collect()` or `.toPandas()` on large tables.
6. **Apply Predicate Pushdown:** Ensure filter columns align with file stats.
7. **Size Shuffle Partitions:** Target 100–200 MB per shuffle partition.
8. **Right-Size Caching:** Always pair `persist()` with `unpersist()`.
9. **Run Routine Maintenance:** Execute `OPTIMIZE` and `VACUUM` on active Delta tables.
10. **Enable Photon Compute:** Select Photon runtime for compute-intensive workloads.

---

## 3. Structured Streaming & Incremental Processing (Section 10)

### 10.1. Structured Streaming Core Architecture & Checkpoints

#### Streaming Mechanics & Exactly-Once Guarantees
Structured Streaming treats incoming data streams as an unbounded append table. 
The checkpoint directory (`checkpointLocation`) tracks offsets in write-ahead 
logs (WAL) and commits state to ensure end-to-end exactly-once delivery.

#### Canonical PySpark Structured Streaming Pipeline
```python
# Step 1: Initialize stream from Cloud Object Storage via Auto Loader
df_stream = (spark.readStream
             .format("cloudFiles")
             .option("cloudFiles.format", "json")
             .option("cloudFiles.schemaLocation", "/tmp/checkpoints/orders_schema")
             .load("/landing/orders/"))

# Step 2: Apply business transformations
df_clean = (df_stream
            .filter("amount > 0")
            .withColumn("_ingested_at", F.current_timestamp()))

# Step 3: Write micro-batch to target Delta table with state checkpointing
streaming_query = (df_clean.writeStream
                   .format("delta")
                   .outputMode("append")
                   .option("checkpointLocation", "/tmp/checkpoints/orders_stream")
                   .trigger(availableNow=True)
                   .toTable("catalog_prod.bronze.raw_orders"))

streaming_query.awaitTermination()
```

---

### 10.2. Trigger Strategies: AvailableNow vs. Fixed ProcessingTime

| Trigger Mode | Syntax | Operational Characteristics | Recommended Workload |
| :--- | :--- | :--- | :--- |
| **Micro-Batch (Default)** | `.trigger()` | Evaluates incoming data as fast as micro-batches complete | Steady-state streaming workloads |
| **Fixed Interval** | `.trigger(processingTime='30 seconds')` | Evaluates micro-batches at strict clock intervals | Controlled throughput; avoids hammering sink |
| **AvailableNow (Batch)** | `.trigger(availableNow=True)` | Ingests all outstanding files in batches and shuts down | **Scheduled jobs (hourly/daily ETL), 80%+ savings** |
| **Continuous Processing**| `.trigger(continuous='1 second')` | Low-latency record-by-record processing (<10ms) | Ultra low latency (limits SQL operators) |

---

### 10.3. Watermarks & Stateful Window Aggregations

#### The State Store OOM Problem
Stateful streaming operations (e.g. counting clicks per user in a 10-minute window) 
retain state in executor memory. Without bounds, late data could arrive weeks later, 
causing unbounded state memory growth and fatal executor OOMs.

#### Watermark Solution
`.withWatermark("event_time", "15 minutes")` defines the lateness threshold. 
Any event arriving older than `max(event_time) - 15 minutes` is dropped, allowing 
Spark to evict old state from executor memory.

#### Tumbling vs. Sliding Windows
```python
from pyspark.sql import functions as F

# Tumbling Window: Non-overlapping 10-minute fixed windows
df_tumbling = (df_events
               .withWatermark("event_time", "10 minutes")
               .groupBy(F.window("event_time", "10 minutes"), "device_type")
               .count())

# Sliding Window: 10-minute windows sliding every 5 minutes (5-minute overlap)
df_sliding = (df_events
              .withWatermark("event_time", "10 minutes")
              .groupBy(F.window("event_time", "10 minutes", "5 minutes"), "device_type")
              .count())
```

---

### 10.4. Azure Event Hubs / Kafka Streaming Ingestion Pattern

Azure Event Hubs exposes a Kafka-compatible endpoint, letting Structured Streaming consume real-time event payloads with the built-in `kafka` source. It authenticates via `SASL_SSL` with a connection string, casts the binary Kafka `value` column to a string before parsing with `from_json`, and uses `maxOffsetsPerTrigger` to cap batch sizes so sudden traffic spikes do not overwhelm executors.

#### Production Event Hubs / Kafka Streaming Consumer
```python
import json
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, LongType

# Schema of JSON payload encoded inside Kafka binary message
event_schema = StructType([
    StructField("order_id", LongType(), False),
    StructField("customer_id", StringType(), True),
    StructField("amount", DoubleType(), True),
    StructField("currency", StringType(), True)
])

# Kafka / Azure Event Hubs connection properties
kafka_options = {
    "kafka.bootstrap.servers": "myservicebus.servicebus.windows.net:9093",
    "subscribe": "telemetry-events",
    "kafka.security.protocol": "SASL_SSL",
    "kafka.sasl.mechanism": "PLAIN",
    "kafka.sasl.jaas.config": (
        'kafkashaded.org.apache.kafka.common.security.plain.PlainLoginModule required '
        'username="$ConnectionString" '
        'password="Endpoint=sb://myservicebus...SharedAccessKey=...";'
    ),
    "startingOffsets": "latest",
    "maxOffsetsPerTrigger": "20000",
    "failOnDataLoss": "false"
}

# Stream read, binary value casting, and schema extraction
df_kafka_stream = (spark.readStream
                   .format("kafka")
                   .options(**kafka_options)
                   .load()
                   .selectExpr("CAST(value AS STRING) as json_payload", "timestamp as kafka_timestamp")
                   .select(F.from_json("json_payload", event_schema).alias("data"), "kafka_timestamp")
                   .select("data.*", "kafka_timestamp"))
```

---

### 10.5. Production Streaming Operational Checklist

* **Unique Checkpoints:** Never share `checkpointLocation` across different 
  streaming queries.
* **Never Delete Production Checkpoints:** Deleting checkpoints forces a complete 
  re-scan of source files and duplicates target records.
* **Schema Evolution Safe-Guards:** If schema alters drastically, version the 
  checkpoint directory (e.g. `/checkpoints/orders_v2/`).
* **Cost Optimization:** For non-urgent streaming sources, use 
  `.trigger(availableNow=True)` scheduled in Databricks Jobs to run clusters only 
  when data needs processing.
* **Stream Monitoring:** Use `query.lastProgress` and `query.status` to monitor 
  input rate vs. processing rate and detect streaming pipeline bottlenecks.
