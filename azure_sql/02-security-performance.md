# DP-800 Security & Performance — Code Syntax Reference

*(Theory & conceptual notes live in [`repo1/azure/azure_sql/02-security-performance.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/02-security-performance.md).)*

---

## 1. Roles, Entra ID & Least Privilege

### A. Entra ID Users, Groups & Managed Identities (`FROM EXTERNAL PROVIDER`)
Create passwordless contained database users directly from Microsoft Entra ID—using a user's email, an Entra ID security group, or an app Managed Identity—without needing a `master` SQL login.

```sql
-- 1. Create contained DB users from Entra ID (email, security group, or Managed Identity)
CREATE USER [alice@company.com] FROM EXTERNAL PROVIDER;
CREATE USER [sg-data-analysts] FROM EXTERNAL PROVIDER;
CREATE USER [my-web-app-msi] FROM EXTERNAL PROVIDER;
```

### B. Built-in vs. Custom Roles (`CREATE ROLE`, `ALTER ROLE`)
Group users into roles before granting table or mask permissions. Use built-in roles like `db_datareader` for broad read access, or create custom roles like `FinanceRole` and `WebAppRole` for tightly scoped privileges.

```sql
-- Built-in role: give analyst group read-only access to all tables
ALTER ROLE db_datareader ADD MEMBER [sg-data-analysts];

-- Custom roles: create dedicated roles and add Entra ID users/identities
CREATE ROLE FinanceRole;
ALTER ROLE FinanceRole ADD MEMBER [alice@company.com];

CREATE ROLE WebAppRole;
ALTER ROLE WebAppRole ADD MEMBER [my-web-app-msi];
```

### C. Least Privilege (`GRANT EXECUTE` + `DENY` Table CRUD)
Follow least privilege by granting app roles `EXECUTE` on stored procedures while explicitly denying direct CRUD access to raw tables, limiting blast radius if app credentials leak (`DENY` always overrides `GRANT`).

```sql
-- App can run a stored procedure, but cannot touch the underlying table
GRANT EXECUTE ON dbo.usp_PlaceOrder TO WebAppRole;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.Orders TO WebAppRole;
```

### D. Outbound Managed Identity Credential
For outbound integrations like Azure OpenAI, a `DATABASE SCOPED CREDENTIAL` using `Managed Identity` eliminates hardcoded API keys and secrets inside T-SQL scripts.

```sql
-- Allows SQL to call Azure OpenAI without hardcoded keys
CREATE DATABASE SCOPED CREDENTIAL [https://azure.com]
WITH IDENTITY = 'Managed Identity';
```

---

## 2. Dynamic Data Masking (DDM) & Row-Level Security (RLS)

### A. Dynamic Data Masking (DDM)
Use DDM to hide sensitive fields like emails from unauthorized viewers at query time without changing application code, granting `UNMASK` only to privileged roles created in Section 1 (such as `FinanceRole`). Remember that DDM does not block inference attacks—treat it as obfuscation, not encryption.

```sql
-- Hide full email from support agents; FinanceRole (created in Section 1) sees real data
ALTER TABLE dbo.Customers
ALTER COLUMN Email ADD MASKED WITH (FUNCTION = 'email()');

GRANT UNMASK TO FinanceRole; -- Allows FinanceRole members (e.g. alice@company.com) to view unmasked values
```

### B. Row-Level Security (RLS)
Use RLS to enforce tenant isolation automatically at the database layer: the `SCHEMABINDING` filter function reads `SESSION_CONTEXT('TenantID')`, and the `SECURITY POLICY` silently appends that filter to every query against `dbo.Orders`.

```sql
-- Step 1: Create an inline table-valued filter function with SCHEMABINDING
CREATE FUNCTION dbo.fn_TenantFilter(@TenantID INT)
RETURNS TABLE
WITH SCHEMABINDING
AS
RETURN SELECT 1 AS fn_Result
WHERE @TenantID = CAST(SESSION_CONTEXT(N'TenantID') AS INT);
GO

-- Step 2: Attach the function to the Orders table via a Security Policy
CREATE SECURITY POLICY dbo.TenantSecurityPolicy
ADD FILTER PREDICATE dbo.fn_TenantFilter(TenantID) ON dbo.Orders
WITH (STATE = ON);
GO

-- Step 3: App sets TenantID on the connection before querying
EXEC sp_set_session_context @key = N'TenantID', @value = 42;
SELECT * FROM dbo.Orders; -- Returns only TenantID = 42 rows automatically
```

---

## 3. Diagnostics: DMVs, Query Store & Implicit Conversion Fix

### A. Live Blocking Radar (DMVs)
Use `sys.dm_exec_requests` for a live snapshot of currently running sessions, waits, and blockers.

```sql
-- Find active queries and see who is blocking whom right now
SELECT
    session_id,
    blocking_session_id,
    status,
    wait_type,
    wait_time,
    DB_NAME(database_id) AS DatabaseName
FROM sys.dm_exec_requests
WHERE session_id > 50;
```

### B. Plan Forcing (Query Store)
Use `sp_query_store_force_plan` to lock in a proven historical execution plan without redeploying application code.

```sql
-- Force a known good plan without changing app code
EXEC sp_query_store_force_plan @query_id = 42, @plan_id = 108;
```

### C. Fixing Implicit Conversion (`CONVERT_IMPLICIT`)
Always match query literal types to the column's actual data type—passing an `NVARCHAR` literal (`N'...'`) against an indexed `VARCHAR` column triggers `CONVERT_IMPLICIT`, turning a fast Index Seek into a full table scan.

```sql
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

### A. Nonclustered Rowstore Index (OLTP)
Rowstore B-Tree indexes with `INCLUDE` covering columns deliver fast single-row point lookups for transactional apps.

```sql
-- Best for fast single-row transactional lookups (OLTP)
CREATE NONCLUSTERED INDEX IX_Orders_CustomerID
ON dbo.Orders (CustomerID)
INCLUDE (OrderDate, TotalAmount);
```

### B. Clustered Columnstore Index (OLAP)
A Clustered Columnstore Index compresses data by column for high-speed analytical scans and aggregations.

```sql
-- Best for large analytical scans & aggregations (OLAP)
CREATE CLUSTERED COLUMNSTORE INDEX CCI_SalesHistory
ON dbo.SalesHistory;
```

### C. Nonclustered Columnstore Index (HTAP)
When a single table must serve both real-time transactions and live dashboards, add a Nonclustered Columnstore Index on top of the rowstore table.

```sql
-- Add real-time analytics on top of an OLTP rowstore table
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
