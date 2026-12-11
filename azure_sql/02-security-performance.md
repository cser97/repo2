# DP-800 Security & Performance — Code Syntax Reference

*(Theory & conceptual notes live in [`repo1/azure/sql_db/02-security-performance.md`](https://github.com/cser97/repo1/blob/main/azure/sql_db/02-security-performance.md).)*

---

## 1. Dynamic Data Masking (DDM) & Row-Level Security (RLS)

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
