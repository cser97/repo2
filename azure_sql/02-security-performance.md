# DP-800 Security & Performance — Code Syntax Reference

*(Theory & conceptual notes live in [`repo1/azure/sql_db/02-security-performance.md`](https://github.com/cser97/repo1/blob/main/azure/sql_db/02-security-performance.md).)*

---

## 1. Dynamic Data Masking (DDM) & Row-Level Security (RLS)

Use DDM to hide sensitive fields like emails from unauthorized viewers at query time without changing application code, granting `UNMASK` only to privileged roles. Use RLS to enforce tenant isolation automatically at the database layer: the `SCHEMABINDING` filter function reads `SESSION_CONTEXT('TenantID')`, and the `SECURITY POLICY` silently appends that filter to every query against `dbo.Orders`. Remember that DDM does not block inference attacks—treat it as obfuscation, not encryption.

```sql
-- 1. Dynamic Data Masking (Hide full email from support agents; Finance sees real data)
ALTER TABLE dbo.Customers
ALTER COLUMN Email ADD MASKED WITH (FUNCTION = 'email()');

GRANT UNMASK TO FinanceRole; -- Allows FinanceRole to view unmasked values

-- 2. Row-Level Security (Multi-tenant isolation: Tenant A never sees Tenant B's rows)
-- Step A: Create an inline table-valued filter function with SCHEMABINDING
CREATE FUNCTION dbo.fn_TenantFilter(@TenantID INT)
RETURNS TABLE
WITH SCHEMABINDING
AS
RETURN SELECT 1 AS fn_Result
WHERE @TenantID = CAST(SESSION_CONTEXT(N'TenantID') AS INT);
GO

-- Step B: Attach the function to the Orders table via a Security Policy
CREATE SECURITY POLICY dbo.TenantSecurityPolicy
ADD FILTER PREDICATE dbo.fn_TenantFilter(TenantID) ON dbo.Orders
WITH (STATE = ON);
```

---

## 2. Least Privilege Permissions & Managed Identity

Follow least privilege by granting app roles `EXECUTE` on stored procedures while explicitly denying direct CRUD access to raw tables, limiting blast radius if app credentials leak. For outbound integrations like Azure OpenAI, a `DATABASE SCOPED CREDENTIAL` using `Managed Identity` eliminates hardcoded API keys and secrets inside T-SQL scripts. Both patterns centralize access control in Entra ID and database roles.

```sql
-- 1. Least Privilege: App can run a stored procedure, but cannot touch the underlying table
GRANT EXECUTE ON dbo.usp_PlaceOrder TO WebAppRole;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.Orders TO WebAppRole;

-- 2. Database Scoped Credential (Allows SQL to call Azure OpenAI without hardcoded keys)
CREATE DATABASE SCOPED CREDENTIAL [https://azure.com]
WITH IDENTITY = 'Managed Identity';
```

---

## 3. Diagnostics: DMVs, Query Store & Implicit Conversion Fix

When production slows down, combine `sys.dm_exec_requests` (live snapshot of running sessions, waits, and blockers) with Query Store (`sp_query_store_force_plan`) to lock in a proven execution plan without redeploying code. Always match query literal types to the column's actual data type—passing an `NVARCHAR` literal (`N'...'`) against an indexed `VARCHAR` column triggers `CONVERT_IMPLICIT`, turning a fast Index Seek into a full table scan.

```sql
-- 1. Live Radar (DMV): Find active queries and see who is blocking whom right now
SELECT
    session_id,
    blocking_session_id,
    status,
    wait_type,
    wait_time,
    DB_NAME(database_id) AS DatabaseName
FROM sys.dm_exec_requests
WHERE session_id > 50;

-- 2. Flight Recorder (Query Store): Force a known good plan without changing app code
EXEC sp_query_store_force_plan @query_id = 42, @plan_id = 108;

-- 3. Fix Implicit Conversion Warning: Match parameter data type to the indexed column type
-- BAD (Causes CONVERT_IMPLICIT scan if CustomerCode is VARCHAR):
-- SELECT * FROM dbo.Customers WHERE CustomerCode = N'CUST100';

-- GOOD (Uses fast Index Seek):
SELECT CustomerID, FullName FROM dbo.Customers WHERE CustomerCode = 'CUST100';
```

---

## 4. Parameter Sniffing Query Hints

SQL Server caches a stored procedure's plan based on the first parameter value it sees; if a tiny tenant compiles the plan first, a huge tenant can get stuck with a terrible plan. `OPTION (RECOMPILE)` builds a fresh plan per call (great for rare, heavy reports, but adds CPU cost on hot OLTP queries). `OPTION (OPTIMIZE FOR UNKNOWN)` uses average table distribution statistics instead of sniffing one extreme value.

```sql
-- Option A: Force a fresh plan every time (best for infrequent, heavy reporting queries)
SELECT OrderID, TotalAmount
FROM dbo.Orders
WHERE CustomerID = @CustomerID
OPTION (RECOMPILE);

-- Option B: Use average statistics instead of sniffing the first parameter value
SELECT OrderID, TotalAmount
FROM dbo.Orders
WHERE CustomerID = @CustomerID
OPTION (OPTIMIZE FOR UNKNOWN);
```

---

## 5. Deadlock Prevention (Consistent Table Order)

A deadlock (Error 1205) happens when Session 1 locks `Orders` and waits for `Inventory` while Session 2 locks `Inventory` and waits for `Orders`, forcing SQL Server to kill one transaction. Requiring every procedure to modify tables in the exact same sequence (`Orders` then `Inventory`) breaks the circular wait so one transaction finishes cleanly and the next proceeds. Keep transactions short to minimize lock-hold windows as well.

```sql
-- Preventing Deadlocks: Always touch tables in the same consistent order (Orders -> Inventory)
-- Procedure 1:
BEGIN TRANSACTION;
    UPDATE dbo.Orders SET Status = 'Processing' WHERE OrderID = 101;
    UPDATE dbo.Inventory SET Stock = Stock - 1 WHERE ProductID = 55;
COMMIT TRANSACTION;

-- Procedure 2 (Follows the exact same table order to prevent Error 1205 deadlocks):
BEGIN TRANSACTION;
    UPDATE dbo.Orders SET Notes = 'Priority' WHERE OrderID = 101;
    UPDATE dbo.Inventory SET Reserved = Reserved + 1 WHERE ProductID = 55;
COMMIT TRANSACTION;
```

---

## 6. Rowstore vs. Columnstore Indexes

Pick your index format to match the workload shape: rowstore B-Tree indexes with `INCLUDE` covering columns deliver fast point lookups for OLTP apps, whereas a Clustered Columnstore Index compresses data by column for high-speed analytical scans and aggregations. When a single table must serve both real-time transactions and live dashboards, add a Nonclustered Columnstore Index on top of the rowstore table.

```sql
-- 1. Rowstore Index: Best for fast single-row transactional lookups (OLTP)
CREATE NONCLUSTERED INDEX IX_Orders_CustomerID
ON dbo.Orders (CustomerID)
INCLUDE (OrderDate, TotalAmount);

-- 2. Clustered Columnstore Index: Best for large analytical scans & aggregations (OLAP)
CREATE CLUSTERED COLUMNSTORE INDEX CCI_SalesHistory
ON dbo.SalesHistory;

-- 3. Nonclustered Columnstore Index: Add real-time analytics on top of an OLTP rowstore table
CREATE NONCLUSTERED COLUMNSTORE INDEX NCCI_Orders_Analytics
ON dbo.Orders (OrderDate, Region, TotalAmount);
```

---

## 7. Table Partitioning & Partition Switching

Large time-series tables slow down when queries scan years of history or deletes log millions of rows. A partition function (`RANGE RIGHT`) and scheme split the table by date so range filters perform partition elimination and read only the needed month. `ALTER TABLE ... SWITCH PARTITION` archives an old partition instantly as a metadata-only operation—provided the archive table matches schema, indexes, and filegroup exactly.

```sql
-- 1. Create a Partition Function (Defines the boundary dates)
CREATE PARTITION FUNCTION pf_OrderDateMonthly (DATE)
AS RANGE RIGHT FOR VALUES ('2026-01-01', '2026-02-01', '2026-03-01');

-- 2. Create a Partition Scheme (Maps partitions to storage filegroups)
CREATE PARTITION SCHEME ps_OrderDateMonthly
AS PARTITION pf_OrderDateMonthly
ALL TO ([PRIMARY]);

-- 3. Create the Partitioned Table on the scheme
CREATE TABLE dbo.OrdersPartitioned (
    OrderID INT NOT NULL,
    OrderDate DATE NOT NULL,
    TotalAmount DECIMAL(10, 2),
    CONSTRAINT PK_OrdersPartitioned PRIMARY KEY (OrderID, OrderDate)
) ON ps_OrderDateMonthly(OrderDate);

-- 4. Partition Elimination in Action (SQL reads ONLY the March partition)
SELECT SUM(TotalAmount)
FROM dbo.OrdersPartitioned
WHERE OrderDate >= '2026-03-01' AND OrderDate < '2026-04-01';

-- 5. Partition Switching: Instantly archive Partition 1 into an identical staging table
-- (OrdersArchive must have the exact same schema, indexes, and filegroup)
ALTER TABLE dbo.OrdersPartitioned
SWITCH PARTITION 1 TO dbo.OrdersArchive PARTITION 1;
```
