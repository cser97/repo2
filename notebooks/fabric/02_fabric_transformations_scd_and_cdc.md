# 🔷 Microsoft Fabric Guide 2: Advanced Transformations, SCD & CDC Reconciliation
================================================================================

# 🔷 Microsoft Fabric Guide 2: Advanced Transformations, SCD & CDC Reconciliation

A production reference covering Common Table Expressions (CTEs), windowed deduplication, pure SQL
quarantining, atomic SCD Type 1 upserts, SCD Type 2 two-step tracking, CDC stream reconciliation, and Delta
Change Data Feed (CDF).

---
## 1. Advanced SQL Transformations & Windowing

### 1.1 CTE Aggregations & Metrics Calculation

```sql
# %sql
"""
WITH MonthlyMetrics AS (
    SELECT 
        store_id,
        DATE_TRUNC('month', transaction_date) AS sales_month,
        SUM(amount) AS monthly_revenue
    FROM dbo.sales_transactions
    GROUP BY store_id, DATE_TRUNC('month', transaction_date)
)
SELECT * FROM MonthlyMetrics WHERE monthly_revenue > 100000;
"""
print("CTE aggregation query defined.")
```

---

### 1.2 Windowed Deduplication (Selecting Latest Record per Entity)
Deduplicates ingestion batches by partitioning by business key and selecting `rn = 1` ordered by
`_load_timestamp DESC`.

```sql
# %sql
"""
SELECT * FROM (
    SELECT *, 
        ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY _load_timestamp DESC) AS rn
    FROM dbo.sales_transactions
) WHERE rn = 1;
"""
print("Windowed deduplication query defined.")
```

---

### 1.3 Data Quality Dead-Letter Quarantining (Pure SQL Split)
Routes malformed records to an invalid quarantine table without breaking the pipeline run.

```sql
# %sql
"""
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
"""
print("Quarantine dead-letter query defined.")
```

---

---
## 2. Atomic Upserts (`MERGE INTO`) & CDC Reconciliation

### 2.1 Atomic SCD Type 1 Upsert Syntax
Updates existing records in place and inserts new arrivals atomically.

```sql
# %sql
"""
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
"""
print("SCD Type 1 MERGE syntax ready.")
```

---

### 2.2 Slowly Changing Dimension Type 2 (SCD Type 2) 2-Step Syntax
SCD Type 2 preserves history by expiring old records and inserting new active records.

**Why a 2-step process (UPDATE/MERGE + INSERT)?**
A single MERGE cannot update a matching row to expire it *and* insert a new row for the same source key in one
pass without artificial `UNION ALL` duplication. The production standard is a clean two-step operation:
1. Expire existing matching active records where values changed (`is_current = 0`, `end_date = CURRENT_DATE - 1`).
2. Insert the new active versions (`is_current = 1`, `start_date = CURRENT_DATE`, `end_date = NULL`).

```sql
# %sql
"""
-- Step 1: Expire changed records in target table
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

-- Step 2: Insert new active versions of updated or new records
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
"""
print("SCD Type 2 two-step pattern defined.")
```

---

### 2.3 CDC Stream MERGE Reconciliation (Handling DELETE, UPDATE, INSERT)
Reconciles database CDC log streams containing operation codes (`delete`, `update_postimage`, `insert`) into a
synchronized Delta Lake replica.

```sql
# %sql
"""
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
"""
print("CDC Stream MERGE statement ready.")
```

---

### 2.4 Query Native Delta Change Data Feed (CDF)
Retrieves exact row-level changes (pre-image, post-image, inserts, deletes) between table commit versions.

```sql
# %sql
"""
SELECT * FROM table_changes('dbo.target_table', 1);
"""
print("Delta Change Data Feed query syntax ready.")
```

---

### 2.5 Dynamic Schema Evolution Across Evolving DataFrames
Merges DataFrames with differing column structures without schemas colliding.

```python
def union_evolving_dataframes(df_jan, df_feb):
    # allowMissingColumns fills unmatched columns with NULLs
    combined_df = df_jan.unionByName(df_feb, allowMissingColumns=True)
    return combined_df

print("Schema alignment via unionByName configured.")
```

---
