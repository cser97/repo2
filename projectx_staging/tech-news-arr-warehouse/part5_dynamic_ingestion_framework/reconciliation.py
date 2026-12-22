"""Source-vs-target reconciliation and lightweight column-level lineage generator."""

from typing import Any, Dict, List
import duckdb

from .models import PipelineConfig


def reconcile_batch(
    con: duckdb.DuckDBPyConnection,
    config: PipelineConfig,
    source_rows: int,
    quarantined_rows: int,
    clean_rows: List[Dict[str, Any]],
    numeric_check_column: str | None = None,
) -> Dict[str, Any]:
    """
    Reconciles source count against loaded + quarantined counts and optionally
    verifies numeric sum parity for critical financial/metric columns.
    """
    loaded_count = len(clean_rows)
    expected_total = loaded_count + quarantined_rows
    count_balanced = source_rows == expected_total

    target_total = con.execute(
        f'SELECT COUNT(*) FROM "{config.target_table}"'
    ).fetchone()[0]

    sum_check: Dict[str, Any] = {"checked": False}
    if numeric_check_column:
        batch_sum = round(
            sum(
                float(r[numeric_check_column])
                for r in clean_rows
                if r.get(numeric_check_column) is not None
            ),
            4,
        )
        pk_values = [r[config.primary_key] for r in clean_rows if r.get(config.primary_key) is not None]
        if pk_values:
            placeholders = ", ".join("?" for _ in pk_values)
            target_sum_raw = con.execute(
                f'SELECT COALESCE(SUM("{numeric_check_column}"), 0) FROM "{config.target_table}" '
                f'WHERE "{config.primary_key}" IN ({placeholders})',
                pk_values,
            ).fetchone()[0]
            target_sum = round(float(target_sum_raw), 4)
        else:
            target_sum = 0.0
        sum_check = {
            "checked": True,
            "column": numeric_check_column,
            "batch_sum": batch_sum,
            "target_sum": target_sum,
            "balanced": abs(batch_sum - target_sum) < 1e-3,
        }

    balanced = count_balanced and (sum_check.get("balanced", True) if sum_check["checked"] else True)
    return {
        "pipeline_id": config.pipeline_id,
        "source_rows": source_rows,
        "clean_rows": loaded_count,
        "quarantined_rows": quarantined_rows,
        "target_total_rows": target_total,
        "count_balanced": count_balanced,
        "sum_check": sum_check,
        "reconciled": balanced,
    }


def build_lineage_record(config: PipelineConfig) -> Dict[str, Any]:
    """Generates a table- and column-level lineage entry for governance catalogs."""
    return {
        "pipeline_id": config.pipeline_id,
        "source": config.source_path,
        "target_table": config.target_table,
        "primary_key": config.primary_key,
        "load_mode": config.load_mode,
        "columns": [
            {
                "source_column": c.name,
                "target_column": c.name,
                "dtype": c.dtype,
                "nullable": c.nullable,
                "rules": [
                    r
                    for r in [
                        "NOT NULL" if not c.nullable else None,
                        f"MIN>={c.min_value}" if c.min_value is not None else None,
                        f"MAX<={c.max_value}" if c.max_value is not None else None,
                        f"ENUM({len(c.allowed_values)})" if c.allowed_values else None,
                    ]
                    if r
                ],
            }
            for c in config.columns
        ],
    }
