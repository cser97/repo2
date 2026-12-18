# DP-800 Core T-SQL — Code Syntax Reference

*(Theory & conceptual notes live in [`repo1/azure/azure_sql/01-core-t-sql.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/01-core-t-sql.md).)*

---

## 1. Specialized Table Types (Temporal, Ledger, Graph, In-Memory, External)

### A. Temporal Table (`SYSTEM_VERSIONING = ON`)
Tracks automatic row history in a paired history table so you can query point-in-time snapshots with `FOR SYSTEM_TIME AS OF`.

```sql
CREATE TABLE dbo.EmployeeSalary (
    EmpID     INT PRIMARY KEY,
    Salary    DECIMAL(12, 2) NOT NULL,
    ValidFrom DATETIME2 GENERATED ALWAYS AS ROW START NOT NULL,
    ValidTo   DATETIME2 GENERATED ALWAYS AS ROW END   NOT NULL,
    PERIOD FOR SYSTEM_TIME (ValidFrom, ValidTo)
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = dbo.EmployeeSalaryHistory));

-- Time-travel query: see salaries as of last week
SELECT EmpID, Salary
FROM dbo.EmployeeSalary
FOR SYSTEM_TIME AS OF '2026-12-11T00:00:00';
```

### B. Ledger Table (`LEDGER = ON`)
Adds cryptographic hash digests so auditors can verify no DBA or attacker tampered with historical rows.

```sql
CREATE TABLE dbo.AuditPayments (
    PaymentID INT PRIMARY KEY,
    Amount    DECIMAL(12, 2) NOT NULL
)
WITH (SYSTEM_VERSIONING = ON, LEDGER = ON);
```

### C. Graph Table (`NODE`, `EDGE`, `MATCH`)
Models many-to-many relationships natively without complex self-join chains.

```sql
CREATE TABLE dbo.Person (PersonID INT PRIMARY KEY, Name NVARCHAR(100)) AS NODE;
CREATE TABLE dbo.Follows AS EDGE;

SELECT p1.Name, p2.Name
FROM dbo.Person p1, dbo.Follows f, dbo.Person p2
WHERE MATCH(p1-(f)->p2);
```

### D. In-Memory & External Tables
- **In-Memory (`MEMORY_OPTIMIZED = ON`)**: Lock-free RAM tables for extreme OLTP write contention.
- **External (`CREATE EXTERNAL TABLE`)**: Queries Parquet/CSV files in ADLS Gen2 directly via PolyBase/external data sources without loading them into SQL storage.

---

## 2. Data Integrity Constraints (`PRIMARY KEY`, `UNIQUE`, `CHECK`, `DEFAULT`, `FK`)

Constraints enforce business rules inside the database engine so bad data gets rejected even if an app forgets to validate it. `PRIMARY KEY`, `UNIQUE`, `CHECK`, and `FOREIGN KEY` block duplicates, invalid ranges, and orphan rows, while `DEFAULT` fills omitted columns automatically. A classic gotcha shown in Example 3: passing an explicit `NULL` never triggers `DEFAULT`—it hits the `NOT NULL` error instead.

```sql
-- Parent Table
CREATE TABLE Customers (
    CustomerID INT PRIMARY KEY,                -- Blocks duplicates and NULLs
    Email NVARCHAR(255) UNIQUE NOT NULL        -- Prevents duplicate emails
);

-- Child Table demonstrating all constraints
CREATE TABLE Orders (
    OrderID INT PRIMARY KEY,
    CustomerID INT NOT NULL,
    ExternalRef NVARCHAR(50) UNIQUE,           -- Allows one NULL, blocks duplicate strings
    Quantity INT NOT NULL                      -- Both NOT NULL and CHECK are required together
        CHECK (Quantity > 0),                  -- Rejects 0 and negative numbers
    CreatedAt DATETIME2 NOT NULL
        DEFAULT GETUTCDATE(),                  -- Fills current UTC time if column is omitted

    CONSTRAINT FK_Orders_Customers
        FOREIGN KEY (CustomerID) REFERENCES Customers(CustomerID)
        ON DELETE CASCADE                      -- Deleting a customer deletes their orders
);

-- Example 1: Triggers DEFAULT (CreatedAt gets current UTC timestamp)
INSERT INTO Orders (OrderID, CustomerID, Quantity)
VALUES (101, 1, 5);

-- Example 2: Fails CHECK constraint (Quantity is 0)
INSERT INTO Orders (OrderID, CustomerID, Quantity)
VALUES (102, 1, 0);

-- Example 3: Fails NOT NULL (DEFAULT does NOT replace an explicit NULL)
INSERT INTO Orders (OrderID, CustomerID, Quantity, CreatedAt)
VALUES (103, 1, 5, NULL);
```

---

## 3. Auto-Numbering: `IDENTITY` vs. `SEQUENCE`

### A. Using `IDENTITY` (Single Table Only)
Use `IDENTITY(seed, increment)` when you want SQL Server to auto-generate surrogate integer IDs inside one standalone table. You omit the `TicketID` column during `INSERT`, and the engine assigns the next number automatically. Rolled-back inserts can leave gaps in the sequence, so never assume IDs are gap-free.

```sql
CREATE TABLE SupportTickets (
    TicketID INT IDENTITY(1, 1) PRIMARY KEY, -- Starts at 1, increments by 1
    Issue NVARCHAR(200) NOT NULL
);

-- TicketID is generated automatically; do not include it in the INSERT
INSERT INTO SupportTickets (Issue)
VALUES ('Login timeout error');
```

### B. Using `SEQUENCE` (Shared Across Multiple Tables)
Use `SEQUENCE` when multiple tables must draw unique IDs from one shared counter—like keeping `OnlineOrders` and `InStoreOrders` non-overlapping. It is a standalone database object invoked via `NEXT VALUE FOR` inside a column `DEFAULT` or explicit `INSERT`. Like `IDENTITY`, cached sequence values can produce gaps after restarts or rollbacks.

```sql
-- 1. Create the standalone sequence object
CREATE SEQUENCE GlobalOrderSeq
    AS INT
    START WITH 1000
    INCREMENT BY 1;

-- 2. Attach the same sequence to two separate tables
CREATE TABLE OnlineOrders (
    OrderID INT PRIMARY KEY DEFAULT (NEXT VALUE FOR GlobalOrderSeq),
    Amount DECIMAL(10, 2)
);

CREATE TABLE InStoreOrders (
    OrderID INT PRIMARY KEY DEFAULT (NEXT VALUE FOR GlobalOrderSeq),
    Amount DECIMAL(10, 2)
);

-- OnlineOrders receives OrderID 1000; InStoreOrders receives OrderID 1001
INSERT INTO OnlineOrders (Amount) VALUES (49.99);
INSERT INTO InStoreOrders (Amount) VALUES (19.99);
```

---

## 4. Server-Side Programmability (`VIEW`, `iTVF`, `PROCEDURE`)

Packaging reusable read and write logic on the server cuts duplicate SQL across apps and tightens security boundaries.

### A. Views (`WITH SCHEMABINDING`)
`WITH SCHEMABINDING` locks a view's underlying table columns against accidental drops or type changes.

```sql
-- View with SCHEMABINDING (prevents breaking changes to Customers table)
CREATE VIEW dbo.vw_ActiveCustomers
WITH SCHEMABINDING
AS
    SELECT CustomerID, FullName, Email
    FROM dbo.Customers
    WHERE IsActive = 1;
GO
```

### B. Inline Table-Valued Functions (iTVF)
Inline table-valued functions are expanded by the optimizer like views for strong performance (prefer them over scalar UDFs).

```sql
-- Inline Table-Valued Function (parameterized reusable query)
CREATE FUNCTION dbo.fn_GetCustomerOrders (@CustomerID INT)
RETURNS TABLE
AS
RETURN (
    SELECT OrderID, OrderDate, TotalAmount
    FROM dbo.Orders
    WHERE CustomerID = @CustomerID
);
GO
```

### C. Stored Procedures
Stored procedures bundle multi-step writes into one callable unit that can carry `EXECUTE` permission without exposing raw tables.

```sql
-- Stored Procedure (packages multiple write steps)
CREATE PROCEDURE dbo.usp_PlaceOrder
    @CustomerID INT,
    @ProductID INT,
    @Qty INT
AS
BEGIN
    UPDATE dbo.Products SET Stock = Stock - @Qty WHERE ProductID = @ProductID;
    INSERT INTO dbo.Orders (CustomerID, ProductID, Quantity) VALUES (@CustomerID, @ProductID, @Qty);
END;
GO
```

---

## 5. CTEs & Window Functions

Use a CTE paired with window functions when you need per-group rankings and running totals in a single readable pass instead of slow self-joins. `ROW_NUMBER` partitions by customer to grab the top 3 orders, while `SUM(...) OVER (... ROWS UNBOUNDED PRECEDING)` accumulates chronological spend. Adding `OrderID` as a tie-breaker prevents unstable ordering when two orders share the same `OrderDate`.

```sql
-- Find the top 3 largest orders per customer + a running total of their spending
WITH RankedOrders AS (
    SELECT
        CustomerID,
        OrderID,
        OrderDate,
        TotalAmount,
        -- Rank orders per customer from highest to lowest
        ROW_NUMBER() OVER (
            PARTITION BY CustomerID
            ORDER BY TotalAmount DESC, OrderID ASC
        ) AS RowNum,
        -- Calculate running total chronologically (OrderID breaks date ties)
        SUM(TotalAmount) OVER (
            PARTITION BY CustomerID
            ORDER BY OrderDate ASC, OrderID ASC
            ROWS UNBOUNDED PRECEDING
        ) AS RunningTotal
    FROM dbo.Orders
)
SELECT CustomerID, OrderID, TotalAmount, RunningTotal
FROM RankedOrders
WHERE RowNum <= 3;
```

---

## 6. Safe Transactions (`XACT_ABORT` + `TRY...CATCH`) & `EXISTS`

### A. Safe Transactions (`XACT_ABORT` + `TRY...CATCH`)
Multi-step writes like decrementing stock and logging history must succeed or fail together so inventory never goes out of sync. `SET XACT_ABORT ON` forces automatic rollback on most runtime errors, while `TRY...CATCH` checks `@@TRANCOUNT > 0`, rolls back cleanly, and re-throws the original error with `THROW`.

```sql
-- Safe Transaction with Error Handling
CREATE PROCEDURE dbo.usp_SafeTransferStock
    @ProductID INT,
    @Qty INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON; -- Automatically aborts transaction on runtime errors

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE dbo.Inventory
        SET Stock = Stock - @Qty
        WHERE ProductID = @ProductID AND Stock >= @Qty;

        -- Business check: ensure a row was actually updated
        IF @@ROWCOUNT = 0
            THROW 50001, 'Insufficient stock or invalid ProductID.', 1;

        INSERT INTO dbo.StockLog (ProductID, ChangeQty, LoggedAt)
        VALUES (@ProductID, -@Qty, GETUTCDATE());

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW; -- Passes the exact error back to the calling application
    END CATCH
END;
GO
```

### B. Correlated Subquery (`EXISTS`)
`EXISTS` runs a fast semi-join that stops scanning on the first matching row per customer, making it ideal for existence checks.

```sql
-- Correlated Subquery using EXISTS: Find customers who have placed at least one order
SELECT c.CustomerID, c.FullName
FROM dbo.Customers AS c
WHERE EXISTS (
    SELECT 1
    FROM dbo.Orders AS o
    WHERE o.CustomerID = c.CustomerID -- References outer table 'c'
);
```

---

## 7. Native JSON Handling

### A. Reading & Shredding JSON (`JSON_VALUE`, `JSON_QUERY`, `OPENJSON`)
Operational APIs often land nested JSON payloads in a single column, and you need relational rows and columns for joins or BI reporting. `JSON_VALUE` returns a single scalar string, `JSON_QUERY` returns a JSON object/array fragment, and `CROSS APPLY OPENJSON ... WITH (...)` shreds an array into typed SQL rows. Guarding with `ISJSON(...) = 1` prevents malformed rows from aborting the query.

```sql
-- Sample Input row in dbo.Orders:
-- OrderID = 101
-- OrderJson = '{"customer": "Alice", "channel": "web", "items": [{"sku": "A1", "qty": 2}, {"sku": "B2", "qty": 1}]}'

SELECT
    o.OrderID,
    JSON_VALUE(o.OrderJson, '$.customer') AS CustomerName, -- Extracts single scalar: 'Alice'
    JSON_QUERY(o.OrderJson, '$.items') AS RawItemsArray,   -- Extracts JSON array: '[{"sku":"A1",...}]'
    item.SKU,
    item.Quantity
FROM dbo.Orders AS o
CROSS APPLY OPENJSON(o.OrderJson, '$.items')               -- Shreds 2-item array into 2 SQL rows
WITH (
    SKU NVARCHAR(20) '$.sku',
    Quantity INT '$.qty'
) AS item
WHERE ISJSON(CAST(o.OrderJson AS NVARCHAR(MAX))) = 1;

-- Sample Output (1 order row expands into 2 rows):
-- OrderID | CustomerName | RawItemsArray                               | SKU | Quantity
-- 101     | Alice        | [{"sku": "A1", "qty": 2}, {"sku": "B2"...}] | A1  | 2
-- 101     | Alice        | [{"sku": "A1", "qty": 2}, {"sku": "B2"...}] | B2  | 1
```

### B. Building & Modifying JSON (`JSON_OBJECT`, `FOR JSON PATH`, `JSON_MODIFY`)
Use these functions when SQL must output API-ready JSON responses or patch one property inside an existing JSON column without overwriting the whole document. `JSON_OBJECT` + `JSON_ARRAYAGG` builds nested arrays per group, `FOR JSON PATH, WITHOUT_ARRAY_WRAPPER` emits a single root object, and `JSON_MODIFY` updates a targeted path in place. Note that `JSON_VALUE` and `JSON_MODIFY` expect valid JSON syntax, so test paths carefully when properties are missing.

```sql
-- 1. Build a JSON object per customer containing an array of their Order IDs
-- Sample Input: Alice (CustomerID = 1) has Orders 101 and 105
SELECT
    c.CustomerID,
    JSON_OBJECT(
        'customer': c.FullName,
        'orderIds': JSON_ARRAYAGG(o.OrderID)
    ) AS CustomerPayload
FROM dbo.Customers AS c
JOIN dbo.Orders AS o ON c.CustomerID = o.CustomerID
GROUP BY c.CustomerID, c.FullName;
-- Output: CustomerID = 1 | CustomerPayload = '{"customer":"Alice","orderIds":[101,105]}'

-- 2. Shape a query into nested JSON without outer array brackets
-- Sample Input: OrderID = 101, TotalAmount = 49.99
SELECT
    OrderID AS 'order.id',
    TotalAmount AS 'order.total'
FROM dbo.Orders
WHERE OrderID = 101
FOR JSON PATH, WITHOUT_ARRAY_WRAPPER;
-- Output: {"order":{"id":101,"total":49.99}}

-- 3. Update a value inside an existing JSON column
-- Sample Input : '{"customer":"Alice","channel":"web"}'
UPDATE dbo.Orders
SET OrderJson = JSON_MODIFY(OrderJson, '$.channel', 'mobile')
WHERE OrderID = 101;
-- Sample Output: '{"customer":"Alice","channel":"mobile"}'
```

### C. Indexing & Querying JSON (`CREATE JSON INDEX`, `JSON_PATH_EXISTS`, `JSON_CONTAINS`)
Filtering raw JSON text on large tables forces SQL Server to parse every row on a slow table scan. You can avoid that by either exposing a key through a computed column with a regular B-Tree index, or creating a native `CREATE JSON INDEX` across all paths on the JSON column (requires a clustered primary key). Pair those with `JSON_PATH_EXISTS` and `JSON_CONTAINS` to match keys and values cleanly.

```sql
-- WHY INDEX? Searching raw JSON across 10M rows forces SQL to parse every row (slow Table Scan).
-- Indexing pre-extracts or maps JSON paths so SQL jumps straight to matching rows (fast Index Seek).

-- Strategy A: Computed Column + Standard Index (Extracts '$.channel' into a real indexable column)
-- Input row : OrderID = 101 | OrderJson = '{"customer":"Alice","channel":"web"}'
ALTER TABLE dbo.Orders
ADD SalesChannel AS CAST(JSON_VALUE(OrderJson, '$.channel') AS NVARCHAR(20));

CREATE INDEX IX_Orders_SalesChannel ON dbo.Orders(SalesChannel);
-- Result: Orders now has an indexed column SalesChannel = 'web' for instant WHERE SalesChannel = 'web' lookups

-- Strategy B: Native JSON Index (Indexes all JSON paths directly; requires a Clustered Primary Key)
CREATE JSON INDEX IX_Orders_OrderJson ON dbo.Orders(OrderJson);

-- Querying using JSON_PATH_EXISTS and JSON_CONTAINS
-- Sample Input rows:
--   OrderID = 101 | OrderJson = '{"customer":"Alice","channel":"web"}'
--   OrderID = 102 | OrderJson = '{"customer":"Bob","channel":"mobile"}'
--   OrderID = 103 | OrderJson = '{"customer":"Cara"}'
SELECT OrderID
FROM dbo.Orders
WHERE JSON_PATH_EXISTS(OrderJson, '$.channel') = 1       -- Matches 101 & 102 (key exists); skips 103
  AND JSON_CONTAINS(OrderJson, 'web', '$.channel') = 1;  -- Matches ONLY 101 ('channel' == 'web')
-- Output: OrderID = 101
```

---

## 8. Regex & Fuzzy Matching in T-SQL

### A. Regular Expressions (`REGEXP_LIKE`, `REGEXP_REPLACE`, `REGEXP_SUBSTR`)
Built-in regex functions handle validation, cleanup, and extraction tasks that are brittle or unreadable with nested `LIKE`, `REPLACE`, and `SUBSTRING` calls. `REGEXP_LIKE` flags malformed emails, `REGEXP_REPLACE` strips non-digit punctuation from phone numbers, and `REGEXP_SUBSTR` pulls structured order codes from free text. Because regex expressions are CPU-heavy and non-SARGable, avoid leading-pattern regex scans on huge unindexed tables when simpler predicates work.

```sql
-- 1. Validate email formats (find badly formatted emails)
SELECT CustomerID, Email
FROM dbo.Customers
WHERE NOT REGEXP_LIKE(Email, '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$');

-- 2. Clean phone numbers by stripping out dashes, spaces, and parentheses (keep digits only)
SELECT
    RawPhone,
    REGEXP_REPLACE(RawPhone, '[^0-9]', '') AS CleanDigits
FROM dbo.Contacts;

-- 3. Extract an order code pattern (e.g., 'ORD-12345') from a messy support note
SELECT
    TicketID,
    REGEXP_SUBSTR(Notes, 'ORD-[0-9]{5}') AS ExtractedOrderCode
FROM dbo.SupportTickets;
```

### B. Fuzzy Matching (`EDIT_DISTANCE`, `JARO_WINKLER_SIMILARITY`)
Exact `=` joins miss typos like `'Jonathon'` vs `'Jonathan'` during customer deduplication or master-data matching. `EDIT_DISTANCE` counts character edits while `JARO_WINKLER_SIMILARITY` scores similarity from 0–100 and rewards matching prefixes. In the self-join, `a.CustomerID < b.CustomerID` prevents comparing a row with itself or returning mirrored duplicate pairs.

```sql
-- Compare two similar names: 'Jonathon' vs 'Jonathan' (1 character difference)
SELECT
    EDIT_DISTANCE('Jonathon', 'Jonathan') AS CharEdits,               -- Returns: 1
    EDIT_DISTANCE_SIMILARITY('Jonathon', 'Jonathan') AS EditScore,    -- Returns: ~88 (0-100 scale)
    JARO_WINKLER_SIMILARITY('Jonathon', 'Jonathan') AS JaroScore;     -- Returns: ~96 (favors matching 'Jonath-' prefix)

-- Find potential duplicate customers in a table
SELECT a.CustomerName AS Name1, b.CustomerName AS Name2
FROM dbo.Customers AS a
JOIN dbo.Customers AS b
    ON a.CustomerID < b.CustomerID
WHERE JARO_WINKLER_SIMILARITY(a.CustomerName, b.CustomerName) >= 90;
```

---

## 9. SQL MCP Server Config (`.vscode/mcp.json`)

This configuration registers a remote HTTP Model Context Protocol (MCP) server inside VS Code so AI assistants can discover and query your SQL tools safely through a hosted endpoint. Placing it in `.vscode/mcp.json` shares the server definition across your workspace without hardcoding database credentials in source files.

```json
{
  "servers": {
    "sql-mcp-server": {
      "type": "http",
      "url": "https://azurecontainerapps.io"
    }
  }
}
```
