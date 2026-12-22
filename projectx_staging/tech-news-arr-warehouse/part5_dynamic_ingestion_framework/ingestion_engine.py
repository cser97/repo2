"""Config-driven ingestion engine loading validated CSV batches into DuckDB."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import duckdb

from .models import FrameworkConfig, PipelineConfig
from .quality_gate import validate_batch
from .reconciliation import build_lineage_record, reconcile_batch
from .schema_drift import detect_schema_drift

_DUCKDB_TYPES = {
    "str": "VARCHAR",
    "int": "BIGINT",
    "float": "DOUBLE",
    "bool": "BOOLEAN",
}


def load_config(config_path: str | Path) -> FrameworkConfig:
    """Loads and validates declarative JSON pipeline definitions via Pydantic."""
    raw = json.loads(Path(config_path).read_text(encoding="utf-8"))
    return FrameworkConfig.model_validate(raw)


def _read_csv_batch(csv_path: str | Path) -> tuple[List[str], List[Dict[str, Any]]]:
    with open(csv_path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        rows = list(reader)
    return columns, rows


def _ensure_table(con: duckdb.DuckDBPyConnection, config: PipelineConfig) -> None:
    col_defs = []
    for c in config.columns:
        sql_type = _DUCKDB_TYPES[c.dtype]
        null_clause = "" if c.nullable else " NOT NULL"
        pk_clause = " PRIMARY KEY" if c.name == config.primary_key else ""
        col_defs.append(f'"{c.name}" {sql_type}{null_clause}{pk_clause}')
    con.execute(f'CREATE TABLE IF NOT EXISTS "{config.target_table}" ({", ".join(col_defs)})')


def _write_quarantine(
    quarantine_dir: Path,
    pipeline_id: str,
    records: List[Dict[str, Any]],
) -> str | None:
    if not records:
        return None
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = quarantine_dir / f"{pipeline_id}_{ts}.jsonl"
    with open(out_file, mode="w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
    return str(out_file)


def run_pipeline(
    config: PipelineConfig,
    base_dir: str | Path = ".",
    db_path: str = ":memory:",
    quarantine_dir: str | Path = "data/quarantine",
) -> Dict[str, Any]:
    """
    Executes one declarative pipeline:
      1. Read CSV batch
      2. Detect schema drift (block on breaking drift unless evolution allowed)
      3. Enforce data-quality contracts & route invalid rows to DLQ JSONL
      4. Idempotently upsert/append valid rows into DuckDB target table
    """
    base = Path(base_dir)
    source = base / config.source_path
    columns, rows = _read_csv_batch(source)

    drift = detect_schema_drift(columns, rows, config.columns)
    if drift["has_breaking_drift"]:
        return {
            "pipeline_id": config.pipeline_id,
            "status": "BLOCKED_SCHEMA_DRIFT",
            "drift": drift,
            "rows_loaded": 0,
            "quarantined_rows": 0,
            "quarantine_file": None,
        }
    if drift["added_columns"] and not config.allow_schema_evolution:
        return {
            "pipeline_id": config.pipeline_id,
            "status": "BLOCKED_UNEXPECTED_COLUMNS",
            "drift": drift,
            "rows_loaded": 0,
            "quarantined_rows": 0,
            "quarantine_file": None,
        }

    gate = validate_batch(rows, config)
    q_file = _write_quarantine(base / quarantine_dir, config.pipeline_id, gate["quarantine_rows"])

    target_db = db_path if db_path == ":memory:" else str(base / db_path)
    if target_db != ":memory:":
        Path(target_db).parent.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(target_db)
    try:
        _ensure_table(con, config)
        col_names = [c.name for c in config.columns]
        quoted_cols = ", ".join(f'"{c}"' for c in col_names)
        placeholders = ", ".join("?" for _ in col_names)

        if gate["clean_rows"]:
            values = [tuple(r[c] for c in col_names) for r in gate["clean_rows"]]
            if config.load_mode == "upsert":
                con.executemany(
                    f'INSERT OR REPLACE INTO "{config.target_table}" ({quoted_cols}) VALUES ({placeholders})',
                    values,
                )
            else:
                con.executemany(
                    f'INSERT INTO "{config.target_table}" ({quoted_cols}) VALUES ({placeholders})',
                    values,
                )
        row_count = con.execute(f'SELECT COUNT(*) FROM "{config.target_table}"').fetchone()[0]
        numeric_col = next((c.name for c in config.columns if c.dtype in ("float", "int") and c.name != config.primary_key), None)
        recon = reconcile_batch(
            con,
            config,
            source_rows=gate["total_rows"],
            quarantined_rows=gate["quarantined_rows"],
            clean_rows=gate["clean_rows"],
            numeric_check_column=numeric_col,
        )
    finally:
        con.close()

    return {
        "pipeline_id": config.pipeline_id,
        "status": "SUCCEEDED" if gate["sla_passed"] else "SUCCEEDED_BELOW_SLA",
        "drift": drift,
        "total_rows": gate["total_rows"],
        "rows_loaded": gate["valid_rows"],
        "target_row_count": row_count,
        "quarantined_rows": gate["quarantined_rows"],
        "quality_score_pct": gate["quality_score_pct"],
        "sla_passed": gate["sla_passed"],
        "rule_violations": gate["rule_violations"],
        "reconciliation": recon,
        "lineage": build_lineage_record(config),
        "quarantine_file": q_file,
    }


def run_all(config_path: str | Path, base_dir: str | Path = ".") -> List[Dict[str, Any]]:
    fw = load_config(config_path)
    return [
        run_pipeline(p, base_dir=base_dir, db_path=fw.database_path, quarantine_dir=fw.quarantine_dir)
        for p in fw.pipelines
    ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    results = run_all(root / "config" / "pipelines.json", base_dir=root)
    print(json.dumps(results, indent=2))
