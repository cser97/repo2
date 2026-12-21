"""Minimal validation checks for transform_customers."""

from datetime import datetime

import pytest
from pyspark.sql import SparkSession

from src.transform_customers import transform_customers


@pytest.fixture(scope="session")
def spark():
    session = (
        SparkSession.builder.master("local[1]")
        .appName("adb-agent-starter-tests")
        .getOrCreate()
    )
    yield session
    session.stop()


def test_transform_customers_deduplicates_and_cleans_email(spark):
    rows = [
        (1, "  Alice@Example.com ", datetime(2026, 1, 1)),
        (1, "alice.new@example.com", datetime(2026, 2, 1)),
        (2, "BOB@EXAMPLE.COM", datetime(2026, 1, 15)),
        (None, "null@example.com", datetime(2026, 1, 20)),
    ]
    df = spark.createDataFrame(rows, ["customer_id", "email", "updated_at"])

    result = transform_customers(df).collect()
    by_id = {row.customer_id: row.email for row in result}

    assert by_id == {
        1: "alice.new@example.com",
        2: "bob@example.com",
    }
