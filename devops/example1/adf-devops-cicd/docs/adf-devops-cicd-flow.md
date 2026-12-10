# ADF DevOps Flow

```mermaid
flowchart TD
    A["Developer / feature branch"]
    B["PR merged to main"]
    C["ADF-CI<br/>Validate ADF resources<br/>Export ARM template"]
    D["One adf-arm artifact"]
    E["ADF-CD"]
    F["Deploy_Dev<br/>adf-dev-deploy<br/>sc-azure-dev"]
    G["Development ADF<br/>LS_AzureSQL points to dev SQL"]
    H["Manually test the copy in dev"]
    I{"Approve production<br/>adf-prod"}
    J["Deploy_Prod<br/>adf-prod-deploy<br/>sc-azure-prod"]
    K["Production ADF<br/>LS_AzureSQL points to prod SQL"]
    L["Shared ADLS Gen2<br/>customers.csv"]
    M["Dev SQL database"]
    N["Prod SQL database"]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J --> K
    L -->|"Read with dev factory identity"| G
    G -->|"Write"| M
    L -->|"Read with prod factory identity"| K
    K -->|"Write"| N
```

`ADF-CD` deploys the same artifact to both factories. The linked-service name
stays the same; the dev and prod variable groups supply different SQL server
and database values. The ADLS account can be shared.

The dev copy test is a manual step, not an automated stage in the sample
pipeline. Approve the `adf-prod` environment only after checking the dev run.
