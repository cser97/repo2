# DP-800 AI, DevOps & Integration — Code Syntax Reference

*(Theory & conceptual notes live in [`repo1/azure/azure_sql/03-ai-cicd-integration.md`](https://github.com/cser97/repo1/blob/main/azure/azure_sql/03-ai-cicd-integration.md).)*

---

## 1. Database CI/CD (`.sqlproj`, `.dacpac`, `SqlPackage` & Post-Deploy `MERGE`)

Treat database schemas like application code by compiling an SDK-style `.sqlproj` into a portable `.dacpac` artifact instead of running manual scripts on production. `SqlPackage /Action:DeployReport` previews schema diffs safely before `/Action:Publish` applies changes using passwordless Entra ID auth. Pair schema deployment with an idempotent post-deploy `MERGE` script so lookup tables stay synced on every release without duplicating rows.

```bash
# 1. Build the SDK-style SQL project into a .dacpac
dotnet build MyDatabase.sqlproj -c Release

# 2. Preview what will change before deploying (Deploy Report)
SqlPackage /Action:DeployReport \
  /SourceFile:bin/Release/MyDatabase.dacpac \
  /TargetConnectionString:"Server=myserver.database.windows.net;Database=ProdDB;Authentication=Active Directory Default;" \
  /OutputPath:DeployReport.xml

# 3. Publish the .dacpac to Azure SQL using passwordless Entra ID / OIDC auth
SqlPackage /Action:Publish \
  /SourceFile:bin/Release/MyDatabase.dacpac \
  /TargetConnectionString:"Server=myserver.database.windows.net;Database=ProdDB;Authentication=Active Directory Default;"
```

```sql
-- Post-Deployment Script: Maintain lookup/reference data idempotently
MERGE INTO dbo.Currencies AS Target
USING (VALUES ('USD', 'US Dollar'), ('AED', 'UAE Dirham'), ('EUR', 'Euro')) AS Source (Code, Name)
ON Target.Code = Source.Code
WHEN MATCHED THEN UPDATE SET Target.Name = Source.Name
WHEN NOT MATCHED THEN INSERT (Code, Name) VALUES (Source.Code, Source.Name);
```

---

## 2. Change Tracking & Change Data Capture (CDC)

### A. Change Tracking (Lightweight Key Changes)
Lightweight Change Tracking records *which* primary keys changed since a version number (ideal for Azure Functions SQL triggers) without storing every intermediate column value.

```sql
-- Enable lightweight Change Tracking (Used by Azure Functions SQL Triggers)
ALTER DATABASE SalesDB SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 2 DAYS, AUTO_CLEANUP = ON);
ALTER TABLE dbo.Products ENABLE CHANGE_TRACKING WITH (TRACK_COLUMNS_UPDATED = ON);

-- Query which ProductIDs changed since version 10
SELECT ct.ProductID, ct.SYS_CHANGE_OPERATION
FROM CHANGETABLE(CHANGES dbo.Products, 10) AS ct;
```

### B. Change Data Capture / CDC (Full Row History)
CDC captures full before-and-after column values for auditing and data warehouse history.

```sql
-- Enable Change Data Capture / CDC (Captures full before & after values)
EXEC sys.sp_cdc_enable_db;
EXEC sys.sp_cdc_enable_table
    @source_schema = N'dbo',
    @source_name = N'Products',
    @role_name = NULL;
```

---

## 3. External Embedding Models & Native `VECTOR` Column

Registering an Azure OpenAI embedding endpoint as a native `EXTERNAL MODEL` lets T-SQL generate and store vector embeddings inside the database using Managed Identity—no API keys or middle-tier glue scripts required. Storing results in a `VECTOR(1536)` column unlocks native distance math (or use `FLOAT16` to cut storage roughly in half). Pre-computing product embeddings on write avoids calling the external API for every row during live user searches.

```sql
-- 1. Create a Master Key in the database (one-time setup)
CREATE MASTER KEY ENCRYPTION BY PASSWORD = 'Strong_Master_Key_Password_123!';

-- 2. Create a passwordless Database Scoped Credential using Managed Identity
CREATE DATABASE SCOPED CREDENTIAL [https://azure.com]
WITH IDENTITY = 'Managed Identity';

-- 3. Register the embedding model as a native SQL object
CREATE EXTERNAL MODEL MyEmbeddingModel
WITH (
    LOCATION = 'https://azure.com',
    API_FORMAT = 'Azure OpenAI',
    MODEL_TYPE = EMBEDDINGS,
    MODEL = 'text-embedding-3-small',
    CREDENTIAL = [https://azure.com]
);

-- 4. Create a table with a native VECTOR column
CREATE TABLE dbo.Products (
    ProductID INT PRIMARY KEY,
    ProductName NVARCHAR(100),
    Category NVARCHAR(50),
    Description NVARCHAR(MAX),
    DescriptionVector VECTOR(1536) -- Standard 4-byte FLOAT32 (or VECTOR(1536, FLOAT16) to save 50% space)
);

-- 5. Generate and store embeddings in advance using AI_GENERATE_EMBEDDINGS
UPDATE dbo.Products
SET DescriptionVector = AI_GENERATE_EMBEDDINGS(
    CONCAT(ProductName, ' - ', Category, ': ', Description) USE MODEL MyEmbeddingModel
)
WHERE DescriptionVector IS NULL;

-- 6. Generate an embedding for an incoming user search query at runtime
DECLARE @SearchVector VECTOR(1536);
SET @SearchVector = AI_GENERATE_EMBEDDINGS(N'kitchen remodel ideas' USE MODEL MyEmbeddingModel);
```

---

## 4. Vector Search (`VECTOR_DISTANCE`, `DISKANN`, `VECTOR_SEARCH`) & Hybrid Search (RRF)

### A. Exact Vector Search (`VECTOR_DISTANCE`)
Use exact `VECTOR_DISTANCE` when querying a small or tightly pre-filtered subset where 100% recall matters.

```sql
DECLARE @QueryVector VECTOR(1536) = AI_GENERATE_EMBEDDINGS(N'waterproof hiking boots' USE MODEL MyEmbeddingModel);

-- Exact Search: Best for small or pre-filtered tables
SELECT TOP (5)
    ProductID,
    ProductName,
    VECTOR_DISTANCE('cosine', @QueryVector, DescriptionVector) AS Distance
FROM dbo.Products
WHERE Category = 'Footwear' -- Filters down to a small subset first
ORDER BY Distance ASC;      -- Smaller distance = closer semantic match
```

### B. Approximate Vector Search (`DISKANN` + `VECTOR_SEARCH`)
Switch to a `DISKANN` index with `VECTOR_SEARCH` for millisecond approximate nearest-neighbor search over millions of rows.

```sql
DECLARE @QueryVector VECTOR(1536) = AI_GENERATE_EMBEDDINGS(N'waterproof hiking boots' USE MODEL MyEmbeddingModel);

-- 1. Create a DiskANN Vector Index for large-scale approximate search (needs ~100+ non-null rows)
CREATE VECTOR INDEX VEC_IX_Products_Desc
ON dbo.Products (DescriptionVector)
WITH (METRIC = 'cosine', TYPE = 'DISKANN');

-- 2. Approximate Search: Millisecond latency over 20M+ rows
SELECT TOP (10)
    p.ProductID,
    p.ProductName,
    vs.distance
FROM VECTOR_SEARCH(
    TABLE = dbo.Products AS p,
    COLUMN = DescriptionVector,
    SIMILAR_TO = @QueryVector,
    METRIC = 'cosine',
    TOP_N = 10
) AS vs
ORDER BY vs.distance ASC;
```

### C. Full-Text & Hybrid Search (Reciprocal Rank Fusion)
Because vector search captures meaning while full-text search nails exact part numbers or keywords, merge both ranked lists via Reciprocal Rank Fusion (`1 / (60 + rank)`) in one `FULL OUTER JOIN`.

```sql
-- 1. Setup Full-Text Index
CREATE FULLTEXT CATALOG ProductCatalog AS DEFAULT;
CREATE FULLTEXT INDEX ON dbo.Products (Description)
KEY INDEX PK_Products;

-- 2. Hybrid Search Pattern (Keyword Rank + Vector Rank via RRF)
DECLARE @QueryVector VECTOR(1536) = AI_GENERATE_EMBEDDINGS(N'waterproof hiking boots' USE MODEL MyEmbeddingModel);

WITH KeywordSearch AS (
    SELECT TOP (20)
        [KEY] AS ProductID,
        ROW_NUMBER() OVER (ORDER BY [RANK] DESC) AS KeywordRank
    FROM CONTAINSTABLE(dbo.Products, Description, 'waterproof AND boots')
),
SemanticSearch AS (
    SELECT TOP (20)
        p.ProductID,
        ROW_NUMBER() OVER (ORDER BY vs.distance ASC) AS VectorRank
    FROM VECTOR_SEARCH(
        TABLE = dbo.Products AS p,
        COLUMN = DescriptionVector,
        SIMILAR_TO = @QueryVector,
        METRIC = 'cosine',
        TOP_N = 20
    ) AS vs
)
SELECT TOP (10)
    COALESCE(k.ProductID, s.ProductID) AS ProductID,
    COALESCE(1.0 / (60 + k.KeywordRank), 0.0) + COALESCE(1.0 / (60 + s.VectorRank), 0.0) AS RRF_Score
FROM KeywordSearch AS k
FULL OUTER JOIN SemanticSearch AS s ON k.ProductID = s.ProductID
ORDER BY RRF_Score DESC;
```

---

## 5. RAG in T-SQL (`AI_GENERATE_CHUNKS` + `sp_invoke_external_rest_endpoint`)

Long documents lose retrieval precision when embedded as one giant blob, so `AI_GENERATE_CHUNKS` splits text into fixed-size chunks with overlap before embedding each slice into `dbo.DocumentChunks`. At query time, the second script retrieves the top 5 nearest chunks, packs them into a grounded JSON prompt instructing the model to cite only provided context, and calls Azure OpenAI via `sp_invoke_external_rest_endpoint`—keeping the full RAG loop inside T-SQL.

```sql
-- Split long policy documents into 1,000-character chunks with 15% overlap, then embed them
INSERT INTO dbo.DocumentChunks (DocID, ChunkIndex, ChunkText, ChunkVector)
SELECT
    d.DocID,
    c.chunk_order,
    c.chunk,
    AI_GENERATE_EMBEDDINGS(c.chunk USE MODEL MyEmbeddingModel)
FROM dbo.Documents AS d
CROSS APPLY AI_GENERATE_CHUNKS(
    SOURCE = d.FullText,
    CHUNK_TYPE = FIXED,
    CHUNK_SIZE = 1000,
    OVERLAP = 15
) AS c;
```

```sql
DECLARE @Question NVARCHAR(500) = N'Which pedals are compatible with the Mountain 500 bike?';
DECLARE @QueryVector VECTOR(1536) = AI_GENERATE_EMBEDDINGS(@Question USE MODEL MyEmbeddingModel);

-- 1. RETRIEVE: Grab top 5 matching chunks and format as JSON
DECLARE @Context NVARCHAR(MAX) = (
    SELECT TOP (5) ChunkText
    FROM dbo.DocumentChunks
    ORDER BY VECTOR_DISTANCE('cosine', @QueryVector, ChunkVector) ASC
    FOR JSON PATH
);

-- 2. AUGMENT: Build the grounded OpenAI Chat Completions JSON payload
DECLARE @Payload NVARCHAR(MAX) = JSON_OBJECT(
    'messages': JSON_ARRAY(
        JSON_OBJECT(
            'role': 'system',
            'content': 'Answer using ONLY the provided product context. If the answer is not in the context, say "I do not know."'
        ),
        JSON_OBJECT(
            'role': 'user',
            'content': CONCAT('Context: ', @Context, CHAR(10), 'Question: ', @Question)
        )
    ),
    'temperature': 0.1
);

-- 3. GENERATE: Invoke the Azure OpenAI / Foundry endpoint from T-SQL
DECLARE @RetVal INT;
DECLARE @Response NVARCHAR(MAX);

EXEC @RetVal = sp_invoke_external_rest_endpoint
    @url = N'https://azure.com',
    @method = 'POST',
    @credential = [https://azure.com],
    @payload = @Payload,
    @retry_count = 2,
    @timeout = 60,
    @response = @Response OUTPUT;

-- 4. EXTRACT: Check return status and parse the model's answer
IF @RetVal = 0
    SELECT JSON_VALUE(@Response, '$.result.choices.message.content') AS AssistantAnswer;
ELSE
    SELECT @RetVal AS HttpErrorCode, JSON_QUERY(@Response, '$.response.status') AS ErrorDetails;
```

---

## 6. Data API Builder (DAB) CLI & `dab-config.json`

Data API Builder turns SQL tables and views into production REST, GraphQL, and MCP endpoints from one declarative config file, eliminating custom boilerplate CRUD APIs. Use the CLI to initialize the connection via an environment variable, expose tables with role-based permissions, and always supply `--source.key-fields` when exposing views because views have no primary key. The JSON snippet below adds row-level filtering (`@item.CustomerId eq @claims.sub`) and field exclusions per role.

```bash
# 1. Initialize dab-config.json (reads connection string from environment variable)
dab init --database-type mssql --connection-string "@env('SQL_CONN_STRING')" --host-mode Production

# 2. Expose a table (Product) with role-based permissions
dab add Product --source dbo.Products --permissions "anonymous:read" "Manager:create,read,update"

# 3. Expose a view (MUST specify --source.key-fields because views lack primary keys)
dab add ActiveCatalog --source dbo.vw_ActiveProducts --source.type view --source.key-fields "ProductID" --permissions "anonymous:read"

# 4. Start DAB (launches /api, /graphql, and /mcp simultaneously)
dab start
```

```json
{
  "entities": {
    "Order": {
      "source": { "object": "dbo.Orders", "type": "table" },
      "permissions": [
        {
          "role": "authenticated",
          "actions": [
            {
              "action": "read",
              "fields": { "exclude": ["InternalMargin"] },
              "policy": { "database": "@item.CustomerId eq @claims.sub" }
            }
          ]
        }
      ],
      "relationships": {
        "customer": {
          "cardinality": "one",
          "target.entity": "Customer",
          "source.fields": ["CustomerID"],
          "target.fields": ["CustomerID"]
        }
      }
    }
  }
}
```
