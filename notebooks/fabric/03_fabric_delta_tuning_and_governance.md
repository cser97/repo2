# 🔷 Microsoft Fabric Guide 3: Delta Lake Performance, Maintenance & Security
================================================================================

# 🔷 Microsoft Fabric Guide 3: Delta Lake Performance, Maintenance & Security

A production reference for query plan inspection, table metadata auditing, Time Travel, disaster recovery
rollbacks, Direct Lake V-Order compaction, Vacuuming, Dynamic Data Masking (DDM), and Row-Level Security
(RLS).

---
## 1. Execution Plans & Metadata Inspection

### 1.1 Inspect PySpark Query Execution Plan (DAG)
Validates predicate pushdown, broadcast hash joins, and partition pruning.

```python
def inspect_execution_plan(spark, table_name):
    query_df = spark.sql(f"SELECT col1, SUM(col2) FROM {table_name} GROUP BY col1")
    # Generates Parsed, Analyzed, Optimized, and Physical Plan
    query_df.explain(True)

print("PySpark explain plan inspection utility defined.")
```

---

### 1.2 Table Metadata Inspection Commands

```sql
# %sql
"""
DESCRIBE TABLE dbo.sales_transactions;          -- Column names, types, nullability
DESCRIBE EXTENDED dbo.sales_transactions;       -- Storage location, provider, table properties
DESCRIBE DETAIL dbo.sales_transactions;         -- Single-row summary: file count, sizeInBytes, partition columns
SHOW TABLES IN my_lakehouse;                    -- List all active tables
SHOW COLUMNS IN dbo.sales_transactions;         -- List of column names
"""
print("Metadata inspection commands ready.")
```

---

---
## 2. Time Travel, Versioning & Table Disaster Recovery

### 2.1 Audit Commit History
Inspect transaction timestamps, user identities, engine versions, and operational metrics (`numOutputRows`).

```sql
# %sql
"""
DESCRIBE HISTORY dbo.sales_transactions;
"""
print("Delta table history inspection command ready.")
```

---

### 2.2 Time Travel Queries
Query historical table states by version number or ISO timestamp.

```sql
# %sql
"""
-- Query by version number:
SELECT * FROM dbo.sales_transactions VERSION AS OF 3;

-- Query by historical timestamp:
SELECT * FROM dbo.sales_transactions TIMESTAMP AS OF '2026-08-18 00:00:00';
"""
print("Time travel query syntax ready.")
```

---

### 2.3 Instant Table Rollback (Disaster Recovery)
Atomically restore a table to a prior commit state without restoring from tape or cloud backups.

```sql
# %sql
"""
RESTORE TABLE dbo.sales_transactions TO VERSION AS OF 2;
"""
print("RESTORE TABLE disaster recovery syntax ready.")
```

---

---
## 3. Table Maintenance, Compaction & Vacuuming

### 3.1 Direct Lake Power BI V-Order Optimization
Microsoft Fabric's proprietary V-Order algorithm applies dictionary encoding, bit-packing, and in-memory
sorting to Parquet files, allowing Power BI Direct Lake models to query data at memory speed.

```sql
# %sql
"""
-- Enable V-Order for session writes
SET spark.sql.parquet.vorder.enabled = true;

-- Run file compaction and Liquid Clustering re-indexing
OPTIMIZE dbo.sales_transactions;

-- Legacy Z-Order compaction (if not using Liquid Clustering)
-- OPTIMIZE dbo.sales_transactions ZORDER BY (store_id, transaction_date);
"""
print("V-Order optimization and OPTIMIZE command ready.")
```

---

### 3.2 Vacuum Storage Cleanup & Retention Overrides
Purges unreferenced historical Parquet files outside the retention threshold.

```sql
# %sql
"""
-- Standard production vacuum: 7-day retention (168 hours)
SET spark.databricks.delta.vacuum.parallelDelete.enabled = true;
VACUUM dbo.sales_transactions RETAIN 168 HOURS;

-- Emergency zero-retention override (Warning: disables time travel for purged files)
-- SET spark.databricks.delta.retentionDurationCheck.enabled = false;
-- VACUUM dbo.sales_transactions RETAIN 0 HOURS;
"""
print("Delta Lake VACUUM cleanup syntax ready.")
```

---

---
## 4. Security: Dynamic Data Masking & Row-Level Security

### 4.1 Engine-Level Dynamic Data Masking (DDM) in SQL
Masks sensitive customer identifiers (PII/PCI) dynamically at query execution time.

```sql
# %sql
"""
CREATE TABLE IF NOT EXISTS dbo.dim_customer_secure (
    customer_id INT,
    customer_name STRING,
    email STRING MASKED WITH (FUNCTION = 'email()'),
    ssn STRING MASKED WITH (FUNCTION = 'partial(2, "XXX-XX-", 4)'),
    credit_card STRING MASKED WITH (FUNCTION = 'default()')
);

ALTER TABLE dbo.dim_customer_secure 
ALTER COLUMN email ADD MASKED WITH (FUNCTION = 'email()');
"""
print("Dynamic Data Masking (DDM) syntax ready.")
```

---

### 4.2 Synapse Warehouse Row-Level Security (RLS) via T-SQL
Restricts row visibility based on the authenticated user's Azure Entra ID / email.

```python
# T-SQL in Synapse Warehouse:
"""
-- 1. Security Lookup Table
CREATE TABLE dbo.UserSecurity (
    UserEmail VARCHAR(100) NOT NULL,
    AllowedRegion VARCHAR(50) NOT NULL
);

-- 2. Security Predicate Function (Inline Table-Valued Function)
CREATE FUNCTION Security.fn_securitypredicate(@Region AS VARCHAR(50))
    RETURNS TABLE
    WITH SCHEMABINDING
AS
    RETURN SELECT 1 AS fn_securitypredicate_result
           FROM dbo.UserSecurity
           WHERE UserEmail = USER_NAME() AND AllowedRegion = @Region;

-- 3. Bind Security Policy to Target Table
CREATE SECURITY POLICY Security.SalesFilterPolicy
    ADD FILTERS PREDICATE Security.fn_securitypredicate(Region)
    ON dbo.SalesData
    WITH (STATE = ON);
"""
print("Row-Level Security (RLS) policy syntax defined.")
```

---
