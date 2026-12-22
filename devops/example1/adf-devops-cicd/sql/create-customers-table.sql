-- SAMPLE TABLE: Replace schema, table name, and columns with your real table definition.
CREATE TABLE dbo.Customers
(
    customer_id INT NOT NULL PRIMARY KEY,
    first_name NVARCHAR(100) NOT NULL,
    last_name NVARCHAR(100) NOT NULL,
    email NVARCHAR(320) NULL
);

-- REPLACE <data-factory-managed-identity-name> with your real Azure Data Factory managed identity name.
CREATE USER [<data-factory-managed-identity-name>] FROM EXTERNAL PROVIDER;

GRANT INSERT ON OBJECT::dbo.Customers TO [<data-factory-managed-identity-name>];
