CREATE TABLE dbo.Customers
(
    customer_id INT NOT NULL PRIMARY KEY,
    first_name NVARCHAR(100) NOT NULL,
    last_name NVARCHAR(100) NOT NULL,
    email NVARCHAR(320) NULL
);

CREATE USER [<data-factory-managed-identity-name>] FROM EXTERNAL PROVIDER;

GRANT INSERT ON OBJECT::dbo.Customers TO [<data-factory-managed-identity-name>];
