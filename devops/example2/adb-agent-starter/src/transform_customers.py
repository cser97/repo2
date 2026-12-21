"""Sample PySpark transformation for Azure Databricks agent workflow testing."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def transform_customers(df: DataFrame) -> DataFrame:
    """Clean and standardize raw customer records.

    - Trims whitespace and lowercases email addresses.
    - Deduplicates by ``customer_id``, keeping the latest ``updated_at`` row.
    - Drops records with a null ``customer_id``.
    """
    cleaned = (
        df.filter(F.col("customer_id").isNotNull())
        .withColumn("email", F.lower(F.trim(F.col("email"))))
    )

    from pyspark.sql.window import Window

    window = Window.partitionBy("customer_id").orderBy(F.col("updated_at").desc())
    return (
        cleaned.withColumn("_rn", F.row_number().over(window))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )
